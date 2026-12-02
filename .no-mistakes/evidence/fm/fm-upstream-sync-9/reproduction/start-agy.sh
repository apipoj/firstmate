#!/usr/bin/env bash
set -eu
LAB=$(mktemp -d "$PWD/.nm-test/fm-lab.XXXXXX")
bin/fm-lab-home.sh create "$LAB"
mkdir -p "$LAB/tmux"
touch "$LAB/config/agy-async" "$LAB/state/live-task.meta"
printf '%s\n' "$LAB" > .nm-test/agy-home
test ! -e .fm-secondmate-home
printf 'fm-lab-live\n' > .fm-secondmate-home
python3 - "$PWD" "$LAB" <<'PY'
import json,sys
from pathlib import Path
root,lab=map(Path,sys.argv[1:])
(lab/"settings.json").write_text(json.dumps({"trustedWorkspaces":[str(root)]}))
PY
AGY=$(command -v agy)
env -u NO_MISTAKES_GATE -u FM_GATE_REFUSE_BYPASS -u FM_ROOT_OVERRIDE -u FM_STATE_OVERRIDE -u FM_DATA_OVERRIDE -u FM_CONFIG_OVERRIDE -u FM_PROJECTS_OVERRIDE -u CLAUDECODE -u CLAUDE_PID -u CLAUDE_CODE_SESSION_ID TMUX_TMPDIR="$LAB/tmux" tmux -S .nm-test/agy.sock new-session -d -s primary -x 120 -y 36 -c "$PWD" -e FM_HOME="$LAB" -e FM_POLL=1 -e FM_SIGNAL_GRACE=0 "$AGY --settings $LAB/settings.json --effort low --dangerously-skip-permissions"
