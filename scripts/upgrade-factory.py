#!/usr/bin/env python3
"""把一座工廠的共用層升級到這個腳手架現在的 commit。

它是 docs/skills-layering.md 6.1「工廠升級」那一站的機械部分。
升級是外迴圈：廠主在對話裡要求，在對話裡跑這支，不開任務（腳手架 #143）。
工人碰不到腳手架，派給工人一定卡住。

用法：
    upgrade-factory.py <工廠目錄> [--check] [--offline]
    upgrade-factory.py <工廠目錄> --diff [--to <ref>]

--diff 只讀不寫，印一份 JSON：工廠跟腳手架最新版差什麼、能不能直接升級（腳手架 #351）。見 diff() 的說明。

工廠目錄給一個 git worktree，不要給廠主正在用的那一份 checkout。
--check 只印會改什麼，不寫檔。
--offline 連不上遠端時才用：明說不查腳手架是不是最新的。

它做的事，照順序：

1. 腳手架的 template/ 與 scripts/ 有未 commit 的改動就停。版本要對得到一個 commit。
1.1 先 `git fetch`。腳手架本機落後遠端的預設分支就停，印要跑的指令。連不上就停，
   說沒查到，不當成最新（腳手架 #348）。
1.2 工廠記的 commit 在腳手架裡找不到、或比這一份新（倒退）、或兩邊分岔，都停。
   只比「一不一樣」的話，落後的 checkout 會把工廠換回舊版，而且印得像升級。
2. `shared-hashes.py verify` 那座工廠。不符就停：那份檔案被本地改過，要廠主決定。
3. 工廠有、範本沒有的共用檔案就停：腳手架拿掉了它，刪不刪要人決定。
4. 整檔共用的換成範本的；混合檔案（CLAUDE.md、CONTEXT.md）只換標記之間那一段。
5. manifest 的 scaffold 版本換成這個 commit，重寫雜湊，再 verify 一次。
6. 整檔共用的檔案，執行權限照腳手架 git 裡記的那一個，用 `git add --chmod` 寫進
   工廠的 index。WSL 上 core.fileMode=false，磁碟上 chmod 了 git 也不記，
   權限要直接寫進 index 才帶得過去（腳手架 #179）。
7. 印出腳手架從上一版到這一版改了哪些**非共用**的範本檔案。它們不會自動換，
   因為那座工廠可能已經填過或改過，要人看。
8. 印出工廠的宣告裡跟範本不一樣的說明文字（note、*_note、why）。宣告不是共用檔案，升級不換它，
   說明文字就會一直停在建廠那天，讀到的人照著舊的做（腳手架 #206）。

9. 在工廠帳本「帳」那一節一項加一列：哪一天、從哪一版到哪一版、改了哪一站的哪一個分類
   （腳手架 #350 第 14 條、#418）。

除了第 6 步的 `git add --chmod`，它不做 git 的事：不 commit、不推、不開 PR。那些在對話裡做，見範本 CLAUDE.md
「廠主要升級腳手架」那一節。
"""

import importlib.util
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCAFFOLD = HERE.parent
TEMPLATE = SCAFFOLD / "template"

_spec = importlib.util.spec_from_file_location("shared_hashes", HERE / "shared-hashes.py")
sh = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sh)

# 建廠時 new-factory.sh 只替換這三個。升級照樣替換，其餘佔位符不碰。
# --diff 由派工定時叫。連不上的時候不能一直卡著。
FETCH_SECONDS = 60
PLACEHOLDERS = ("{{SCAFFOLD_VERSION}}", "{{SCAFFOLD_COMMIT}}", "{{TIMESTAMP}}")


