"""模式切換的核心邏輯。視窗操作透過 `win` 物件（Windows 上是 wincontrol 模組），
因此可以用假物件在任何系統上測試。"""
from __future__ import annotations

import logging
import threading
from typing import Callable, Optional

from layout import anchored, pick_monitors, valid_aspect

log = logging.getLogger("present_mirror")

PRESENTER, PHONE, PIP = "presenter", "phone", "pip"
MODE_LABEL = {PRESENTER: "簡報模式", PHONE: "手機全螢幕", PIP: "子母畫面"}


def parse_tag(notes: str, phone_tag: str = "#phone", pip_tag: str = "#pip") -> Optional[str]:
    """從投影片備忘稿找出標籤，回傳 PHONE / PIP / None。"""
    text = (notes or "").lower()
    if pip_tag.lower() in text:
        return PIP
    if phone_tag.lower() in text:
        return PHONE
    return None


class Controller:
    MAX_ENFORCE = 3   # 視窗不肯照指定大小時，最多連續重試幾次

    def __init__(self, win, cfg: dict,
                 notify: Callable[[str], None] = lambda msg: None,
                 focus_ppt: Callable[[], None] = lambda: None):
        self.win = win
        self.cfg = cfg
        self.notify = notify
        self.focus_ppt = focus_ppt
        self.lock = threading.RLock()
        self.mode = PRESENTER
        self.hidden = False
        self.auto = False            # 目前模式是否由投影片標籤自動切換
        self.hwnd = None
        self.receiver_pid: Optional[int] = None
        self.aspect = float(cfg.get("phone_aspect", 0.4615))
        self._last_rect = None
        self._monitor_sig = None
        self._enforce_count = 0

    # ---------- 對外操作 ----------
    def status(self) -> str:
        with self.lock:
            s = MODE_LABEL[self.mode]
            if self.hidden:
                s += "（手機已隱藏）"
            return s + ("｜iPhone 已連線" if self.hwnd else "｜等待 iPhone 連線")

    def set_mode(self, mode: str, auto: bool = False) -> None:
        with self.lock:
            changed = mode != self.mode or self.hidden
            self.mode, self.auto, self.hidden = mode, auto, False
            self._enforce_count = 0
            self._apply()
            log.info("切換：%s%s", MODE_LABEL[mode], "（投影片標籤）" if auto else "")
        if changed and mode == PRESENTER:
            self.focus_ppt()   # 讓方向鍵/簡報筆繼續控制 PowerPoint

    def toggle_hidden(self) -> None:
        with self.lock:
            self.hidden = not self.hidden
            self._apply()
            log.info("手機畫面：%s", "隱藏" if self.hidden else "顯示")

    def rotate(self) -> None:
        with self.lock:
            self.aspect = 1 / self.aspect
            self._apply()
            log.info("切換橫/直向，比例 %.3f", self.aspect)

    def on_slide(self, tag: Optional[str]) -> None:
        """PowerPoint 換頁時呼叫。tag 為 parse_tag 的結果。"""
        with self.lock:
            if tag:
                if tag != self.mode or self.hidden or not self.auto:
                    self.set_mode(tag, auto=True)
            elif self.auto and self.mode != PRESENTER:
                self.set_mode(PRESENTER, auto=True)

    def set_receiver_pid(self, pid: Optional[int]) -> None:
        with self.lock:
            self.receiver_pid = pid
            self.hwnd = None

    # ---------- 週期檢查（約每 0.5 秒） ----------
    def tick(self) -> None:
        with self.lock:
            if self.hwnd is not None and not self.win.is_window(self.hwnd):
                self.hwnd = None
                self._last_rect = None
                self.notify("iPhone 已中斷鏡像")
            if self.hwnd is None:
                rcfg = self.cfg.get("receiver", {})
                title = rcfg.get("window_title_contains") or None
                names = rcfg.get("process_names") or []
                if self.receiver_pid is None and not title and not names:
                    return
                h = self.win.find_window(pid=self.receiver_pid, process_names=names,
                                         title_contains=title)
                if h is None:
                    return
                self.hwnd = h
                a = valid_aspect(*self.win.client_size(h))
                if a:
                    self.aspect = a
                self._enforce_count = 0
                self._apply()
                self.notify("iPhone 已連線：" + MODE_LABEL[self.mode])
                return
            if self._monitor_signature() != self._monitor_sig:
                log.info("偵測到螢幕變更，重新排列")
                self._apply()
                return
            # 投影機上的模式要守住位置（例如手機旋轉後視窗自己變大小）
            if (self.mode != PRESENTER and not self.hidden and self._last_rect
                    and self._enforce_count < self.MAX_ENFORCE):
                cur = self.win.get_rect(self.hwnd)
                if cur is not None and not cur.close_to(self._last_rect):
                    self._enforce_count += 1
                    self._apply()

    # ---------- 內部 ----------
    def _monitor_signature(self):
        return tuple((m.rect, m.primary) for m in self.win.list_monitors())

    def _apply(self) -> None:
        if self.hwnd is None:
            return
        monitors = self.win.list_monitors()
        self._monitor_sig = tuple((m.rect, m.primary) for m in monitors)
        if self.hidden:
            self.win.show(self.hwnd, False)
            self._last_rect = None
            return
        laptop, projector = pick_monitors(monitors, self.cfg.get("projector_monitor"))
        target = projector or laptop     # 只有一個螢幕時，直接在筆電上預覽
        if self.mode == PRESENTER:
            p = self.cfg.get("presenter", {})
            rect = anchored(laptop.work, self.aspect, p.get("height_ratio", 0.6),
                            p.get("margin", 24), p.get("corner", "top-right"))
            borderless, topmost = False, bool(p.get("topmost", True))
        elif self.mode == PHONE:
            # 視窗蓋滿投影機，影像會自動保持比例、旁邊補黑邊
            rect, borderless, topmost = target.rect, True, True
        else:
            p = self.cfg.get("pip", {})
            rect = anchored(target.rect, self.aspect, p.get("height_ratio", 0.55),
                            p.get("margin", 32), p.get("corner", "bottom-right"))
            borderless, topmost = True, True
        self.win.set_borderless(self.hwnd, borderless)
        self.win.place(self.hwnd, rect, topmost)
        self.win.show(self.hwnd, True)
        self._last_rect = rect
