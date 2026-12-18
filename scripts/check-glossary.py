#!/usr/bin/env python3
"""共用名詞只留一份（#297）。

`template/CONTEXT.md` 標記之間是共用名詞的正本，根目錄 `CONTEXT.md` 只放腳手架專用的詞。
同一個 `###` 名詞出現在兩份就 exit 1。擋的是重複長回來，不是同步。

    python3 scripts/check-glossary.py
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
START = "<!-- fac:shared:start -->"
END = "<!-- fac:shared:end -->"


def terms(text):
    # 名詞是 `### ` 之後、英文括號之前那一段。
    return {m.group(1).split(" (")[0].strip() for m in re.finditer(r"^### (.+)$", text, re.M)}


def main():
    tpl = (ROOT / "template/CONTEXT.md").read_text(encoding="utf-8")
    if START not in tpl or END not in tpl:
        print("template/CONTEXT.md 找不到 fac:shared 標記")
        return 1
    shared = terms(tpl.split(START, 1)[1].split(END, 1)[0])
    local = terms((ROOT / "CONTEXT.md").read_text(encoding="utf-8"))
    both = sorted(shared & local)
    if both:
        print("這幾個名詞同時在 CONTEXT.md 與 template/CONTEXT.md 的共用段：")
        for t in both:
            print(f"  {t}")
        print("正本在範本。從根目錄那份拿掉，要補的解釋補進範本。")
        return 1
    print(f"ok：共用 {len(shared)} 個、腳手架專用 {len(local)} 個，沒有重複")
    return 0


if __name__ == "__main__":
    sys.exit(main())
