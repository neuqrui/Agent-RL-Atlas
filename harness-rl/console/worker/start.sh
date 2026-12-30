#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/../.."
if [[ -f console/worker/config.local ]]; then source console/worker/config.local; fi
if [[ ${1:-} == trace ]]; then
    shift
    exec python3 -B console/worker/archive.py "$@"
fi
lib="${LIBERO_ENV:-$PWD/.deps/coder/.envs/libero}"
source "$lib/pyrua-libero.env"
export PYTHONPATH="${DUPLEX_ROOT:-$PWD/.deps/duplex}/src:${PYTHONPATH:-}"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 LP_NUM_THREADS=3 PYTHONHASHSEED=0
exec "$lib/bin/python" -Bu console/worker/episode.py "$@"
