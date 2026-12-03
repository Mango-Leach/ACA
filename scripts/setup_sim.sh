#!/usr/bin/env bash
# Prepare and build the simulator from a clean checkout of this repo. Safe to rerun.
#   0. create .venv with cmake + ninja (if missing)
#   1. clone ramulator2 at the pinned commit (if missing)
#   2. apply patches/*.patch (skipped if already applied)
#   3. copy our components src/*.{cpp,h} into ramulator2/src/ramulator/controller/aqos/
#   4. configure + build (Release, Ninja); the build also regenerates Python wrappers
# Usage: bash scripts/setup_sim.sh [--no-build]
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SIM="$ROOT/ramulator2"
PIN=7bead6cb7c4b03e095c6d4769ae3181a8e0bf6da
export PATH="$ROOT/.venv/bin:$PATH"

# Build tools in a project-local venv (nothing installed globally).
if [ ! -x "$ROOT/.venv/bin/cmake" ]; then
  python3 -m venv --without-pip "$ROOT/.venv"
  pip3 --python "$ROOT/.venv/bin/python" install -q cmake ninja
  echo "installed cmake + ninja into $ROOT/.venv"
fi

if [ ! -d "$SIM/.git" ]; then
  git clone https://github.com/CMU-SAFARI/ramulator2.git "$SIM"
  git -C "$SIM" checkout -q "$PIN"
fi
[ "$(git -C "$SIM" rev-parse HEAD)" = "$PIN" ] || { echo "ramulator2 is not at pinned commit $PIN"; exit 1; }

for p in "$ROOT"/patches/*.patch; do
  [ -e "$p" ] || continue
  if git -C "$SIM" apply --reverse --check "$p" 2>/dev/null; then
    echo "patch already applied: $(basename "$p")"
  else
    git -C "$SIM" apply "$p"
    echo "applied: $(basename "$p")"
  fi
done

# Our components live in aqos/src; the simulator tree gets a copy (codegen does not follow symlinks).
DEST="$SIM/src/ramulator/controller/aqos"
mkdir -p "$DEST"
rsync -a --delete --include='*.cpp' --include='*.h' --exclude='*' "$ROOT/src/" "$DEST/"
grep -qx 'src/ramulator/controller/aqos/' "$SIM/.git/info/exclude" 2>/dev/null \
  || echo 'src/ramulator/controller/aqos/' >> "$SIM/.git/info/exclude"
echo "synced $(ls "$DEST" | wc -l) component file(s) into $DEST"

if [ "${1:-}" != "--no-build" ]; then
  cd "$SIM"
  cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DPython_EXECUTABLE=/usr/bin/python3 > /dev/null
  cmake --build build --parallel 8
fi
