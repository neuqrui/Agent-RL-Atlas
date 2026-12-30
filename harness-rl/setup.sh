#!/usr/bin/env bash
# Build a private dependency tree. Never patch a separately installed package.
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
deps="$root/.deps"
mkdir -p "$deps"
checkout() {
    local path="$deps/$1" rev="$3"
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
    local file="$root/training/patches/$2.patch"
    if ! git -C "$deps/$1" apply --reverse --check "$file" 2>/dev/null; then
        git -C "$deps/$1" apply --check "$file"
        git -C "$deps/$1" apply "$file"
    fi
}
case "${1:-help}" in
  train)
    checkout uni-agent verl-project/uni-agent fbed8b542c190049ee8daab1dacb37eebaf83f1b
    checkout uni-agent/verl verl-project/verl 2bc6ac46043e31855cea194236ff7548c91817c8
    apply_once uni-agent gateway
    apply_once uni-agent/verl verl
    apply_once uni-agent sampler
    apply_once uni-agent/verl vision
    ;;
  office) checkout synthesis neuqrui/agent-data-synthesis 686a62c1587ae41f17e082c468cee1a034cda629 ;;
  rua) checkout coder DAGroup-PKU/PyRUA-Lean fbabc0e341b0aad39cde12dd5c49e34a112846b3 ;;
  console) checkout duplex DAGroup-PKU/PyRUA-Lean e5b83b2c1d096893a8d79ffa39f1c30038a8143e ;;
  *) echo 'Usage: bash setup.sh train|office|rua|console'; exit 2 ;;
esac