def git(*args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(SCAFFOLD), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def git_ok(*args: str) -> bool:
    return subprocess.run(["git", "-C", str(SCAFFOLD), *args], capture_output=True).returncode == 0


def remote_gap():
    """本機跟遠端預設分支比。回 None 表示跟上了；否則回一段要印的話。"""
    if not git_ok("fetch", "--quiet", "origin"):
        return ("連不上腳手架的遠端，沒查到本機是不是最新的。\n"
                "網路好了再跑；確定要用本機這一份，加 --offline。")
    ref = subprocess.run(
        ["git", "-C", str(SCAFFOLD), "symbolic-ref", "--short", "refs/remotes/origin/HEAD"],
        capture_output=True, text=True,
    ).stdout.strip()
    if not ref:
        git_ok("remote", "set-head", "origin", "--auto")
        ref = subprocess.run(
            ["git", "-C", str(SCAFFOLD), "symbolic-ref", "--short", "refs/remotes/origin/HEAD"],
            capture_output=True, text=True,
        ).stdout.strip()
    if not ref:
        return "讀不到腳手架遠端的預設分支，沒查到本機是不是最新的。加 --offline 才照本機跑。"
    if git_ok("merge-base", "--is-ancestor", ref, "HEAD"):
        return None
    behind = git("rev-list", "--count", f"HEAD..{ref}")
    branch = ref.split("/", 1)[1]
    return (f"腳手架本機落後 {ref} {behind} 個 commit。用舊的升級會把工廠換回舊版。\n"
            f"先跑：git -C {SCAFFOLD} checkout {branch} && git -C {SCAFFOLD} pull --ff-only")


def index_mode(repo: Path, rel: str):
    """git index 裡記的權限，"100755" 或 "100644"。沒進 index 就是 None。"""
    out = subprocess.run(
        ["git", "-C", str(repo), "ls-files", "-s", "--", rel],
        check=True, capture_output=True, text=True,
    ).stdout.split()
    return out[0] if out else None


def fill(text: str, version: str, commit: str, stamp: str) -> str:
    for old, value in zip(PLACEHOLDERS, (version, commit, stamp)):
        text = text.replace(old, value)
    return text


def replace_region(factory_text: str, template_text: str, rel: str) -> str:
    sh.region(factory_text, rel)  # 標記不是剛好一對就停
    sh.region(template_text, rel)
    head, rest = factory_text.split(sh.START, 1)
    _, tail = rest.split(sh.END, 1)
    body = template_text.split(sh.START, 1)[1].split(sh.END, 1)[0]
    return head + sh.START + body + sh.END + tail


def stale_notes(tmpl, fact, path=""):
    """範本有、工廠的不一樣或沒有的說明文字。只走物件，不走清單：清單是工廠自己填的。"""
    out = []
    for k, v in tmpl.items():
        here = f"{path}.{k}" if path else k
        mine = fact.get(k) if isinstance(fact, dict) else None
        if isinstance(v, dict):
            # 工廠沒有這一整段，前面列的「非共用的範本檔案」已經說了，不再逐條印。
            if isinstance(mine, dict):
                out += stale_notes(v, mine, here)
        elif isinstance(v, str) and (k in ("note", "why") or k.endswith("_note")) and mine != v:
            out.append(here)
    return out


def note_gaps(factory: Path, wanted):
    """每一份宣告跟範本不一樣的說明文字。讀不懂的檔案跳過：宣告壞了由派工與 CI 叫。"""
    out = []
    for src in sorted((TEMPLATE / ".factory").glob("*.json")):
        rel = src.relative_to(TEMPLATE).as_posix()
        if rel in wanted or src.name == "manifest.json" or not (factory / rel).is_file():
            continue
        try:
            got = stale_notes(json.loads(sh._read(src)), json.loads(sh._read(factory / rel)))
        except ValueError:
            continue
        out += [f"{rel} 的 {k}" for k in got]
    return out


def origin_url() -> str:
    """腳手架自己的 origin。寫進工廠的 manifest，派工照它找腳手架（腳手架 #351）。"""
    done = subprocess.run(["git", "-C", str(SCAFFOLD), "remote", "get-url", "origin"], capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else ""


def default_ref():
    for _ in range(2):
        ref = subprocess.run(["git", "-C", str(SCAFFOLD), "symbolic-ref", "--short", "refs/remotes/origin/HEAD"],
                             capture_output=True, text=True).stdout.strip()
        if ref:
            return ref
        git_ok("remote", "set-head", "origin", "--auto")
    return ""


def show_json(commit: str, rel: str):
    try:
        return json.loads(git("show", f"{commit}:{rel}"))
    except (subprocess.CalledProcessError, ValueError):
        return None


def subject(c: str) -> str:
    """commit 的標題。GitHub 的合併 commit 標題是「Merge pull request …」，PR 的標題在內文第一行。"""
    title = git("show", "-s", "--format=%s", c)
    if title.startswith("Merge pull request"):
        body = [l.strip() for l in git("show", "-s", "--format=%b", c).splitlines() if l.strip()]
        if body:
            return body[0]
    return title


def change_items(old: str, new: str) -> list:
    """old 到 new 之間會影響工廠的改動，一項一筆。

    沿第一個 parent 走：每一個合併（或直接的 commit）跟它的第一個 parent 比。新增的 changes/*.json 一份一項。
    改了 template/ 卻沒有說明的，用 commit 標題當一項，noted 是 false、gates 是 null：分不出會不會讓關卡變鬆。
    只改腳手架自己的東西（不碰 template/）的不列。"""
    out = []
    for c in git("rev-list", "--first-parent", "--reverse", f"{old}..{new}").split():
        date = git("show", "-s", "--format=%cI", c)
        parent = f"{c}^1"
        names = git("diff", "--name-status", "--no-renames", parent, c).splitlines() if git_ok("rev-parse", "-q", "--verify", parent) else []
        paths = [(l.split("\t")[0], l.split("\t")[-1]) for l in names if "\t" in l]
        notes = [p for st, p in paths if st == "A" and p.startswith("changes/") and p.endswith(".json")]
        for rel in notes:
            d = show_json(c, rel) or {}
            out.append({"commit": c, "date": date, "noted": True, "title": d.get("title") or rel,
                        "stations": d.get("stations") or [], "before": d.get("before"), "after": d.get("after"),
                        "gates": d.get("gates"), "gates_changed": d.get("gates_changed") or [],
                        "issues": d.get("issues") or []})
        if not notes and any(p.startswith("template/") for _, p in paths):
            out.append({"commit": c, "date": date, "noted": False, "title": subject(c),
                        "stations": [], "before": None, "after": None, "gates": None, "gates_changed": [],
                        "issues": []})
    return out


def shared_at(commit: str, rel: str) -> bool:
    """那一版的範本裡，這一份算不算共用。規則跟 shared-hashes.py 一樣。"""
    if rel in sh.WHOLE_FILE or sh._is_shared_skill(rel):
        return True
    if Path(rel).suffix not in {".md", ".json", ".sh", ".py"}:
        return False
    try:
        return sh.START in git("show", f"{commit}:template/{rel}")
    except subprocess.CalledProcessError:
        return False


def diff(factory: Path, to: str) -> dict:
    """工廠跟腳手架差什麼。只讀，不寫檔。控制台「與腳手架差異」那一頁讀它（腳手架 #351）。

    {
      "checked_at", "reachable": bool, "error": str | null,     # 連不上或對不起來寫在 error，不說成最新
      "current": {"commit", "date"}, "latest": {"commit", "date"},
      "up_to_date": bool,
      "changes": [{"commit", "date", "noted", "title", "stations", "before", "after", "gates", "gates_changed", "issues"}],
      "checks": {
        "untouched": {"ok", "files"},   # 這座工廠沒有改過腳手架的檔案。改過的升級會停
        "gates":     {"ok", "looser", "unknown"},   # 關卡不會變鬆。looser 是 [{"title", "gates": [放掉的格]}]，
                                                    # unknown 是沒寫說明、分不出來的標題，也算沒過
        "manual":    {"ok", "files"}},  # 沒有要另外手動處理的：腳手架拿掉了、工廠還有的共用檔案
      "review": [...],                  # 改了哪些非共用的範本檔案。升級不換它們，給人看，不擋
      "direct": bool                    # 三項都過、對得起來，可以直接升級
    }"""
    at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = {"checked_at": at, "reachable": True, "error": None, "current": None, "latest": None,
           "up_to_date": False, "changes": [], "checks": None, "review": [], "direct": False}
    try:
        fetched = subprocess.run(["git", "-C", str(SCAFFOLD), "fetch", "--quiet", "origin"], capture_output=True,
                                 timeout=FETCH_SECONDS, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}).returncode == 0
    except subprocess.TimeoutExpired:
        fetched = False
    if not fetched:
        out.update(reachable=False, error="連不上腳手架的遠端，查不到最新版")
        return out
    ref = to or default_ref()
    if not ref or not git_ok("rev-parse", "-q", "--verify", f"{ref}^{{commit}}"):
        out["error"] = f"讀不到腳手架的 {ref or '預設分支'}"
        return out
    new = git("rev-parse", f"{ref}^{{commit}}")
    out["latest"] = {"commit": new, "date": git("show", "-s", "--format=%cI", new)}
    manifest = json.loads(sh._manifest(factory).read_text(encoding="utf-8"))
    old = (manifest.get("scaffold") or {}).get("commit", "")
    if not old or not git_ok("cat-file", "-e", f"{old}^{{commit}}"):
        out["error"] = f"工廠記的腳手架 commit {old[:7] or '（沒有）'} 在腳手架裡找不到"
        return out
    out["current"] = {"commit": old, "date": git("show", "-s", "--format=%cI", old)}
    if old == new:
        out["up_to_date"] = True
    elif git_ok("merge-base", "--is-ancestor", new, old):
        out["error"] = f"工廠裝的 {old[:7]} 比腳手架的 {new[:7]} 新"
        return out
    elif not git_ok("merge-base", "--is-ancestor", old, new):
        out["error"] = f"工廠裝的 {old[:7]} 跟腳手架的 {new[:7]} 分岔"
        return out
    items = change_items(old, new) if old != new else []
    out["changes"] = items

    recorded = manifest.get("shared") or {}
    now = sh.compute(factory) if recorded else {}
    touched = sorted(rel for rel, rec in recorded.items()
                     if (now.get(rel) or {}).get("sha256") != rec.get("sha256"))
    gone = sorted(rel for rel in recorded if not git_ok("cat-file", "-e", f"{new}:template/{rel}"))
    # 放掉的是哪幾格，控制台照它列（腳手架 #380）。
    looser = [{"title": i["title"], "gates": i["gates_changed"]} for i in items if i["gates"] == "looser"]
    unknown = [i["title"] for i in items if not i["noted"]]
    names = git("diff", "--name-only", f"{old}..{new}", "--", "template").splitlines() if old != new else []
    out["review"] = [n.removeprefix("template/") for n in names
                     if git_ok("cat-file", "-e", f"{new}:{n}") and not shared_at(new, n.removeprefix("template/"))]
    out["checks"] = {
        "untouched": {"ok": not touched and bool(recorded), "files": touched if recorded else ["manifest 沒有記雜湊"]},
        "gates": {"ok": not looser and not unknown, "looser": looser, "unknown": unknown},
        "manual": {"ok": not gone, "files": gone},
    }
    out["direct"] = not out["up_to_date"] and all(c["ok"] for c in out["checks"].values())
    return out


GATES_WORDS = {"stricter": "變嚴", "looser": "變鬆", "same": "不變"}
LEDGER_HEAD = ["日期", "層", "訊號", "改了什麼", "標題", "影響哪一站", "你怎麼說", "改哪個檔案", "來源", "升級"]


def ledger_row(factory: Path, old: str, new: str, version: str):
    """帳本「帳」那一節，一項一列（腳手架 #418）。找不到那一節就印出來，不擋升級。

    同一次升級的列「升級」欄填同一版，控制台照它併成一次。欄位照那座工廠的表頭（腳手架 #380）：
    認得的照名字填，其他的留空。只有前四欄的舊表頭換成十欄，不然分類沒有地方寫；舊的列不動。"""
    path = factory / "docs" / "factory-log.md"
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        print(f"\n找不到 {path.relative_to(factory)}，沒有記帳。要人補一列。")
        return
    try:
        items = change_items(old, git("rev-parse", "HEAD")) if old else []
    except subprocess.CalledProcessError:
        items = []
    head = "\n## 帳\n"
    if head not in text:
        print("\n帳本沒有「帳」那一節，沒有記帳。要人補一列。")
        return
    i = text.index(head) + len(head)
    rest = text[i:]
    nxt = rest.find("\n## ")
    lines = (rest if nxt < 0 else rest[:nxt + 1]).rstrip("\n").split("\n")
    table = lambda names: "| " + " | ".join(names) + " |"
    at = next((k for k, l in enumerate(lines) if l.startswith("| 日期")), None)
    cols = [c.strip() for c in lines[at].strip().strip("|").split("|")] if at is not None else LEDGER_HEAD
    if at is None:
        lines += ["", table(LEDGER_HEAD), "|---" * len(LEDGER_HEAD) + "|"]
    elif cols == LEDGER_HEAD[:4]:
        cols = LEDGER_HEAD
        lines[at:at + 2] = [table(cols), "|---" * len(cols) + "|"]
    clean = lambda t: str(t or "").replace("|", "／").replace("\n", " ")
    base = {"日期": datetime.now(timezone.utc).strftime("%Y-%m-%d"), "層": "升級",
            "訊號": f"腳手架 {old[:7] or '?'} → {version}", "改哪個檔案": "共用檔案", "升級": version}
    rows = []
    for x in items:
        what = (f"改前：{str(x['before']).rstrip('。')}。改後：{str(x['after']).rstrip('。')}。"
                f"關卡：{GATES_WORDS.get(x.get('gates'), '沒有寫')}") if x.get("noted") else x["title"]
        rows.append({**base, "改了什麼": clean(what), "標題": clean(x["title"]),
                     "影響哪一站": clean("、".join(x.get("stations") or [])),
                     "來源": "、".join(f"腳手架 #{n}" for n in x.get("issues") or [])})
    if not rows:
        rows = [{**base, "改了什麼": "沒有影響工廠的改動", "標題": f"升級腳手架到 {version}"}]
    made = [table([r.get(c, "") for c in cols]) for r in rows]
    path.write_text(text[:i] + "\n".join(lines + made) + "\n" + ("" if nxt < 0 else rest[nxt:]), encoding="utf-8")
    print(f"\n帳本記了 {len(made)} 列，第一列：{made[0][:300]}")


def main(argv) -> int:
    if "--diff" in argv[1:]:
        rest = [a for a in argv[1:] if a != "--diff"]
        to = ""
        if "--to" in rest:
            i = rest.index("--to")
            if i + 1 >= len(rest):
                raise SystemExit(__doc__)
            to = rest[i + 1]
            del rest[i:i + 2]
        if len(rest) != 1:
            raise SystemExit(__doc__)
        print(json.dumps(diff(Path(rest[0]).resolve(), to), ensure_ascii=False, indent=1))
        return 0
    args = [a for a in argv[1:] if a not in ("--check", "--offline")]
    check = "--check" in argv[1:]
    offline = "--offline" in argv[1:]
    if len(args) != 1:
        raise SystemExit(__doc__)
    factory = Path(args[0]).resolve()
    manifest_path = sh._manifest(factory)

    if git("status", "--porcelain", "--", "template", "scripts"):
        raise SystemExit("腳手架的 template/ 或 scripts/ 有未 commit 的改動。先 commit，版本才對得到。")
    commit = git("rev-parse", "HEAD")
    version = git("describe", "--tags", "--always")

    # 第 1.1 步：本機的腳手架要是遠端最新的那一份。
    if offline:
        print("--offline：沒有查腳手架本機是不是最新的。")
    else:
        gap = remote_gap()
        if gap:
            print(gap)
            print("\n停下來。沒有寫檔。")
            return 1

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    old = (manifest.get("scaffold") or {}).get("commit", "")

    # 第 1.2 步：只准往前。
    if old and old != commit:
        why = None
        if not git_ok("cat-file", "-e", f"{old}^{{commit}}"):
            why = f"工廠記的腳手架 commit {old[:7]} 在這一份腳手架裡找不到。可能是別的分支或別的 clone 升級的。"
        elif git_ok("merge-base", "--is-ancestor", commit, old):
            why = f"這是倒退：工廠裝的 {old[:7]} 比這一份腳手架 {commit[:7]} 新。照跑會把共用零件換回舊的。"
        elif not git_ok("merge-base", "--is-ancestor", old, commit):
            why = f"工廠裝的 {old[:7]} 跟這一份腳手架 {commit[:7]} 分岔，不是往前升級。"
        if why:
            print(why)
            print("\n停下來。沒有寫檔。")
            return 1

    if old == commit:
        print(f"已經是腳手架 {version}。沒有要換的。")
        return 0

    # 第 2 步：本地改過的共用檔案，升級要停。
    if sh.main(["", "verify", str(factory)]) != 0:
        return 1

    recorded = manifest.get("shared") or {}
    wanted = dict(sh.shared_paths(TEMPLATE))

    # 第 3 步：腳手架拿掉的共用檔案，不自動刪。
    gone = sorted(set(recorded) - set(wanted))
    if gone:
        print("腳手架已經沒有這些共用檔案，工廠還有：", *gone, sep="\n  ")
        print("\n刪不刪要廠主決定。停下來。")
        return 1

    stamp = subprocess.run(
        ["date", "-u", "+%Y-%m-%dT%H:%M:%SZ"], check=True, capture_output=True, text=True
    ).stdout.strip()

    # 第 4 步：算出新內容，有變的才寫。
    changes = []
    for rel, mode in sorted(wanted.items()):
        src = TEMPLATE / rel
        dst = factory / rel
        new_text = fill(sh._read(src), version, commit, stamp)
        if mode == "region":
            if not dst.is_file():
                raise SystemExit(f"{rel}：工廠沒有這份混合檔案。停下來，不要猜。")
            cur = sh._read(dst)
            new_text = replace_region(cur, new_text, rel)
            if new_text != cur:
                changes.append((rel, "換共用區", dst, new_text, None))
        else:
            cur = sh._read(dst) if dst.is_file() else None
            if cur != new_text:
                changes.append((rel, "新增" if cur is None else "換整檔", dst, new_text, src))

    # 第 6 步：權限。內容一樣、只差執行權限的也要換，不然升級永遠帶不過去。
    modes = []
    for rel, mode in sorted(wanted.items()):
        if mode == "region":
            continue
        want = index_mode(SCAFFOLD, f"template/{rel}")
        have = index_mode(factory, rel)
        if want and want != have:
            modes.append((rel, want))

    # 第 7 步要印的：上一版到這一版改了哪些非共用的範本檔案。
    others = []
    try:
        names = git("diff", "--name-only", f"{old}..{commit}", "--", "template")
        for name in names.splitlines():
            rel = name.removeprefix("template/")
            if rel not in wanted:
                others.append(rel)
    except subprocess.CalledProcessError:
        others = None

    print(f"腳手架 {(manifest.get('scaffold') or {}).get('version', old[:7])} → {version}")
    for rel, what, *_ in changes:
        print(f"  {what:6} {rel}")
    for rel, want in modes:
        print(f"  {'換權限':6} {rel} → {want}")
    if not changes:
        print("  共用檔案沒有內容上的變化")

    if check:
        print("\n--check：沒有寫檔。")
    else:
        for _, _, dst, text, src in changes:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(text, encoding="utf-8")
            if src is not None:
                dst.chmod(src.stat().st_mode & 0o777)
        for rel, want in modes:
            flag = "+x" if want == "100755" else "-x"
            subprocess.run(["git", "-C", str(factory), "add", f"--chmod={flag}", "--", rel], check=True)
        manifest["scaffold"] = {"version": version, "commit": commit, "repo": origin_url()}
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        sh.main(["", "write", str(factory)])
        if sh.main(["", "verify", str(factory)]) != 0:
            return 1
        ledger_row(factory, old, commit, version)

    if others is None:
        print(f"\n找不到上一版 {old[:7]}，列不出非共用的範本改動。要人對照。")
    elif others:
        print("\n腳手架也改了這些非共用的範本檔案。它們沒有換，要人看要不要照著改：")
        for rel in others:
            print(f"  {rel}")
    notes = note_gaps(factory, wanted)
    if notes:
        print("\n這幾段說明文字跟範本不一樣。它們沒有換：工廠自己改過的就留著，只是舊了就照範本換：")
        for n in notes:
            print(f"  {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
