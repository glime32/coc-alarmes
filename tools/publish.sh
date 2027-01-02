#!/usr/bin/env bash
# On the Yoga: publish the GitHub release from the files built on the PC fixe.
#   tools/publish.sh        checks only, sends nothing
#   tools/publish.sh --yes  tags and uploads
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
v=$(sed -n 's/.*<release version="\([^"]*\)".*/\1/p' packaging/common/*.metainfo.xml | head -1)
repo=glime32/coc-alarmes

[ -z "$(git status --porcelain)" ] || { echo "uncommitted files"; exit 1; }
git fetch -q origin
[ "$(git rev-parse HEAD)" = "$(git rev-parse '@{u}')" ] || { echo "push the commits first"; exit 1; }
work=$(mktemp -d)
rsync -a --bwlimit=1m "pc-fixe:.cache/releases/coc-alarmes/$v/" "$work/"
(cd "$work" && sha256sum --quiet -c SHA256SUMS)
grep -q "$(sha256sum "$work/coc-alarmes-$v-src.tar.gz" | cut -d' ' -f1)" packaging/aur/PKGBUILD ||
    { echo "the recipes do not match the source archive"; exit 1; }
ls -l "$work"
[ "${1:-}" = --yes ] || { echo "dry run: nothing sent"; exit 0; }
gh release create "v$v" "$work"/coc-alarmes-"$v"-* "$work/SHA256SUMS" -R "$repo" --target "$(git rev-parse HEAD)" \
    --title "CoC Alarmes $v" --notes "Linux (AppImage) and Windows (zip), with adb and scrcpy included. The interface is in French.

The Windows build was tried under Wine, not on a real Windows PC. Unofficial fan tool, not affiliated with or endorsed by Supercell.

---

Linux (AppImage) et Windows (zip), adb et scrcpy compris. La version Windows a été essayée sous Wine, pas sur un vrai PC Windows. Outil de fan non officiel, ni affilié à Supercell ni approuvé par Supercell."
