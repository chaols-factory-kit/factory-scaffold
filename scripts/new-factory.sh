#!/usr/bin/env bash
#
# 從範本產生一座工廠。它只做建廠產線第 2 站的機械部分。
#
# 它填得出來的只有三個佔位符：腳手架版本、腳手架 commit、時間戳。
# 其餘佔位符留著，由第 1 到第 4 站問廠主。腳手架不替廠主猜答案。
#
# 用法：scripts/new-factory.sh <工廠名>
# 產生到 ../<工廠名>/，不在這個 repo 裡。

set -euo pipefail

die() { printf '%s\n' "$*" >&2; exit 1; }

[[ $# -eq 1 ]] || die "用法：scripts/new-factory.sh <工廠名>"
name=$1
[[ $name =~ ^[a-z0-9][a-z0-9-]*$ ]] || die "工廠名只能用小寫、數字與連字號：$name"

here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
template="$here/template"
target="$(dirname -- "$here")/$name"

[[ -d $template ]] || die "找不到範本：$template"
[[ -e $target ]] && die "$target 已經存在。這一步有副作用，所以它不覆蓋，直接停。"

command -v git >/dev/null || die "需要 git"
command -v python3 >/dev/null || die "需要 python3"

version=$(git -C "$here" describe --tags --always --dirty 2>/dev/null || echo unknown)
commit=$(git -C "$here" rev-parse HEAD 2>/dev/null || echo unknown)
stamp=$(date -u +%Y-%m-%dT%H:%M:%SZ)
[[ $version == *-dirty ]] && printf '提醒：腳手架有未 commit 的改動，版本記成 %s\n' "$version"

printf '產生 %s\n' "$target"
cp -R -- "$template" "$target"

# 只替換這三個。其餘佔位符是廠主要答的，留著。
python3 - "$target" "$version" "$commit" "$stamp" <<'PY'
import pathlib, sys
root, version, commit, stamp = pathlib.Path(sys.argv[1]), *sys.argv[2:]
subs = {
    "{{SCAFFOLD_VERSION}}": version,
    "{{SCAFFOLD_COMMIT}}": commit,
    "{{TIMESTAMP}}": stamp,
}
for path in root.rglob("*"):
    if not path.is_file() or path.suffix not in {".md", ".json"}:
        continue
    text = path.read_text(encoding="utf-8")
    new = text
    for old, value in subs.items():
        new = new.replace(old, value)
    if new != text:
        path.write_text(new, encoding="utf-8")
PY

# 腳手架在哪。派工照它查差異、升級（腳手架 #351）。是腳手架自己知道的事，不是要廠主答的。
python3 - "$target/.factory/manifest.json" "$(git -C "$here" remote get-url origin 2>/dev/null || true)" <<'PY'
import json, sys
path, repo = sys.argv[1:]
d = json.load(open(path, encoding="utf-8"))
d.setdefault("scaffold", {})["repo"] = repo
open(path, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False, indent=2) + "\n")
PY

python3 "$here/scripts/shared-hashes.py" write "$target"

git -C "$target" init -q
git -C "$target" add -A
git -C "$target" -c user.useConfigOnly=false commit -q -m "從腳手架 $version 建廠" || die "第一個 commit 失敗"

printf '\n工廠建好了，但它還不會動。剩下的事：\n\n'

printf '第 1 站 定產品型態。問廠主，然後填 SPEC.md\n'
printf '第 2 站 開 repo。這支腳本只做了本地的 git init。還缺：\n'
printf '        gh repo create、標籤、分支保護。CI 骨架已經在 .github/workflows/ 裡\n'
printf '        標籤清單見腳手架的 docs/factory.md 5.3。名稱定死，不要改\n'
printf '        分支保護設哪幾條見腳手架的 docs/factory-setup.md 4.1.4\n'
printf '第 3 站 接合約。預覽跑在 CI 的一次性容器裡，見 docs/factory.md 2.1\n'
printf '第 4 站 寫三份宣告。contract、checks、factory\n'
printf '        factory.json 有兩格可選：動作紀錄存哪（預設 repo 裡的檔案）、要不要開 skill 自動最佳化（預設不開）\n'
printf '第 5 站 驗收。逐格對那張清單，然後開一筆驗收任務讓派工跑完，見 docs/factory-setup.md 3.2\n\n'

printf '驗收清單。每一格都要有值，不然交付之後還要回頭補設定：\n\n'
printf '  [ ] checks.json  commands        測試與建置指令\n'
printf '  [ ] checks.json  ci              CI 四項的指令\n'
printf '  [ ] factory.json worker.command  起一個工人。整條線都靠它\n'
printf '  [ ] factory.json worker.container.base_image 工人映像的基底。沒填，CI 起不來\n'
printf '  [ ] factory.json isolation       實作站的 worktree 放哪\n'
printf '  [ ] factory.json browser         操作產品與錄影的工具\n'
printf '  [ ] factory.json monitor.sources 監控從哪讀資料\n'
printf '  [ ] factory.json dispatch        輪詢與門檻天數\n'
printf '  [ ] crontab                      跑 .factory/dispatch.py run 的那一行，裝好把 dispatch.poll 改成 cron\n'
printf '  [ ] contract.json                合約三項的實際形狀\n'
printf '  [ ] tech-spec.md 的「部署」      上線站怎麼觸發\n'
printf '  [ ] factory.json trace           動作紀錄存哪\n'
printf '  [ ] factory.json improve         要不要開 skill 自動最佳化\n\n'

printf '有廠主設定檔就匯入。習慣、傾向寫進工廠，預設值印出來給廠主決定：\n'
printf '        python3 scripts/import-profile.py <設定檔目錄> %s\n\n' "$target"

printf '第 6 站 交付。可選：附加廠主的控制台，要先 gh repo create：\n'
printf '        scripts/attach-console.sh %s <版本> <控制台的 repo>\n' "$target"
printf '        不附加也行。關卡照樣走 GitHub —— 標籤、PR review、合併\n\n'

printf '還沒填的佔位符：\n'
grep -rho '{{[A-Z0-9_]*}}' "$target" | sort | uniq -c | sort -rn | sed 's/^/  /'
