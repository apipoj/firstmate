#!/usr/bin/env bash
set -eu
ROOT=$PWD
LAB=$(mktemp -d "$PWD/.nm-test/hc.XXXXXX")
bin/fm-lab-home.sh create "$LAB" >/dev/null
export FM_HOME=$LAB FM_HC_SOCKET=.nm-test/hc.sock HC_SESSION=fm-lab-nm
export XDG_CONFIG_HOME="$LAB/config" XDG_STATE_HOME="$LAB/state"
unset FM_ROOT_OVERRIDE FM_STATE_OVERRIDE FM_DATA_OVERRIDE FM_CONFIG_OVERRIDE FM_PROJECTS_OVERRIDE
. bin/fm-backend.sh
fm_backend_source hc
cleanup() {
  fm_backend_hc_cli "$HC_SESSION" server stop --json || true
  rm -rf "$LAB"
}
trap cleanup EXIT
run() { printf '\n$'; printf ' %q' "$@"; printf '\n'; "$@"; }
run hc --version
run fm_backend_hc_container_ensure
TASK=$(fm_backend_hc_create_task "$HC_SESSION" fm-local "$PWD")
printf 'created=%s:%s\n' "$HC_SESSION" "$TASK"
run fm_backend_hc_cli "$HC_SESSION" get "$TASK" --json
if fm_backend_hc_create_task "$HC_SESSION" fm-local "$PWD"; then
  echo 'duplicate task unexpectedly accepted'; exit 1
fi
run fm_backend_hc_send_text_line "$HC_SESSION:$TASK" 'printf "HCLIVE_%s\\n" "COMMAND_OK"' fm-local
for i in {1..50}; do
  SCREEN=$(fm_backend_hc_capture "$HC_SESSION:$TASK" 100 fm-local)
  [[ "$SCREEN" == *HCLIVE_COMMAND_OK* ]] && break
  sleep 0.2
done
printf '%s\n' "$SCREEN"
[[ "$SCREEN" == *HCLIVE_COMMAND_OK* ]]
if fm_backend_hc_kill "$HC_SESSION:$TASK" '' fm-foreign; then
  echo 'foreign label unexpectedly accepted'; exit 1
fi
run fm_backend_hc_cli "$HC_SESSION" get "$TASK" --json
run fm_backend_hc_kill "$HC_SESSION:$TASK" '' fm-local
STATE=$(fm_backend_hc_endpoint_state "$HC_SESSION:$TASK" fm-local) || rc=$?
printf 'endpoint after close=%s\n' "$STATE"
[ "$STATE" = absent ]
printf '\nObserved real macOS default shell execution, duplicate refusal, foreign-label close refusal and owned terminal cleanup.\n'
