#!/usr/bin/env bash
set -eu
ROOT=$PWD
EVIDENCE=~/.no-mistakes/evidence/01M8TYJWEWERK9T401T1SYEJMF
LAB=$(mktemp -d "$PWD/.nm-test/portable.XXXXXX")
bin/fm-lab-home.sh create "$LAB" >/dev/null
export FM_HOME=$LAB FM_PROCEVENT_CLAIM_ROOT="$LAB/claims"
unset FM_ROOT_OVERRIDE FM_STATE_OVERRIDE FM_DATA_OVERRIDE FM_CONFIG_OVERRIDE FM_PROJECTS_OVERRIDE
cleanup() {
  rc=$?
  if [ "$rc" -ne 0 ]; then
    printf '\nDiagnostic state after failed manual drive:\n'
    ls -la "$LAB/state" "$LAB/state/procevent-inbox" "$LAB/claims" 2>/dev/null || true
    for f in "$LAB/state"/procevent*/* "$LAB/state/when"/*; do
      [ -f "$f" ] || continue
      printf '\n%s\n' "$f"
      cat "$f"
    done
  fi
  "$ROOT/bin/fm-procevent.sh" sweep-home >/dev/null 2>&1 || true
  rm -rf "$LAB"
}
trap cleanup EXIT
run() { printf '\n$'; printf ' %q' "$@"; printf '\n'; "$@"; }
run bin/fm-procevent-when.sh arm local-proof --interval 0.2 --stable 1 --deadline 30 --condition /bin/test -f "$LAB/trigger" --action /usr/bin/touch "$LAB/action-ran"
run bin/fm-procevent.sh ensure-listening when-local-proof
run bin/fm-procevent.sh list
test ! -e "$LAB/action-ran"
touch "$LAB/trigger"
for i in {1..200}; do
  [ -e "$LAB/action-ran" ] && [ -s "$LAB/state/.wake-queue" ] && [ ! -e "$LAB/state/procevent/when-local-proof.source" ] && break
  sleep 0.2
done
test -e "$LAB/action-ran"
RESULT=$(ls "$LAB/state/procevent-inbox/"*.result)
run cat "$RESULT"
run cat "$LAB/state/.wake-queue"
run bin/fm-procevent.sh classify "$RESULT"
run bin/fm-procevent.sh handled when-local-proof 1
run bin/fm-procevent.sh handled when-local-proof 1
run bin/fm-procevent-when.sh arm cancel-proof --interval 0.2 --stable 1 --deadline 60 --condition /bin/test -f "$LAB/never" --action /usr/bin/touch "$LAB/must-not-run"
run bin/fm-procevent.sh ensure-listening when-cancel-proof
run bin/fm-procevent.sh list
run bin/fm-procevent-when.sh retire cancel-proof
run bin/fm-procevent.sh list
test ! -e "$LAB/must-not-run"
test ! -e "$LAB/claims/when-cancel-proof.claim"
printf '\nObserved real local condition action, durable result, idempotent acknowledgement, and cancellation without the forbidden action.\n'
