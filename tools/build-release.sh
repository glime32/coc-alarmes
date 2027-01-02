#!/bin/bash
# Source archive, AppImage and Windows zip into ~/.cache/releases/coc-alarmes/<version>.
#   tools/build-release.sh          everything
#   tools/build-release.sh src      source archive only (no download)
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
repo=$PWD
v=$(sed -n 's/.*<release version="\([^"]*\)".*/\1/p' packaging/common/*.metainfo.xml | head -1)
work=$HOME/.cache/releases/coc-alarmes
out=$work/$v
dl=$work/dl
mkdir -p "$out" "$dl"

git archive --prefix="coc-alarmes-$v/" HEAD | gzip -9n > "$out/coc-alarmes-$v-src.tar.gz"
[ "${1:-}" = src ] && { sha256sum "$out/coc-alarmes-$v-src.tar.gz"; exit; }

gh=https://github.com
pbs=$gh/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.13.18%2B20261215
sc=$gh/Genymobile/scrcpy/releases/download/v5.2
get() {  # file sha256 url
    [ -f "$dl/$1" ] || { curl -fL --no-progress-meter -o "$dl/$1.part" "$3" && mv "$dl/$1.part" "$dl/$1"; }
    [ -z "$2" ] || echo "$2  $dl/$1" | sha256sum --quiet -c
}
get python-linux.tar.gz ff74eb4cbfedf13968cb04545b4626bbcd1c05bf976f7dbaa625cb5143ef44b7 $pbs-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz
get python-win.tar.gz 8eeb270d51cc9cd544cb6c314719f170b251859b61016ec7915494d016ef5932 $pbs-x86_64-pc-windows-msvc-install_only_stripped.tar.gz
get scrcpy-linux.tar.gz b5a13b73dd82d39dd2816b68e28c2f1ef8944d116b29b21b7f0ffd4cda174a9d $sc/scrcpy-linux-x86_64-v5.2.tar.gz
get scrcpy-win.zip f5f70ed1f7fa09577f1b6d79743623bfd52f325c5e4d3c37eec6771d8234e0fa $sc/scrcpy-win64-v5.2.zip
get appimagetool "" $gh/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
get runtime-x86_64 "" $gh/AppImage/type2-runtime/releases/download/continuous/runtime-x86_64
chmod +x "$dl/appimagetool"

rm -rf "${work:?}/stage"
stage=$work/stage
host=$stage/host
mkdir -p "$host"
tar xzf "$dl/python-linux.tar.gz" -C "$host"
pip() { PIP_CACHE_DIR=$work/pip "$host/python/bin/python3" -I -m pip --disable-pip-version-check "$@"; }

# rapidocr asks for opencv-python (its own Qt windows): the headless one does the same job
deps=(PyQt6 pillow numpy zstandard av onnxruntime opencv-python-headless pyclipper shapely PyYAML six
      tqdm omegaconf requests colorlog google-auth-oauthlib google-api-python-client)

common() {  # app folder
    mkdir -p "$1/app"
    cp ./*.py "$1/app/"
    cp -r ui polices donnees "$1/app/"
    cp LICENSE "$1/"
}

# only Calendar is used; the other Google API descriptions, QML and Qt translations are dead weight
trim() {  # site-packages
    find "$1/googleapiclient/discovery_cache/documents" -type f ! -name calendar.v3.json -delete
    rm -rf "${1:?}/PyQt6/Qt6/qml" "${1:?}/PyQt6/Qt6/qsci" "${1:?}/PyQt6/Qt6/translations" "${1:?}/bin"
}

licences() {  # site-packages, destination
    "$host/python/bin/python3" -I - "$1" > "$2" <<'EOF'
import sys
from importlib.metadata import distributions
print("Bundled components. PyQt6 and Qt are GPL-3.0 / LGPL-3.0, so this bundle is distributed under the GPL-3.0.")
print("scrcpy and adb: Apache-2.0. Python: PSF-2.0. This program itself: MIT.\n")
for d in sorted(distributions(path=[sys.argv[1]]), key=lambda d: d.metadata["Name"].lower()):
    m = d.metadata
    lic = m.get("License-Expression") or (m.get("License") or "").split("\n")[0][:60]
    lic = lic or ", ".join(c.split("::")[-1].strip() for c in m.get_all("Classifier", []) if c.startswith("License"))
    print(m["Name"], d.version, "-", lic)
EOF
}

app=$stage/AppDir
mkdir -p "$app/usr"
common "$app/usr"
tar xzf "$dl/python-linux.tar.gz" -C "$app/usr"
site=$app/usr/python/lib/python3.13/site-packages
pip install -q --only-binary=:all: --target "$site" "${deps[@]}"
pip install -q --no-deps --target "$site" rapidocr
mkdir -p "$app/usr/scrcpy"
tar xzf "$dl/scrcpy-linux.tar.gz" -C "$app/usr/scrcpy" --strip-components=1
trim "$site"
licences "$site" "$app/THIRD-PARTY.txt"
cp packaging/common/coc-alarmes.desktop ui/icone.png "$app/"
mv "$app/icone.png" "$app/coc-alarmes.png"
install -Dm644 packaging/common/io.github.glime32.coc_alarmes.metainfo.xml -t "$app/usr/share/metainfo"
cat > "$app/AppRun" <<'EOF'
#!/bin/sh
here=$(dirname "$(readlink -f "$0")")
exec "$here/usr/python/bin/python3" -E -s -B "$here/usr/app/app.py" "$@"
EOF
chmod +x "$app/AppRun"
ARCH=x86_64 "$dl/appimagetool" --appimage-extract-and-run --no-appstream \
    --runtime-file "$dl/runtime-x86_64" "$app" "$out/coc-alarmes-$v-x86_64.AppImage" >/dev/null

win=$stage/coc-alarmes
common "$win"
tar xzf "$dl/python-win.tar.gz" -C "$win"
site=$win/python/Lib/site-packages
winpip=(install -q --platform win_amd64 --python-version 3.13 --only-binary=:all: --target "$site")
# markers are read on Linux, so the Windows-only requirement is named here
pip "${winpip[@]}" "${deps[@]}" colorama
pip "${winpip[@]}" --no-deps rapidocr
unzip -q "$dl/scrcpy-win.zip" -d "$win"
mv "$win"/scrcpy-win64-* "$win/scrcpy"
trim "$site"
licences "$site" "$win/THIRD-PARTY.txt"

zig=$HOME/.cache/releases/chaine/zig/zig
"$zig" cc -target x86_64-windows-gnu -O2 -s -municode -Wl,--subsystem,windows \
    packaging/windows/launcher.c -lkernel32 -luser32 -o "$win/coc-alarmes.exe"
(cd "$stage" && 7z a -tzip -mx=9 -bso0 -bsp0 "$out/coc-alarmes-$v-windows-x64.zip.tmp" coc-alarmes)
mv "$out/coc-alarmes-$v-windows-x64.zip.tmp" "$out/coc-alarmes-$v-windows-x64.zip"

(cd "$out" && sha256sum coc-alarmes-"$v"-* > SHA256SUMS && ls -l && cat SHA256SUMS)
echo "built from $(git -C "$repo" rev-parse --short HEAD)"
