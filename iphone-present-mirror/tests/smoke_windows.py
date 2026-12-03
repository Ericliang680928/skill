"""在真的 Windows 上測試視窗控制（GitHub Actions 建置安裝檔前會執行）。
用記事本當作「鏡像視窗」，確認找得到、能移動、能去掉邊框、能隱藏。"""
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import wincontrol as win  # noqa: E402
from keys import parse_hotkey  # noqa: E402
from layout import Rect  # noqa: E402


def wait_for(fn, timeout=15):
    end = time.time() + timeout
    while time.time() < end:
        v = fn()
        if v:
            return v
        time.sleep(0.3)
    return None


def main():
    win.set_dpi_aware()
    mons = win.list_monitors()
    print("monitors:", mons)
    assert mons, "no monitors"

    p = subprocess.Popen(["notepad.exe"])
    try:
        hwnd = wait_for(lambda: win.find_window(process_names=["notepad.exe"]))
        assert hwnd, "notepad window not found by process name"
        print("found hwnd", hwnd, win.get_title(hwnd), win.process_name(p.pid) or "(pid differs)")
        assert win.process_running(["notepad.exe"])

        target = Rect(50, 60, 50 + 400, 60 + 700)
        win.set_borderless(hwnd, True)
        win.place(hwnd, target, topmost=True)
        got = wait_for(lambda: win.get_rect(hwnd) if win.get_rect(hwnd).close_to(target) else None, 5)
        print("rect after place:", win.get_rect(hwnd))
        assert got, "window did not move to target"

        win.set_borderless(hwnd, False)
        win.show(hwnd, False)
        time.sleep(0.5)
        assert win.find_window(process_names=["notepad.exe"]) is None, "hidden window still found"
        win.show(hwnd, True)
        assert win.is_window(hwnd)

        hk = win.HotkeyListener({"t": parse_hotkey("Ctrl+Alt+Shift+F9")}, lambda n: None)
        hk.start()
        hk.ready.wait(3)
        print("hotkey register failed:", hk.failed)
        hk.stop()
    finally:
        subprocess.run(["taskkill", "/F", "/IM", "notepad.exe"], capture_output=True)
    print("SMOKE OK")


if __name__ == "__main__":
    main()
