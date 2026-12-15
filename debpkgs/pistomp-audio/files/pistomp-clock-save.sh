#!/bin/sh
# Save the system clock so the next boot starts from it, not from the last NTP sync.
# systemd restores the time from the mtime of this file; timesyncd only touches it
# on a sync or a clean stop, so an offline session or a pulled plug leaves it old.
# Never move it backwards: before the first NTP step the clock can be stale.
f=/var/lib/systemd/timesync/clock
[ -d "$(dirname "$f")" ] || exit 0
now=$(date +%s)
last=$(stat -c %Y "$f" 2>/dev/null || echo 0)
[ "$now" -ge "$last" ] && touch "$f"
exit 0
