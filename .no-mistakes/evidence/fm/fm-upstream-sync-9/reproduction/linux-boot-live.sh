#!/usr/bin/env bash
set -eu
ROOT=$PWD
LAB=$(mktemp -d "$PWD/.nm-test/boot.XXXXXX")
bin/fm-lab-home.sh create "$LAB" >/dev/null
trap 'rm -rf "$LAB"' EXIT
git init -q "$LAB"
ln -s "$ROOT/bin" "$LAB/bin"
ln -s "$ROOT/AGENTS.md" "$LAB/AGENTS.md"
printf 'herdr\n' > "$LAB/config/backend"
mkdir -p "$LAB/config/monitoring-autostart"
run_boot() { bash bin/fm-primary-boot.sh "$LAB" fm-lab-boot; }
printf 'Platform: '; uname -a
printf '\nMalformed lock:\n'
printf 'not-a-pid\n' > "$LAB/state/.lock"
if run_boot; then exit 1; fi
[ "$(cat "$LAB/state/.lock")" = not-a-pid ]
test ! -e "$LAB/config/monitoring-autostart/attempt"
rm "$LAB/state/.lock"
printf '\nConcurrent activation:\n'
exec 8>"$LAB/config/monitoring-autostart/activation.lock"
flock -n 8
run_boot
test ! -e "$LAB/config/monitoring-autostart/attempt"
flock -u 8
exec 8>&-
printf '\nSame-boot quarantine:\n'
cat /proc/sys/kernel/random/boot_id > "$LAB/config/monitoring-autostart/attempt"
if run_boot; then exit 1; fi
[ "$(cat "$LAB/config/monitoring-autostart/attempt")" = "$(cat /proc/sys/kernel/random/boot_id)" ]
printf '\nWrong home backend:\n'
printf 'tmux\n' > "$LAB/config/backend"
if run_boot; then exit 1; fi
printf '\nInvalid session and relative home:\n'
if bash bin/fm-primary-boot.sh "$LAB" bad/session; then exit 1; fi
if bash bin/fm-primary-boot.sh relative fm-lab-boot; then exit 1; fi
printf '\nObserved real Linux launcher refusals and stand-down without launching a primary or changing its lock/attempt.\n'
