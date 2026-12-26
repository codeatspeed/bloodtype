#!/usr/bin/env bash
# Installs what is missing, without root: Python packages in .venv, and two free fonts in fonts/. That is all the
# standalone presets need. On Debian and Ubuntu it also puts into .tools what the system lacks of hb-shape, for the
# linter, and, if Blood is installed, of clang, with which Blood links the author preset.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
mkdir -p .tools/bin .cache

# Unpacks Ubuntu or Debian packages into .tools/deb.
unpack() {
  command -v apt-get >/dev/null || { echo "setup: not needed to patch, but missing for the author preset: $1" >&2; return 1; }
  local tmp; tmp=$(mktemp -d)
  (cd "$tmp" && apt-get download "$@" >/dev/null && for d in *.deb; do dpkg -x "$d" "$root/.tools/deb"; done)
  rm -r "$tmp"
}

if ! command -v hb-shape >/dev/null && [ ! -x .tools/bin/hb-shape ]; then
  unpack libharfbuzz-bin && ln -sf ../deb/usr/bin/hb-shape .tools/bin/hb-shape
fi

if command -v blood >/dev/null && ! command -v clang >/dev/null && [ ! -x .tools/bin/clang ]; then
  unpack clang-18 lld-18 libllvm18 libclang-cpp18 libclang-common-18-dev
  for tool in clang ld.lld; do
    cat > ".tools/bin/$tool" <<EOF
#!/bin/sh
export LD_LIBRARY_PATH="$(echo "$root"/.tools/deb/usr/lib/*-linux-gnu):$root/.tools/deb/usr/lib/llvm-18/lib"
exec "$root/.tools/deb/usr/lib/llvm-18/bin/$tool" "\$@"
EOF
    chmod +x ".tools/bin/$tool"
  done
fi

if [ ! -x .venv/bin/python ]; then
  if command -v uv >/dev/null; then uv venv -q .venv; else python3 -m venv .venv; fi
fi
if command -v uv >/dev/null; then
  uv pip install -q --python .venv/bin/python -r assembler/requirements.txt
else
  .venv/bin/python -m pip install -q -r assembler/requirements.txt
fi
.venv/bin/python scripts/fetch_fonts.py

echo "setup: done"
