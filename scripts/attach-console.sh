#!/usr/bin/env bash
#
# 給一座工廠附加控制台。建廠產線第 6 站那一格的機械部分（腳手架 #265）。
#
# 控制台是一個 release，不是這座工廠的原始碼。這支只做三件事：
# 從 GitHub Releases 下載指定的版本、核對雜湊、交給 release 裡的 cli.mjs install。
# 設定檔、systemd 服務檔、埠、manifest 的 console.version 都是 cli.mjs 寫的。
#
# 版本由廠主給，不挑最新。固定版本，廠主下指令才升。
# 它不啟用服務、不 commit。兩件都印出來，由廠主做。
#
# 用法：scripts/attach-console.sh <工廠目錄> <版本> <控制台的 repo> [--port N] [--annotate-port N]
#   <版本>        例如 1.2.0，不帶 v
#   <控制台的 repo>  發 release 的那個 repo，<owner>/<name>
# 要先 gh repo create：cli.mjs 從工廠的 origin 推它要看的 repo。

set -euo pipefail

die() { printf '%s\n' "$*" >&2; exit 1; }

[[ $# -ge 3 ]] || die "用法：scripts/attach-console.sh <工廠目錄> <版本> <控制台的 repo> [--port N] [--annotate-port N]"
factory=$1 version=$2 from=$3
shift 3

[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || die "版本要寫成 <數字>.<數字>.<數字>，不帶 v：$version"
[[ $from =~ ^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$ ]] || die "控制台的 repo 要寫成 <owner>/<name>：$from"
[[ -d $factory ]] || die "找不到工廠目錄：$factory"
factory=$(cd -- "$factory" && pwd)
[[ -f $factory/.factory/manifest.json ]] || die "$factory 底下沒有 .factory/manifest.json。這不是一座工廠。"
git -C "$factory" remote get-url origin >/dev/null 2>&1 \
    || die "$factory 還沒有 origin。先 gh repo create，控制台要從 origin 知道它看哪一個 repo。"

for cmd in gh node tar sha256sum python3; do
    command -v "$cmd" >/dev/null || die "需要 $cmd"
done

work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
archive="factory-console-$version.tgz"

printf '下載 %s 的 v%s\n' "$from" "$version"
gh release download "v$version" --repo "$from" --dir "$work" \
    --pattern "$archive" --pattern "$archive.sha256" \
    || die "下載失敗。版本在不在：gh release list --repo $from"

# 雜湊對不上就停，不解開。
(cd -- "$work" && sha256sum -c --quiet -- "$archive.sha256") || die "雜湊對不上，沒有解開，也沒有寫任何東西。"

mkdir "$work/pkg"
tar -xzf "$work/$archive" -C "$work/pkg"
cli="$work/pkg/scripts/console-release/cli.mjs"
[[ -f $cli ]] || die "release 裡沒有 scripts/console-release/cli.mjs。這一版不能用這支附加。"

# --from 是發 release 的 repo。工廠的 repo 由 cli.mjs 從 origin 推，兩個不是同一個。
node "$cli" install --factory "$factory" --version "$version" --from "$from" "$@"

got=$(python3 -c 'import json,sys; print((json.load(open(sys.argv[1])).get("console") or {}).get("version"))' \
    "$factory/.factory/manifest.json")
[[ $got == "$version" ]] || die "cli.mjs 說裝好了，但 manifest 的 console.version 是 $got，不是 $version。"

printf '\n還有兩件，由你做：\n\n'
printf '1. 啟用服務。照上面 cli.mjs 印的那一行 systemctl --user enable --now ...\n'
printf '2. .factory/manifest.json 改了。開 PR 合併它。\n'
printf '   沒合併之前工作目錄有改動，派工不 pull。\n\n'
printf '升級與退回用裝好的那一份 cli.mjs，不用這支。見腳手架 docs/factory.md 2.1 的「控制台」。\n'
