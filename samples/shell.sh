#!/usr/bin/env bash
set -euo pipefail

target="${1:-build}"

log() {
    echo "[$(date +%T)] $*"
}

function clean {
    rm -rf "$target"
}

build() {
    mkdir -p "$target"
    for file in src/*.c; do
        log "compiling $file"
        cc -c "$file" -o "$target/$(basename "$file" .c).o"
    done
}

if [ "$target" = clean ]; then
    clean
else
    build
fi
