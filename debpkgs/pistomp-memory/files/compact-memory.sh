#!/bin/sh
# Compact once per boot before the app opens spidev, which needs a 256 KB
# contiguous block for spidev.bufsiz=163840. On a 512 MB Pi 3, fragmentation
# can fail that open with ENOMEM. Keep the RT-safe default off; allow
# unevictable pages only for this ~100 ms compaction, then restore it.
set -eu

marker=/run/pistomp/compact-memory.done
if [ -e "$marker" ]; then
    exit 0
fi
mkdir -p /run/pistomp

unevictable=/proc/sys/vm/compact_unevictable_allowed
saved=$(cat "$unevictable" 2>/dev/null || echo 0)
if [ "$saved" != 1 ]; then
    echo 1 > "$unevictable" 2>/dev/null || true
fi
echo 1 > /proc/sys/vm/compact_memory 2>/dev/null || true
if [ "$saved" != 1 ]; then
    echo "$saved" > "$unevictable" 2>/dev/null || true
fi
: > "$marker"
