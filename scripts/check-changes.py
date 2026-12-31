#!/usr/bin/env python3
"""改動說明。腳手架每一個會影響工廠的改動，附一份給廠主看的說明（腳手架 #351）。

工廠查得出跟腳手架最新版差什麼，靠的是這些說明：`upgrade-factory.py --diff` 讀它們，
控制台「與腳手架差異」那一頁照著列。漏寫的，那一項在工廠那邊只剩 commit 標題，
而且分不出關卡會變嚴還是變鬆，升級就要停下來等廠主。

一個檔案一項，一項只寫一件事：changes/<YYYY-MM-DD>-<短名>.json

    {
      "title":   "白話標題。廠主看得懂，不寫內部說法",
      "stations": ["規格・需求", "派工・合併"],  # 影響哪幾站的哪一個分類，照 template/.factory/parts.json。
                                                # 同一站只寫一個。以前的只寫站名，不用補（腳手架 #418）
      "before":  "改前，一句",
      "after":   "改後，一句",
      "gates":   "stricter" | "looser" | "same",   # 會多停下來等廠主、會少停、不變
      "gates_changed": ["verify"],              # 動到哪幾格：requirements、design、tasks、review、verify。
                                                # looser 一定要寫：控制台要列出放掉的是哪幾格（腳手架 #380）
      "issues":  [338]                          # 腳手架的 issue
    }

用法：
    check-changes.py                 每一份說明的形狀對
    check-changes.py --base <sha>    另外查 base 到 HEAD：改了 template/ 就要新增至少一份說明，
                                     新增的每一站都要寫分類。CI 跑這個

只改腳手架自己的東西（README、根目錄的 CLAUDE.md、docs/、scripts/）不用寫：它們不進工廠。
"""

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = "changes"
NAME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9][a-z0-9-]*\.json$")
GATES = ("stricter", "looser", "same")
GATE_IDS = ("requirements", "design", "tasks", "review", "verify")
# 進工廠的只有範本。
AFFECTS = ("template/",)
PARTS = "template/.factory/parts.json"


def categories(rel: str, text: str) -> list:
    """新增的說明，每一站都要寫分類，而且在分類表上（腳手架 #418）。"""
    parts = json.loads((ROOT / PARTS).read_text(encoding="utf-8"))["parts"]
    try:
        stations = json.loads(text).get("stations")
    except (ValueError, AttributeError):
        return []  # 形狀那一關已經說了
    bad, seen = [], set()
    for s in stations if isinstance(stations, list) else []:
        where, _, kind = str(s).partition("・")
        if where not in parts:
            bad.append(f"{rel}：「{s}」的「{where}」不在分類表上。可以寫的：{'、'.join(parts)}")
            continue
        can = parts[where]["own"] + parts[where]["common"]
        if kind not in can:
            bad.append(f"{rel}：「{s}」要寫成「{where}・<分類>」，可以選：{'｜'.join(can)}。"
                       f"真的沒有合適的，先在 {PARTS} 加一個，再填")
        if where in seen:
            bad.append(f"{rel}：「{where}」寫了兩次。同一站只寫一個分類；是兩件事就拆成兩份")
        seen.add(where)
    return bad


def shape(rel: str, text: str) -> list:
    bad = []
    if not NAME_RE.match(Path(rel).name):
        bad.append(f"{rel}：檔名要是 YYYY-MM-DD-<英文短名>.json")
    try:
        d = json.loads(text)
    except ValueError as e:
        return bad + [f"{rel}：解析不了：{e}"]
    if not isinstance(d, dict):
        return bad + [f"{rel}：要是一個物件，一個檔案一項"]
    extra = set(d) - {"title", "stations", "before", "after", "gates", "gates_changed", "issues"}
    if extra:
        bad.append(f"{rel}：多了 {'、'.join(sorted(extra))}")
    for k in ("title", "before", "after"):
        if not isinstance(d.get(k), str) or not d[k].strip():
            bad.append(f"{rel}：{k} 是空的")
    st = d.get("stations")
    if not isinstance(st, list) or not st or not all(isinstance(x, str) and x.strip() for x in st):
        bad.append(f"{rel}：stations 要是站名的清單，至少一個")
    if d.get("gates") not in GATES:
        bad.append(f"{rel}：gates 要是 {'、'.join(GATES)} 之一")
    gc = d.get("gates_changed")
    if gc is not None and (not isinstance(gc, list) or not all(x in GATE_IDS for x in gc)):
        bad.append(f"{rel}：gates_changed 要是 {'、'.join(GATE_IDS)} 的清單")
    if d.get("gates") == "looser" and not gc:
        bad.append(f"{rel}：會讓關卡變鬆的，gates_changed 要寫放掉哪幾格")
    iss = d.get("issues")
    if not isinstance(iss, list) or not all(isinstance(x, int) and not isinstance(x, bool) for x in iss):
        bad.append(f"{rel}：issues 要是編號的清單，可以是空的")
    return bad


def git(*args) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True, capture_output=True, text=True).stdout


def main(argv) -> int:
    base = argv[argv.index("--base") + 1] if "--base" in argv and argv.index("--base") + 1 < len(argv) else None
    if "--base" in argv and not base:
        raise SystemExit(__doc__)
    bad = []
    for path in sorted((ROOT / DIR).glob("*")):
        if path.name == ".gitkeep":
            continue
        bad += shape(f"{DIR}/{path.name}", path.read_text(encoding="utf-8"))
    if base:
        lines = git("diff", "--name-status", f"{base}...HEAD").splitlines()
        touched = [l.split("\t")[-1] for l in lines if l.split("\t")[-1].startswith(AFFECTS)]
        added = [l.split("\t")[-1] for l in lines if l.startswith("A") and l.split("\t")[-1].startswith(DIR + "/")]
        if touched and not added:
            bad.append(f"改了範本（{'、'.join(touched[:3])}{'……' if len(touched) > 3 else ''}），"
                       f"沒有新增 {DIR}/ 的說明。照 scripts/check-changes.py 開頭的格式寫一份")
        for rel in added:
            if rel.endswith(".json") and (ROOT / rel).is_file():
                bad += categories(rel, (ROOT / rel).read_text(encoding="utf-8"))
    for b in bad:
        print(f"check-changes：{b}")
    print("check-changes：" + ("紅" if bad else "ok"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
