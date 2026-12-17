#!/usr/bin/env python3
"""把廠主設定檔匯入一座工廠。在對話裡跑，不開任務。

廠主設定檔是廠主自己的一個 repo，跟著人走，不跟著工廠走。腳手架只定格式，不放內容（腳手架 #284）。
內容會複製進工廠：工人在 container 裡只看得到工廠目錄，連結過去會讀不到。
工廠的 repo 公開的話，匯入的內容也跟著公開。

    habits.md       廠主與 Claude 怎麼配合。標題從 ### 開始
    leanings.md     換一個產品也成立的傾向。表格跟 docs/owner-leanings.md 同一種
    defaults.json   gates_mode、dispatch、container。只拿來比，不寫進工廠

用法：
    import-profile.py <設定檔目錄> <工廠目錄> [--check]

工廠目錄給一個 git worktree，不要給廠主正在用的那一份 checkout。--check 只印會改什麼，不寫檔。

它做的事：

1. 設定檔有未 commit 的改動就停。匯入的版本要對得到一個 commit。
2. 習慣寫進 CLAUDE.md 的 fac:profile 專區，其他地方一行都不動。第一次放在共用區後面。
3. 專區跟上次匯入的不一樣就停：在工廠裡直接改過，要先決定收回設定檔還是丟掉。
4. 傾向補進 docs/owner-leanings.md 最後，條號接著編。同一條已經有的不重複。
5. 記進 manifest.json 的 profile：哪一個 commit、專區的雜湊。
6. 印出 defaults.json 跟工廠不一樣的。**一格都不寫**：關卡放鬆要廠主看過嚴重性才算數，
   其他幾格要先建好映像、裝好 cron，寫了而沒做，工廠只會停在那裡。

它不做 git 的事。commit、開 PR 在對話裡做。
"""

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

START = "<!-- fac:profile:start -->"
END = "<!-- fac:profile:end -->"
SHARED_END = "<!-- fac:shared:end -->"
LEANINGS = "docs/owner-leanings.md"
HEAD = """
<!-- 從廠主設定檔匯入的。不要在這裡改，改了下次匯入會停下來。 -->
<!-- 要改就改設定檔，再跑一次腳手架的 scripts/import-profile.py。 -->

## 廠主的習慣

"""
# 跟範本 CLAUDE.md「廠主要改停在哪幾關」那張表同一組話。
RISK = {
    "requirements": "需求沒有人看過就往下做。做錯方向要到證據才看得到",
    "design": "技術設計沒有人看過就開始實作",
    "tasks": "拆任務沒有人看過就開始實作",
    "review": "審查標出的風險不會有人先看",
    "verify": "證據的缺口會直接合併並上線。上線站不回滾，壞了要你自己回滾",
}
UI_RISK = "沒有畫面方案的需求不會有人先看。有方案的照樣停"
LOOSE = {"stop": 0, "stop-if-ui": 1, "auto": 2}


def read(path: Path) -> str:
    if not path.is_file():
        raise SystemExit(f"找不到 {path}。停下來。")
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def git(repo: Path, *args) -> str:
    done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if done.returncode != 0:
        raise SystemExit(f"{repo} 的 git {args[0]} 失敗：{done.stderr.strip()}")
    return done.stdout.strip()


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def put_habits(text: str, body: str, recorded):
    """回新的 CLAUDE.md。專區被改過、或標記不是剛好一對就停。"""
    if (text.count(START), text.count(END)) == (0, 0):
        if recorded:
            raise SystemExit("CLAUDE.md 的廠主習慣專區不見了，但 manifest 記著匯入過。停下來，不要猜。")
        if text.count(SHARED_END) != 1:
            raise SystemExit("CLAUDE.md 找不到共用區的結尾，不知道要放哪。停下來。")
        head, tail = text.split(SHARED_END)
        return f"{head}{SHARED_END}\n\n{START}{body}{END}{tail}"
    if (text.count(START), text.count(END)) != (1, 1) or text.index(START) > text.index(END):
        raise SystemExit("CLAUDE.md 的 fac:profile 標記不是剛好一對。停下來，不要猜。")
    head, rest = text.split(START)
    old, tail = rest.split(END)
    if sha(old) != recorded:
        raise SystemExit("CLAUDE.md 的廠主習慣專區在這座工廠被直接改過。停下來。\n"
                         "先問廠主：改的那些收回設定檔，還是丟掉。收回就改設定檔，再把專區還原成上次匯入的樣子。")
    return f"{head}{START}{body}{END}{tail}"


def rows(text: str):
    """傾向表的每一列，條號那一格拿掉。"""
    return [[c.strip() for c in line.strip().strip("|").split("|")][1:]
            for line in text.splitlines() if re.match(r"^\|\s*\d+\s*\|", line)]


