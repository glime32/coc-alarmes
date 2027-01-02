#!/usr/bin/env python3
"""Writes the checksums of the built files into the recipes. Run after tools/build-release.sh."""
import hashlib
import re
from pathlib import Path

repo = Path(__file__).resolve().parent.parent
v = re.search(r'<release version="([^"]+)"',
              next((repo / "packaging/common").glob("*.metainfo.xml")).read_text())[1]
out = Path.home() / ".cache/releases/coc-alarmes" / v
src = (out / f"coc-alarmes-{v}-src.tar.gz").read_bytes()
win = (out / f"coc-alarmes-{v}-windows-x64.zip").read_bytes()
s256, s512 = hashlib.sha256(src).hexdigest(), hashlib.sha512(src).hexdigest()
w256 = hashlib.sha256(win).hexdigest()

for f in (repo / "packaging").rglob("*"):
    if not f.is_file() or "common" in f.parts:
        continue
    t = old = f.read_text()
    t = re.sub(r"(sha256sums=\(')[^']*", rf"\g<1>{s256}", t)
    t = re.sub(r"^[0-9a-f]{128}(?=  coc)|^SHA512(?=  coc)", s512, t, flags=re.M)
    t = re.sub(r"^(checksum=)\S+", rf"\g<1>{s256}", t, flags=re.M)
    t = re.sub(r'(sha256 (?:= )?")[^"]*', rf"\g<1>{s256}", t)
    t = re.sub(r"(source-checksum: sha256/)\S+", rf"\g<1>{s256}", t)
    t = re.sub(r'("hash": ")[^"]*', rf"\g<1>{w256}", t)
    t = re.sub(r"(-Checksum64 ')[^']*", rf"\g<1>{w256}", t)
    t = re.sub(r"(InstallerSha256: )\S+", rf"\g<1>{w256}", t)
    if t != old:
        f.write_text(t)
        print(f.relative_to(repo))
