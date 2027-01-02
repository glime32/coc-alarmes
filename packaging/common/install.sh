#!/bin/sh
# Used by every Linux recipe: DESTDIR=… PREFIX=/usr sh packaging/common/install.sh
set -eu
cd "$(dirname "$0")/../.."
prefix=${PREFIX:-/usr}
root=${DESTDIR:-}$prefix
app=$root/share/coc-alarmes
id=io.github.glime32.coc_alarmes

mkdir -p "$app/ui" "$app/polices" "$app/donnees" "$root/bin"
cp ./*.py "$app/"
cp ui/* "$app/ui/"
cp polices/* "$app/polices/"
cp donnees/* "$app/donnees/"
cat > "$root/bin/coc-alarmes" <<EOF
#!/bin/sh
exec ${PYTHON:-python3} $prefix/share/coc-alarmes/app.py "\$@"
EOF
chmod 755 "$root/bin/coc-alarmes"

install -Dm644 packaging/common/coc-alarmes.desktop "$root/share/applications/coc-alarmes.desktop"
install -Dm644 ui/icone.png "$root/share/icons/hicolor/256x256/apps/coc-alarmes.png"
install -Dm644 packaging/common/$id.metainfo.xml "$root/share/metainfo/$id.metainfo.xml"
install -Dm644 LICENSE "$root/share/licenses/coc-alarmes/LICENSE"
