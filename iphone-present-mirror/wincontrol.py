"""Windows 視窗、螢幕、快捷鍵操作（只用 ctypes，不需額外套件）。只能在 Windows 匯入。"""
from __future__ import annotations

import ctypes
import logging
import threading
from ctypes import wintypes
from typing import Callable, Dict, List, Optional, Tuple

from layout import Monitor, Rect

log = logging.getLogger("present_mirror")

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

GWL_STYLE = -16
WS_CAPTION, WS_THICKFRAME, WS_SYSMENU = 0x00C00000, 0x00040000, 0x00080000
WS_MINIMIZEBOX, WS_MAXIMIZEBOX = 0x00020000, 0x00010000
FRAME_BITS = WS_CAPTION | WS_THICKFRAME | WS_SYSMENU | WS_MINIMIZEBOX | WS_MAXIMIZEBOX
SWP_NOSIZE, SWP_NOMOVE, SWP_NOZORDER = 0x1, 0x2, 0x4
SWP_NOACTIVATE, SWP_FRAMECHANGED, SWP_SHOWWINDOW = 0x10, 0x20, 0x40
HWND_TOPMOST, HWND_NOTOPMOST = -1, -2
SW_HIDE, SW_SHOWNOACTIVATE, SW_RESTORE = 0, 4, 9
WM_HOTKEY, WM_QUIT = 0x0312, 0x0012
MOD_NOREPEAT = 0x4000
ERROR_ALREADY_EXISTS = 183

_GetLongPtr = getattr(user32, "GetWindowLongPtrW", user32.GetWindowLongW)
_SetLongPtr = getattr(user32, "SetWindowLongPtrW", user32.SetWindowLongW)
_GetLongPtr.restype = ctypes.c_ssize_t
_GetLongPtr.argtypes = [wintypes.HWND, ctypes.c_int]
_SetLongPtr.restype = ctypes.c_ssize_t
_SetLongPtr.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                                ctypes.c_int, ctypes.c_int, wintypes.UINT]
user32.SetWindowPos.restype = wintypes.BOOL

WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
MONITORENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC,
                                     ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)


class MONITORINFOEXW(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD),
                ("szDevice", wintypes.WCHAR * 32)]


def _rect(r: wintypes.RECT) -> Rect:
    return Rect(r.left, r.top, r.right, r.bottom)


def set_dpi_aware() -> None:
    """使用實際像素座標，避免 125%/150% 縮放時位置跑掉。"""
    try:
        if user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):  # PER_MONITOR_AWARE_V2
            return
    except (AttributeError, OSError):
        pass
    try:
        ctypes.WinDLL("shcore").SetProcessDpiAwareness(2)
    except (AttributeError, OSError):
        user32.SetProcessDPIAware()


def list_monitors() -> List[Monitor]:
    out: List[Monitor] = []

    def cb(hmon, _hdc, _rc, _lp):
        info = MONITORINFOEXW()
        info.cbSize = ctypes.sizeof(info)
        if user32.GetMonitorInfoW(hmon, ctypes.byref(info)):
            out.append(Monitor(_rect(info.rcMonitor), _rect(info.rcWork),
                               bool(info.dwFlags & 1), info.szDevice))
        return True

    proc = MONITORENUMPROC(cb)
    user32.EnumDisplayMonitors(None, None, proc, 0)
    return out


def get_title(hwnd) -> str:
    n = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, buf, n + 1)
    return buf.value


def get_rect(hwnd) -> Optional[Rect]:
    r = wintypes.RECT()
    return _rect(r) if user32.GetWindowRect(hwnd, ctypes.byref(r)) else None


def client_size(hwnd) -> Tuple[int, int]:
    r = wintypes.RECT()
    if not user32.GetClientRect(hwnd, ctypes.byref(r)):
        return 0, 0
    return r.right - r.left, r.bottom - r.top


def is_window(hwnd) -> bool:
    return bool(user32.IsWindow(hwnd))


def find_window(pid: Optional[int] = None, title_contains: Optional[str] = None):
    """找出指定程序（或標題含某字）最大的可見視窗。"""
    best, best_area = None, 0
    needle = (title_contains or "").lower()

    def cb(hwnd, _lp):
        nonlocal best, best_area
        if not user32.IsWindowVisible(hwnd):
            return True
        if pid is not None:
            p = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
            if p.value != pid:
                return True
        elif needle:
            if needle not in get_title(hwnd).lower():
                return True
        else:
            return True
        r = get_rect(hwnd)
        area = r.width * r.height if r else 0
        if area > best_area:
            best, best_area = hwnd, area
        return True

    proc = WNDENUMPROC(cb)
    user32.EnumWindows(proc, 0)
    return best


def set_borderless(hwnd, borderless: bool) -> None:
    style = _GetLongPtr(hwnd, GWL_STYLE)
    new = (style & ~FRAME_BITS) if borderless else (style | FRAME_BITS)
    if new != style:
        _SetLongPtr(hwnd, GWL_STYLE, new)
        user32.SetWindowPos(hwnd, None, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER
                            | SWP_NOACTIVATE | SWP_FRAMECHANGED)


def place(hwnd, rect: Rect, topmost: bool) -> None:
    if user32.IsZoomed(hwnd) or user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, SW_RESTORE)
    x, y, w, h = rect.xywh()
    ok = user32.SetWindowPos(hwnd, HWND_TOPMOST if topmost else HWND_NOTOPMOST, x, y, w, h,
                             SWP_NOACTIVATE | SWP_SHOWWINDOW | SWP_FRAMECHANGED)
    if not ok:
        log.warning("無法移動視窗（錯誤碼 %s）", ctypes.get_last_error())


def show(hwnd, visible: bool) -> None:
    user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE if visible else SW_HIDE)


def message_box(text: str, title: str = "iPhone 簡報鏡像", error: bool = False) -> None:
    user32.MessageBoxW(None, text, title, 0x10 if error else 0x40)


_mutex = None


def acquire_single_instance(name: str = "Local\\PresentMirrorSingleton") -> bool:
    global _mutex
    _mutex = kernel32.CreateMutexW(None, False, name)
    return ctypes.get_last_error() != ERROR_ALREADY_EXISTS


class HotkeyListener(threading.Thread):
    """用 RegisterHotKey 註冊全域快捷鍵（PowerPoint 放映中也有效）。"""

    def __init__(self, bindings: Dict[str, Tuple[int, int]], callback: Callable[[str], None]):
        super().__init__(daemon=True, name="hotkeys")
        self.bindings = bindings
        self.callback = callback
        self.failed: List[str] = []
        self.ready = threading.Event()
        self._tid = None

    def run(self) -> None:
        self._tid = kernel32.GetCurrentThreadId()
        ids = {}
        for i, (name, (mods, vk)) in enumerate(self.bindings.items(), start=1):
            if user32.RegisterHotKey(None, i, mods | MOD_NOREPEAT, vk):
                ids[i] = name
            else:
                self.failed.append(name)
        self.ready.set()
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == WM_HOTKEY and msg.wParam in ids:
                try:
                    self.callback(ids[msg.wParam])
                except Exception:
                    log.exception("快捷鍵處理失敗")
        for i in ids:
            user32.UnregisterHotKey(None, i)

    def stop(self) -> None:
        if self._tid:
            user32.PostThreadMessageW(self._tid, WM_QUIT, 0, 0)
