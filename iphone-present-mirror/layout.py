"""螢幕幾何計算（純 Python，不依賴 Windows，可單獨測試）。"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence, Tuple

CORNERS = ("top-left", "top-right", "bottom-left", "bottom-right")


@dataclass(frozen=True)
class Rect:
    left: int
    top: int
    right: int
    bottom: int

    @property
    def width(self) -> int:
        return self.right - self.left

    @property
    def height(self) -> int:
        return self.bottom - self.top

    def xywh(self) -> Tuple[int, int, int, int]:
        return self.left, self.top, self.width, self.height

    def close_to(self, other: "Rect", tol: int = 2) -> bool:
        return all(abs(a - b) <= tol for a, b in zip(
            (self.left, self.top, self.right, self.bottom),
            (other.left, other.top, other.right, other.bottom)))


@dataclass(frozen=True)
class Monitor:
    rect: Rect          # 整個螢幕
    work: Rect          # 扣掉工作列的可用區域
    primary: bool
    name: str = ""


def pick_monitors(monitors: Sequence[Monitor],
                  projector_index: Optional[int] = None
                  ) -> Tuple[Monitor, Optional[Monitor]]:
    """回傳 (筆電螢幕, 投影機螢幕)。只有一個螢幕時投影機為 None。"""
    if not monitors:
        raise ValueError("找不到任何螢幕")
    laptop = next((m for m in monitors if m.primary), monitors[0])
    if projector_index is not None and 0 <= projector_index < len(monitors):
        projector = monitors[projector_index]
        if projector == laptop:
            # 使用者指定主螢幕當投影機 → 筆電改用另一個螢幕
            others = [m for m in monitors if m != projector]
            laptop = others[0] if others else projector
            return laptop, projector
        return laptop, projector
    others = [m for m in monitors if m != laptop]
    return laptop, (others[0] if others else None)


def anchored(container: Rect, aspect: float, height_ratio: float,
             margin: int = 0, corner: str = "bottom-right") -> Rect:
    """在 container 的某個角落放一個寬高比為 aspect(寬/高) 的方框。"""
    if corner not in CORNERS:
        raise ValueError(f"corner 必須是 {CORNERS} 之一")
    aspect = max(aspect, 0.05)
    avail_w = max(container.width - 2 * margin, 1)
    avail_h = max(container.height - 2 * margin, 1)
    h = min(round(container.height * height_ratio), avail_h)
    w = round(h * aspect)
    if w > avail_w:
        w = avail_w
        h = round(w / aspect)
    left = container.left + margin if "left" in corner else container.right - margin - w
    top = container.top + margin if corner.startswith("top") else container.bottom - margin - h
    return Rect(left, top, left + w, top + h)


def valid_aspect(width: int, height: int) -> Optional[float]:
    """由視窗尺寸推算手機畫面比例；尺寸不合理時回傳 None。"""
    if width <= 0 or height <= 0:
        return None
    a = width / height
    return a if 0.3 <= a <= 3.4 else None
