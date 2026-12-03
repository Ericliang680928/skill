"""快捷鍵字串解析，例如 "F9"、"Ctrl+Alt+P"（純 Python）。"""
from __future__ import annotations

from typing import Tuple

MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_WIN = 0x1, 0x2, 0x4, 0x8

_MODS = {"alt": MOD_ALT, "ctrl": MOD_CONTROL, "control": MOD_CONTROL,
         "shift": MOD_SHIFT, "win": MOD_WIN}
_NAMED = {"pause": 0x13, "scrolllock": 0x91, "insert": 0x2D, "home": 0x24,
          "end": 0x23, "pageup": 0x21, "pagedown": 0x22, "space": 0x20}


def parse_hotkey(text: str) -> Tuple[int, int]:
    """回傳 (modifiers, virtual-key code)。"""
    parts = [p.strip().lower() for p in text.split("+") if p.strip()]
    if not parts:
        raise ValueError("快捷鍵是空的")
    mods = 0
    for p in parts[:-1]:
        if p not in _MODS:
            raise ValueError(f"不認得的修飾鍵：{p}")
        mods |= _MODS[p]
    key = parts[-1]
    if key.startswith("f") and key[1:].isdigit() and 1 <= int(key[1:]) <= 24:
        n = int(key[1:])
        if n == 12 and mods == 0:
            raise ValueError("Windows 保留單獨的 F12，請改用其他鍵或加上 Ctrl")
        return mods, 0x70 + n - 1
    if len(key) == 1 and key.isalnum():
        return mods, ord(key.upper())
    if key in _NAMED:
        return mods, _NAMED[key]
    raise ValueError(f"不認得的按鍵：{key}")
