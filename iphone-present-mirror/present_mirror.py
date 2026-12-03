"""iPhone 簡報鏡像：iPhone 透過 AirPlay 投到 Windows，搭配 PowerPoint 用快捷鍵切換畫面。

用法：
    python present_mirror.py            # 啟動（系統匣圖示 + 快捷鍵）
    python present_mirror.py --check    # 上台前環境檢查
"""
from __future__ import annotations

import argparse
import copy
import json
import logging
import os
import shutil
import subprocess
import sys
import threading
import time

from controller import MODE_LABEL, PHONE, PIP, PRESENTER, Controller
from keys import parse_hotkey
from layout import pick_monitors

APP_NAME = "iPhone 簡報鏡像"
BASE_DIR = os.path.dirname(sys.executable if getattr(sys, "frozen", False)
                           else os.path.abspath(__file__))
log = logging.getLogger("present_mirror")

DEFAULT_CONFIG = {
    "receiver": {
        "command": [r"C:\msys64\ucrt64\bin\uxplay.exe",
                    "-n", "PresentMirror", "-nh", "-vs", "d3d11videosink"],
        "window_title_contains": "",
        "auto_restart": True,
    },
    "projector_monitor": None,
    "phone_aspect": 0.4615,
    "presenter": {"corner": "top-right", "height_ratio": 0.6, "margin": 24, "topmost": True},
    "pip": {"corner": "bottom-right", "height_ratio": 0.55, "margin": 32},
    "hotkeys": {"presenter": "F9", "phone": "F10", "pip": "F11",
                "hide": "F8", "rotate": "Ctrl+F8"},
    "powerpoint": {"auto_switch": True, "phone_tag": "#phone", "pip_tag": "#pip",
                   "poll_seconds": 0.4},
}


