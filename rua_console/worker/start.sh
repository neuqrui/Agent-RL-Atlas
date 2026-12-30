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
export PYTHONPATH="${DUPLEX_ROOT:-$PWD/harness-rl/.deps/duplex}/src:${PYTHONPATH:-}"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 LP_NUM_THREADS=3 PYTHONHASHSEED=0
exec "$lib/bin/python" -Bu rua_console/worker/episode.py "$@"
