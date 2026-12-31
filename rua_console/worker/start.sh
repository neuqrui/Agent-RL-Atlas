#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/../.."
if [[ -f rua_console/worker/config.local ]]; then source rua_console/worker/config.local; fi
if [[ ${1:-} == trace ]]; then
    shift
    exec python3 -B rua_console/worker/archive.py "$@"
fi
lib="${LIBERO_ENV:-$PWD/harness-rl/.deps/coder/.envs/libero}"
source "$lib/pyrua-libero.env"
# Keep the original pyrualean package layout and prefer it over the Coder
# environment. DUPLEX_ROOT is an explicit override for an upstream checkout.
src="$PWD/rua_console/harness"
if [[ -n "${DUPLEX_ROOT:-}" ]]; then src="$DUPLEX_ROOT/src"; fi
if [[ ! -f "$src/pyrualean/skydive/duplex_runtime.py" ]]; then
    echo "Missing Duplex runtime in $src. Check the checkout or DUPLEX_ROOT." >&2
    exit 1
fi
export PYTHONPATH="$src${PYTHONPATH:+:$PYTHONPATH}"
if [[ ${1:-} == --check-harness ]]; then
    exec "$lib/bin/python" -B - "$src" <<'PYTHON'
from pathlib import Path
import sys
from pyrualean import play
from pyrualean.skydive import duplex_runtime, stream_parser, reflex, voice

root = Path(sys.argv[1]).resolve() / "pyrualean"
for module in (play, duplex_runtime, stream_parser, reflex, voice):
    path = Path(module.__file__).resolve()
    if root not in path.parents:
        raise SystemExit(f"Unexpected {module.__name__} module at {path}")
    print(path)
PYTHON
fi
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 LP_NUM_THREADS=3 PYTHONHASHSEED=0
exec "$lib/bin/python" -Bu rua_console/worker/episode.py "$@"