def _merge(base: dict, extra: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in extra.items():
        if k.startswith("_"):
            continue  # 註解欄位
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load_config(path: str) -> dict:
    if not os.path.exists(path):
        return copy.deepcopy(DEFAULT_CONFIG)
    with open(path, encoding="utf-8-sig") as f:
        return _merge(DEFAULT_CONFIG, json.load(f))


class Receiver:
    """負責啟動 / 重啟 UxPlay（AirPlay 接收器）。"""

    def __init__(self, command, log_path):
        self.command = list(command or [])
        self.log_path = log_path
        self.proc = None
        self._log = None

    @property
    def enabled(self) -> bool:
        return bool(self.command)

    @property
    def pid(self):
        return self.proc.pid if self.proc else None

    def resolve_exe(self):
        exe = self.command[0]
        return exe if os.path.isfile(exe) else shutil.which(exe)

    def start(self) -> None:
        exe = self.resolve_exe()
        if not exe:
            raise FileNotFoundError(self.command[0])
        env = os.environ.copy()
        env["PATH"] = os.path.dirname(exe) + os.pathsep + env.get("PATH", "")
        self._log = open(self.log_path, "ab")
        self.proc = subprocess.Popen([exe] + self.command[1:], stdout=self._log,
                                     stderr=subprocess.STDOUT, env=env,
                                     creationflags=0x08000000)  # CREATE_NO_WINDOW
        log.info("已啟動接收器 %s（PID %s）", exe, self.proc.pid)

    def alive(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def stop(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(3)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        if self._log:
            self._log.close()
            self._log = None


# ------------------------------------------------------------------ 檢查模式
def run_check(cfg: dict, win) -> int:
    ok = True

    def line(passed, text, hint=""):
        nonlocal ok
        ok &= bool(passed) or passed is None
        mark = "⚠️ " if passed is None else ("✅" if passed else "❌")
        print(f"{mark} {text}" + (f"\n     → {hint}" if hint and not passed else ""))

    print(f"=== {APP_NAME}：環境檢查 ===\n")
    cmd = cfg["receiver"]["command"]
    if cmd:
        exe = Receiver(cmd, os.devnull).resolve_exe()
        line(bool(exe), f"UxPlay：{exe or cmd[0]}", "請依 README 第 1 步安裝，或修改 config.json 的 receiver.command")
    else:
        line(bool(cfg["receiver"]["window_title_contains"]), "使用其他接收器（依視窗標題尋找）",
             "請設定 receiver.window_title_contains")

    sc = subprocess.run(["sc", "query", "Bonjour Service"], capture_output=True,
                        text=True, errors="ignore")
    line("RUNNING" in sc.stdout, "Bonjour 服務執行中", "請安裝 Bonjour（README 第 1 步），或在「服務」中啟動 Bonjour Service")

    tl = subprocess.run(["tasklist", "/FI", "IMAGENAME eq uxplay.exe"], capture_output=True,
                        text=True, errors="ignore")
    line(None if "uxplay.exe" in tl.stdout.lower() else True,
         "沒有其他 UxPlay 在執行" if "uxplay.exe" not in tl.stdout.lower()
         else "已有 uxplay.exe 在執行，本程式啟動時可能會衝突，請先關掉")

    monitors = win.list_monitors()
    print(f"\n偵測到 {len(monitors)} 個螢幕：")
    for i, m in enumerate(monitors):
        print(f"   [{i}] {m.name}  {m.rect.width}x{m.rect.height}" + ("  （主螢幕/筆電）" if m.primary else ""))
    laptop, projector = pick_monitors(monitors, cfg.get("projector_monitor"))
    line(projector is not None,
         f"投影機螢幕：{projector.name if projector else '無'}",
         "目前只有一個螢幕（可以練習，但上台請接投影機並設成「延伸」：Win+P → 延伸）")

    try:
        import win32com.client  # noqa: F401
        line(True, "pywin32 已安裝（PowerPoint 自動切換可用）")
    except ImportError:
        line(False, "pywin32 未安裝", "pip install -r requirements.txt")
    try:
        import pystray  # noqa: F401
        line(True, "pystray 已安裝（系統匣圖示可用）")
    except ImportError:
        line(None, "pystray 未安裝，將以命令列模式執行（pip install -r requirements.txt）")

    for name, key in cfg["hotkeys"].items():
        try:
            parse_hotkey(key)
        except ValueError as e:
            line(False, f"快捷鍵 {name}={key} 無效", str(e))

    print("\n提醒：iPhone 與電腦要在同一個網路；場地 Wi-Fi 不通時改用 iPhone 個人熱點。")
    print("\n結果：" + ("全部通過，可以上台！" if ok else "有項目需要處理。"))
    return 0 if ok else 1


# ------------------------------------------------------------------ 系統匣
def make_icon_image():
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((4, 10, 60, 54), radius=6, fill=(37, 99, 235))      # 螢幕
    d.rounded_rectangle((34, 4, 54, 60), radius=5, fill=(255, 255, 255))    # 手機
    d.rounded_rectangle((37, 9, 51, 53), radius=2, fill=(30, 41, 59))
    return img


def run_tray(ctrl: Controller, on_quit, hotkey_cfg: dict):
    import pystray
    from pystray import Menu, MenuItem as Item

    def mode_item(mode, key):
        return Item(f"{MODE_LABEL[mode]}\t{hotkey_cfg.get(key, '')}",
                    lambda icon, item: ctrl.set_mode(mode),
                    checked=lambda item: ctrl.mode == mode and not ctrl.hidden, radio=True)

    def open_log(icon, item):
        os.startfile(os.path.join(BASE_DIR, "present_mirror.log"))

    def quit_(icon, item):
        icon.stop()

    icon = pystray.Icon("present_mirror", make_icon_image(), APP_NAME, menu=Menu(
        Item(lambda item: ctrl.status(), None, enabled=False),
        Menu.SEPARATOR,
        mode_item(PRESENTER, "presenter"),
        mode_item(PHONE, "phone"),
        mode_item(PIP, "pip"),
        Item(f"隱藏手機畫面\t{hotkey_cfg.get('hide', '')}", lambda icon, item: ctrl.toggle_hidden(),
             checked=lambda item: ctrl.hidden),
        Item(f"切換橫/直向\t{hotkey_cfg.get('rotate', '')}", lambda icon, item: ctrl.rotate()),
        Menu.SEPARATOR,
        Item("開啟紀錄檔", open_log),
        Item("結束", quit_),
    ))

    def notify(msg):
        log.info(msg)
        try:
            icon.title = f"{APP_NAME}｜{ctrl.status()}"
            icon.notify(msg, APP_NAME)
        except Exception:
            pass

    ctrl.notify = notify
    icon.run()
    on_quit()


# ------------------------------------------------------------------ 主程式
def main() -> int:
    ap = argparse.ArgumentParser(description=APP_NAME)
    ap.add_argument("--check", action="store_true", help="環境檢查")
    ap.add_argument("--config", default=os.path.join(BASE_DIR, "config.json"))
    args = ap.parse_args()

    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if os.name != "nt":
        print("這個程式只能在 Windows 上執行。")
        return 1

    import wincontrol as win
    win.set_dpi_aware()
    try:
        cfg = load_config(args.config)
    except (OSError, ValueError) as e:
        win.message_box(f"config.json 讀取失敗：\n{e}", error=True)
        return 1
    if args.check:
        return run_check(cfg, win)

    handlers = [logging.FileHandler(os.path.join(BASE_DIR, "present_mirror.log"), encoding="utf-8")]
    if sys.stdout:
        handlers.append(logging.StreamHandler(sys.stdout))
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s",
                        datefmt="%H:%M:%S", handlers=handlers)

    if not win.acquire_single_instance():
        win.message_box("程式已經在執行了（請看右下角系統匣）。")
        return 1

    bindings = {}
    try:
        for name, key in cfg["hotkeys"].items():
            bindings[name] = parse_hotkey(key)
    except ValueError as e:
        win.message_box(f"快捷鍵設定錯誤：{e}", error=True)
        return 1

    receiver = Receiver(cfg["receiver"]["command"], os.path.join(BASE_DIR, "uxplay.log"))
    if receiver.enabled:
        try:
            receiver.start()
        except FileNotFoundError:
            win.message_box("找不到 UxPlay：\n" + cfg["receiver"]["command"][0]
                            + "\n\n請先依 README 安裝，或修改 config.json。", error=True)
            return 1

    ctrl = Controller(win, cfg)
    ctrl.set_receiver_pid(receiver.pid)
    from ppt import PowerPointWatcher
    ppt = PowerPointWatcher(ctrl, cfg)
    ctrl.focus_ppt = ppt.request_activate
    ppt.start()

    actions = {"presenter": lambda: ctrl.set_mode(PRESENTER), "phone": lambda: ctrl.set_mode(PHONE),
               "pip": lambda: ctrl.set_mode(PIP), "hide": ctrl.toggle_hidden, "rotate": ctrl.rotate}
    hk = win.HotkeyListener(bindings, lambda name: actions[name]())
    hk.start()
    hk.ready.wait(2)
    if hk.failed:
        msg = "以下快捷鍵被其他程式占用，請在 config.json 改用別的鍵：\n" + \
              "\n".join(f"{n}（{cfg['hotkeys'][n]}）" for n in hk.failed)
        log.warning(msg)
        win.message_box(msg)

    stop = threading.Event()

    def ticker():
        backoff = 1.0
        while not stop.wait(0.5):
            try:
                if receiver.enabled and not receiver.alive() and cfg["receiver"].get("auto_restart", True):
                    log.warning("接收器結束了，%.0f 秒後重新啟動（詳見 uxplay.log）", backoff)
                    if stop.wait(backoff):
                        break
                    receiver.stop()
                    receiver.start()
                    ctrl.set_receiver_pid(receiver.pid)
                    backoff = min(backoff * 2, 30)
                elif receiver.alive():
                    backoff = 1.0
                ctrl.tick()
            except Exception:
                log.exception("背景檢查失敗")

    threading.Thread(target=ticker, daemon=True, name="ticker").start()
    cmd = cfg["receiver"]["command"]
    name = cmd[cmd.index("-n") + 1] if "-n" in cmd[:-1] else "這台電腦"
    log.info("就緒。iPhone：控制中心 → 螢幕鏡像輸出 → 選「%s」", name)

    def shutdown():
        stop.set()
        hk.stop()
        ppt.stop()
        receiver.stop()
        log.info("已結束")

    try:
        import pystray  # noqa: F401
        import PIL  # noqa: F401
    except ImportError:
        print("（未安裝 pystray/Pillow，以命令列模式執行，按 Ctrl+C 結束）")
        ctrl.notify = lambda msg: log.info(msg)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass
        shutdown()
        return 0

    run_tray(ctrl, shutdown, cfg["hotkeys"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
