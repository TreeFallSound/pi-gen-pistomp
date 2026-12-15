#!/bin/sh
# Save the system clock so the next boot starts from it, not from the last NTP sync.
# systemd restores the time from the mtime of this file; timesyncd only touches it
# on a sync or a clean stop, so an offline session or a pulled plug leaves it old.
# Usage: pistomp-clock-save [SECONDS_AHEAD]
# At shutdown the caller passes a few seconds: journald logs after us, and a boot that
# starts before its last journal line makes journald rotate. NTP corrects the excess.
# Never move the file backwards: before the first NTP step the clock can be stale.
f=/var/lib/systemd/timesync/clock
[ -d "$(dirname "$f")" ] || exit 0
target=$(( $(date +%s) + ${1:-0} ))
last=$(stat -c %Y "$f" 2>/dev/null || echo 0)
[ "$target" -ge "$last" ] && touch -d "@$target" "$f"
exit 0
