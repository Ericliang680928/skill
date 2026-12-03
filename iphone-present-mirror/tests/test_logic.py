import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from controller import PHONE, PIP, PRESENTER, Controller, parse_tag  # noqa: E402
from keys import parse_hotkey  # noqa: E402
from layout import Monitor, Rect, anchored, pick_monitors, valid_aspect  # noqa: E402
from present_mirror import DEFAULT_CONFIG  # noqa: E402

LAPTOP = Monitor(Rect(0, 0, 1920, 1080), Rect(0, 0, 1920, 1040), True, "laptop")
PROJ = Monitor(Rect(1920, 0, 3840, 1080), Rect(1920, 0, 3840, 1080), False, "projector")


class FakeWin:
    def __init__(self, monitors):
        self.monitors = monitors
        self.windows = {}          # hwnd -> rect
        self.pid_of = {}
        self.calls = []
        self.visible = {}
        self.borderless = {}
        self.topmost = {}

    def list_monitors(self):
        return list(self.monitors)

    def find_window(self, pid=None, process_names=None, title_contains=None):
        for h, p in self.pid_of.items():
            if h not in self.windows or not self.visible.get(h, True):
                continue
            if (pid is not None and p == pid) or (pid is None and p in (process_names or [])):
                return h
        return None

    def is_window(self, h):
        return h in self.windows

    def client_size(self, h):
        r = self.windows[h]
        return r.width, r.height

    def get_rect(self, h):
        return self.windows.get(h)

    def set_borderless(self, h, b):
        self.borderless[h] = b

    def place(self, h, rect, topmost):
        self.windows[h] = rect
        self.topmost[h] = topmost
        self.calls.append(("place", rect))

    def show(self, h, v):
        self.visible[h] = v


class LayoutTests(unittest.TestCase):
    def test_pick(self):
        self.assertEqual(pick_monitors([PROJ, LAPTOP]), (LAPTOP, PROJ))
        self.assertEqual(pick_monitors([LAPTOP]), (LAPTOP, None))
        self.assertEqual(pick_monitors([LAPTOP, PROJ], 0), (PROJ, LAPTOP))

    def test_anchored_bottom_right(self):
        r = anchored(PROJ.rect, 0.5, 0.5, 10, "bottom-right")
        self.assertEqual((r.width, r.height), (270, 540))
        self.assertEqual((r.right, r.bottom), (3830, 1070))

    def test_anchored_wide_clamped(self):
        r = anchored(Rect(0, 0, 400, 1000), 2.0, 1.0, 0, "top-left")
        self.assertEqual((r.width, r.height), (400, 200))

    def test_valid_aspect(self):
        self.assertAlmostEqual(valid_aspect(1179, 2556), 0.4613, places=3)
        self.assertIsNone(valid_aspect(0, 10))
        self.assertIsNone(valid_aspect(5000, 10))


class KeyTests(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse_hotkey("F9"), (0, 0x78))
        self.assertEqual(parse_hotkey("Ctrl+Alt+p"), (0x3, ord("P")))
        self.assertEqual(parse_hotkey("ctrl+F12"), (0x2, 0x7B))
        with self.assertRaises(ValueError):
            parse_hotkey("F12")
        with self.assertRaises(ValueError):
            parse_hotkey("Hyper+F1")

    def test_default_hotkeys_valid(self):
        for k in DEFAULT_CONFIG["hotkeys"].values():
            parse_hotkey(k)


class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.win = FakeWin([LAPTOP, PROJ])
        self.focus = 0
        self.ctrl = Controller(self.win, DEFAULT_CONFIG, focus_ppt=self._focus)
        self.ctrl.set_receiver_pid(42)

    def _focus(self):
        self.focus += 1

    def connect(self, size=Rect(0, 0, 590, 1278)):
        self.win.windows[7] = size
        self.win.pid_of[7] = 42
        self.ctrl.tick()

    def test_connect_places_on_laptop(self):
        self.connect()
        r = self.win.windows[7]
        self.assertTrue(LAPTOP.work.left <= r.left and r.right <= LAPTOP.work.right)
        self.assertFalse(self.win.borderless[7])
        self.assertAlmostEqual(self.ctrl.aspect, 590 / 1278)

    def test_phone_fullscreen_on_projector(self):
        self.connect()
        self.ctrl.set_mode(PHONE)
        self.assertEqual(self.win.windows[7], PROJ.rect)
        self.assertTrue(self.win.borderless[7] and self.win.topmost[7])

    def test_pip_inside_projector(self):
        self.connect()
        self.ctrl.set_mode(PIP)
        r = self.win.windows[7]
        self.assertTrue(PROJ.rect.left < r.left and r.right <= PROJ.rect.right)
        self.assertEqual(r.bottom, PROJ.rect.bottom - 32)

    def test_presenter_refocuses_ppt(self):
        self.connect()
        self.ctrl.set_mode(PHONE)
        self.ctrl.set_mode(PRESENTER)
        self.assertEqual(self.focus, 1)

    def test_hide_and_show(self):
        self.connect()
        self.ctrl.set_mode(PHONE)
        self.ctrl.toggle_hidden()
        self.assertFalse(self.win.visible[7])
        self.ctrl.toggle_hidden()
        self.assertTrue(self.win.visible[7])
        self.assertEqual(self.win.windows[7], PROJ.rect)

    def test_enforce_position_then_give_up(self):
        self.connect()
        self.ctrl.set_mode(PHONE)
        n = len(self.win.calls)
        for _ in range(10):
            self.win.windows[7] = Rect(0, 0, 100, 100)   # 視窗自己跑掉
            self.ctrl.tick()
        self.assertEqual(len(self.win.calls) - n, Controller.MAX_ENFORCE)

    def test_disconnect_and_reconnect(self):
        self.connect()
        del self.win.windows[7]
        self.ctrl.tick()
        self.assertIsNone(self.ctrl.hwnd)
        self.connect()
        self.assertEqual(self.ctrl.hwnd, 7)

    def test_monitor_change_reapplies(self):
        self.connect()
        self.ctrl.set_mode(PHONE)
        self.win.monitors = [LAPTOP]               # 拔掉投影機
        self.ctrl.tick()
        self.assertEqual(self.win.windows[7], LAPTOP.rect)

    def test_slide_tags(self):
        self.connect()
        self.ctrl.on_slide(PHONE)
        self.assertEqual((self.ctrl.mode, self.ctrl.auto), (PHONE, True))
        self.ctrl.on_slide(None)
        self.assertEqual(self.ctrl.mode, PRESENTER)
        self.ctrl.set_mode(PIP)                    # 手動切換
        self.ctrl.on_slide(None)
        self.assertEqual(self.ctrl.mode, PIP)      # 手動模式不被無標籤頁覆蓋

    def test_parse_tag(self):
        self.assertEqual(parse_tag("示範 #Phone 操作"), PHONE)
        self.assertEqual(parse_tag("#pip"), PIP)
        self.assertIsNone(parse_tag(""))
        self.assertIsNone(parse_tag(None))

    def test_find_by_process_name(self):
        ctrl = Controller(self.win, DEFAULT_CONFIG)        # 沒有 PID，用執行檔名稱找
        self.win.windows[9] = Rect(0, 0, 600, 1300)
        self.win.pid_of[9] = "uxplay-windows.exe"
        ctrl.tick()
        self.assertEqual(ctrl.hwnd, 9)

    def test_rotate(self):
        self.connect()
        a = self.ctrl.aspect
        self.ctrl.rotate()
        self.assertAlmostEqual(self.ctrl.aspect, 1 / a)


if __name__ == "__main__":
    unittest.main()