def put_leanings(text: str, wanted):
    have = {r[0] for r in rows(text)}
    new = [r for r in wanted if r[0] not in have]
    nums = [int(n) for n in re.findall(r"^\|\s*(\d+)\s*\|", text, re.M)]
    start = max(nums, default=0) + 1
    lines = "".join(f"| {i} | {' | '.join(r)} |\n" for i, r in enumerate(new, start))
    return (text.rstrip("\n") + "\n" + lines if new else text), new


def gates_now(conf, names):
    d = conf.get("dispatch") or {}
    if d.get("gates") is not None:
        return {g: d["gates"].get(g, "stop") for g in names}
    if (d.get("autopilot") or {}).get("enabled"):
        return None
    return {g: "stop" for g in names}


def report(factory: Path, wanted):
    conf = json.loads(read(factory / ".factory/factory.json"))
    table = json.loads(read(factory / ".factory/gates.json"))
    names = {g["id"]: g["name"] for g in table["gates"]}
    out = []
    for part, mine in (("dispatch", conf.get("dispatch") or {}),
                       ("worker.container", (conf.get("worker") or {}).get("container") or {})):
        for k, v in (wanted.get(part.split(".")[-1]) or {}).items():
            if mine.get(k) != v:
                out.append(f"  {part}.{k}：現在 {json.dumps(mine.get(k), ensure_ascii=False)}，"
                           f"設定檔 {json.dumps(v, ensure_ascii=False)}")
    if out:
        print("\n預設值跟設定檔不一樣的（沒有改，要照設定檔就自己改 factory.json）：", *out, sep="\n")

    mode = wanted.get("gates_mode")
    if not mode:
        return
    preset = next((p for p in table["presets"] if p["id"] == mode), None)
    if preset is None:
        raise SystemExit(f"defaults.json 的 gates_mode 是 {mode}，gates.json 沒有這個模式。")
    now = gates_now(conf, names)
    if now is None:
        print(f"\n關卡：這座工廠用的是 dispatch.autopilot，照舊。設定檔的模式是「{preset['name']}」。")
        return
    if now == preset["gates"]:
        print(f"\n關卡：已經是「{preset['name']}」模式。")
        return
    print(f"\n關卡：設定檔要「{preset['name']}」模式，現在不一樣。**沒有改。**")
    looser = [g for g in names if LOOSE[preset["gates"][g]] > LOOSE.get(now[g], 0)]
    if looser:
        print("這幾格會變鬆，先跟廠主說，他確認了才改：")
        for g in looser:
            print(f"  {names[g]}：{UI_RISK if preset['gates'][g] == 'stop-if-ui' else RISK[g]}")
    print("改的時候 dispatch.gates 寫：\n  " + json.dumps(preset["gates"], ensure_ascii=False))


def main(argv) -> int:
    check = "--check" in argv[1:]
    args = [a for a in argv[1:] if a != "--check"]
    if len(args) != 2:
        raise SystemExit(__doc__)
    profile, factory = (Path(a).resolve() for a in args)
    if git(profile, "status", "--porcelain"):
        raise SystemExit("設定檔有未 commit 的改動。先 commit，版本才對得到。")
    commit = git(profile, "rev-parse", "HEAD")

    manifest_path = factory / ".factory/manifest.json"
    manifest = json.loads(read(manifest_path))
    recorded = manifest.get("profile") or {}

    habits = read(profile / "habits.md").strip()
    if "<!-- fac:" in habits:
        raise SystemExit("habits.md 裡有 fac: 標記，會弄壞 CLAUDE.md 的分界。停下來。")
    if re.search(r"^#{1,2} ", habits, re.M):
        raise SystemExit("habits.md 的標題要從 ### 開始，它會放在「## 廠主的習慣」底下。")
    defaults = json.loads(read(profile / "defaults.json"))
    body = f"{HEAD}{habits}\n\n"

    claude, lean = read(factory / "CLAUDE.md"), read(factory / LEANINGS)
    new_claude = put_habits(claude, body, recorded.get("habits_sha256"))
    new_lean, added = put_leanings(lean, rows(read(profile / "leanings.md")))

    print(f"廠主設定檔 {(recorded.get('commit') or '沒有匯入過')[:7]} → {commit[:7]}")
    print("  CLAUDE.md 的廠主習慣：" + ("更新" if new_claude != claude else "沒有變"))
    print(f"  {LEANINGS}：" + (f"加 {len(added)} 條" if added else "沒有要加的"))
    for r in added:
        print(f"    {r[0]}")
    report(factory, defaults)

    if check:
        print("\n--check：沒有寫檔。")
        return 0
    (factory / "CLAUDE.md").write_text(new_claude, encoding="utf-8")
    (factory / LEANINGS).write_text(new_lean, encoding="utf-8")
    manifest["profile"] = {"commit": commit, "habits_sha256": sha(body)}
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
