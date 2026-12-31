#!/usr/bin/env bash
# Build a private dependency tree. Never patch a separately installed package.
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
deps="$root/.deps"
mkdir -p "$deps"
checkout() {
    local path="$root/$1" rev="$3"
    if [[ ! -d "$path/.git" ]]; then
        git init -q "$path"
        git -C "$path" remote add origin "https://github.com/$2.git"
    fi
    if ! git -C "$path" rev-parse --verify HEAD >/dev/null 2>&1; then
        git -c http.version=HTTP/1.1 -C "$path" fetch -q --depth 1 origin "$rev"
        git -C "$path" checkout -q --detach "$rev"
    fi
    [[ "$(git -C "$path" rev-parse HEAD)" == "$rev" ]] || { echo "Wrong dependency revision in $path" >&2; exit 1; }
}
apply_once() {
    local file="$root/patches/verl/$2.patch"
    if ! git -C "$root/$1" apply --reverse --check "$file" 2>/dev/null; then
        git -C "$root/$1" apply --check "$file"
        git -C "$root/$1" apply "$file"
    fi
}
case "${1:-help}" in
  train)
    checkout uni-agent/verl verl-project/verl 2bc6ac46043e31855cea194236ff7548c91817c8
    apply_once uni-agent/verl penalty
    apply_once uni-agent/verl vision
    ;;
  office) checkout .deps/synthesis neuqrui/agent-data-synthesis 686a62c1587ae41f17e082c468cee1a034cda629 ;;
  rua|rua_console|console)
    if [[ "$1" != rua && ! -f "$root/../rua_console/harness/pyrualean/skydive/duplex_runtime.py" ]]; then
        echo "Missing bundled Duplex runtime. Restore rua_console/harness from this checkout." >&2
        exit 1
    fi
    checkout .deps/coder DAGroup-PKU/PyRUA-Lean fbabc0e341b0aad39cde12dd5c49e34a112846b3
    ;;
  *) echo 'Usage: bash setup.sh train|office|rua|rua_console'; exit 2 ;;
esac
