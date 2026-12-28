#!/usr/bin/env python3
"""把一座工廠的共用層升級到這個腳手架現在的 commit。

它是 docs/skills-layering.md 6.1「工廠升級」那一站的機械部分。
升級是外迴圈：廠主在對話裡要求，在對話裡跑這支，不開任務（腳手架 #143）。
工人碰不到腳手架，派給工人一定卡住。

用法：
    upgrade-factory.py <工廠目錄> [--check] [--offline]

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

除了第 6 步的 `git add --chmod`，它不做 git 的事：不 commit、不推、不開 PR。那些在對話裡做，見範本 CLAUDE.md
「廠主要升級腳手架」那一節。
"""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCAFFOLD = HERE.parent
TEMPLATE = SCAFFOLD / "template"

_spec = importlib.util.spec_from_file_location("shared_hashes", HERE / "shared-hashes.py")
sh = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sh)

# 建廠時 new-factory.sh 只替換這三個。升級照樣替換，其餘佔位符不碰。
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


def main(argv) -> int:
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
        manifest["scaffold"] = {"version": version, "commit": commit}
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        sh.main(["", "write", str(factory)])
        if sh.main(["", "verify", str(factory)]) != 0:
            return 1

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
