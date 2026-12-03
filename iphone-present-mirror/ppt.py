"""透過 COM 讀取 PowerPoint 放映中的投影片與備忘稿（需要 pywin32）。"""
from __future__ import annotations

import logging
import threading

from controller import Controller, parse_tag

log = logging.getLogger("present_mirror")
PP_PLACEHOLDER_BODY = 2


def _notes_text(slide) -> str:
    try:
        for shape in slide.NotesPage.Shapes:
            try:
                if shape.PlaceholderFormat.Type == PP_PLACEHOLDER_BODY and shape.HasTextFrame:
                    return shape.TextFrame.TextRange.Text or ""
            except Exception:
                continue
    except Exception:
        pass
    return ""


class PowerPointWatcher(threading.Thread):
    def __init__(self, controller: Controller, cfg: dict):
        super().__init__(daemon=True, name="powerpoint")
        self.ctrl = controller
        self.cfg = cfg.get("powerpoint", {})
        self.stop_event = threading.Event()
        self.activate_request = threading.Event()

    def request_activate(self) -> None:
        self.activate_request.set()

    def stop(self) -> None:
        self.stop_event.set()

    def run(self) -> None:
        try:
            import pythoncom
            import win32com.client
        except ImportError:
            log.warning("未安裝 pywin32，PowerPoint 自動切換停用（pip install pywin32）")
            return
        pythoncom.CoInitialize()
        poll = float(self.cfg.get("poll_seconds", 0.4))
        auto = bool(self.cfg.get("auto_switch", True))
        phone_tag = self.cfg.get("phone_tag", "#phone")
        pip_tag = self.cfg.get("pip_tag", "#pip")
        app, last = None, None
        try:
            while not self.stop_event.wait(poll):
                try:
                    if app is None:
                        app = win32com.client.GetActiveObject("PowerPoint.Application")
                    if app.SlideShowWindows.Count == 0:
                        last = None
                        self.activate_request.clear()
                        continue
                    ssw = app.SlideShowWindows(1)
                    if self.activate_request.is_set():
                        self.activate_request.clear()
                        ssw.Activate()
                    if not auto:
                        continue
                    slide = ssw.View.Slide
                    key = (slide.SlideID, slide.SlideIndex)
                    if key == last:
                        continue
                    last = key
                    tag = parse_tag(_notes_text(slide), phone_tag, pip_tag)
                    log.info("第 %s 頁%s", slide.SlideIndex, f"（標籤 {tag}）" if tag else "")
                    self.ctrl.on_slide(tag)
                except Exception:
                    # PowerPoint 沒開、放映結束、黑屏頁等都會到這裡，下次再試
                    app, last = None, None
        finally:
            pythoncom.CoUninitialize()
