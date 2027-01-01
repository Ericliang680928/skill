#!/usr/bin/env python3
"""建立一支新影片的資料夾；主資料夾沒有 STYLE_GUIDE.md 時一併建立。不覆蓋任何既有檔案。"""
import argparse
import datetime
import re
import shutil
import sys
from pathlib import Path

SUBDIRS = ("1_素材", "2_剪輯檔", "3_成品", "4_封面")
TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "STYLE_GUIDE.md"


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")  # Windows 主控台預設不是 UTF-8
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("name", help="影片名稱")
    p.add_argument("--root", default="影片剪輯", help="主資料夾（預設：./影片剪輯）")
    a = p.parse_args()

    # 去掉檔名不允許的字元，以及會干擾 ffmpeg 濾鏡語法的字元
    name = re.sub(r"[\\/:*?\"<>|'\[\],;%\x00-\x1f]+", "_", a.name).strip(" ._")
    if not name:
        p.error("影片名稱不能是空的")

    root = Path(a.root).expanduser()
    project = root / f"{datetime.date.today():%Y-%m-%d}_{name}"
    for d in SUBDIRS:
        (project / d).mkdir(parents=True, exist_ok=True)

    guide = root / "STYLE_GUIDE.md"
    if not guide.exists():
        shutil.copyfile(TEMPLATE, guide)
        print(f"已建立 Style Guide：{guide.resolve()}")
    print(f"影片資料夾：{project.resolve()}")


if __name__ == "__main__":
    main()
