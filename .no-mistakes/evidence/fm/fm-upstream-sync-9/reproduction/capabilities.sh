#!/usr/bin/env bash
set -u
printf 'Host: '; uname -s
printf 'Docker: '; docker info --format 'OSType={{.OSType}} Architecture={{.Architecture}}'
printf '\nNative-Windows routes on PATH:\n'
for command_name in wine wine64 pwsh qemu-system-x86_64 qemu-system-aarch64; do
  if command -v "$command_name"; then :; else printf '%s absent\n' "$command_name"; fi
done
printf '\nAvailable Linux container tools:\n'
docker run --rm --network none --entrypoint /bin/sh langgenius/dify-api:1.20.0 -c 'uname -s; for tool in bash git flock claude herdr tmux jq; do command -v "$tool" || printf "%s absent\n" "$tool"; done'
printf '\nHost Claude:\n'
claude --version
printf '\nCredential environment presence only:\n'
python3 - <<'PY'
import os
for name in ['ANTHROPIC_API_KEY','ANTHROPIC_AUTH_TOKEN','CLAUDE_CODE_OAUTH_TOKEN']:
 print(name+'='+('present' if os.environ.get(name) else 'absent'))
PY
printf '\nRequired Herdr lab prepare:\n'
FM_HERDR_LAB_STATE_DIR="$PWD/.nm-test/herdr-state" XDG_CONFIG_HOME=.nm-test/herdr-config bash bin/fm-herdr-lab.sh prepare fm-lab-boot
rc=$?
printf 'prepare exit=%s\n' "$rc"
exit 0
