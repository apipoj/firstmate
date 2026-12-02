# Targeted live verification

Target: `8806287fb69c9d66d4b2ba8339a0cf241b6210b9` over `fcb545e0e6d4871912cb4bdee8dc4370283380af`.
The ancestry transcript confirms the fork base and all four requested upstream commits, with no newer upstream commit in this merge.
Publication and PR targeting belong to the outer executor and were not performed here.

## Real product drives

- `agy 1.5.22` ran on a private 120 by 36 tmux PTY with a marked disposable FM_HOME and session-only workspace trust.
  The generated absolute tmux socket exceeded the platform limit, so all operations used the explicit relative socket `.nm-test/agy.sock` inside this worktree.
  A temporary secondmate scope marker enabled the real Stop hook in the gate worktree, and a real agy tool command acquired its lab session lock.
  The native SessionStart gate stand-down was respected.
- The agy captures and runtime logs show registration at mode 0600, an idle composer accepting a second message, real background delivery, and post-handling queue acknowledgement.
- The safety drive rejects non-owner registration and a forged delegate, stops on opt-out while retaining a wake, and breaks only the disposable channel address to provoke two real failed agentapi sends.
  It records a durable delivery failure, then the real next turn re-registers, surfaces the failure and acknowledges retained wakes.
- The attended agy host uses its delegated lock ownership to start a real watcher and pass its wake back to the same conversation.
  This proves the attended pass-through path, not an away engine turn.
- The default hook was driven with both opt-in files absent, a real synchronous watcher, and a synthetic task-status completion.
  The final capture shows acknowledgement through sequence 8.
- The portable process-event drive starts a real condition/action source, creates a disposable marker file, persists and classifies the result, acknowledges it idempotently, and retires a second live listener without firing its action.
- The real hc 0.1.21 core starts the macOS default shell, runs a command, rejects duplicate and foreign-label operations, closes the owned terminal and stops its private core.
- A disposable Linux container drives the actual boot launcher's malformed-lock, concurrent-activation, same-boot-attempt, backend and argument guards.

## Limits

The required Herdr helper refused prepare in the workspace-owned configuration because its running-fleet tripwire was absent.
No Herdr server was started, stopped or deleted.
The disposable Linux image lacks Claude and its login, and no usable Claude credential environment was supplied.
The host's normal Claude login was not declared unavailable and no credential store was read or changed.
Full cold boot restoration needs a prepared Linux lab that can satisfy the helper's tripwire and already has an authorized Claude login.
Native Windows execution also needs a Windows Git Bash runner with hc; this host and Docker daemon run Darwin and Linux respectively.
macOS hc and portable process-event results do not establish the two native Windows fixes.

## Driver setup corrections

Earlier portable-drive logs record an incorrect `/usr/bin/test` path on macOS and an observation made before queue publication completed.
The successful drive uses `/bin/test` and waits for the durable wake and source retirement.
The initial hc driver was corrected to source the public backend loader and treat the documented absent-endpoint result as successful cleanup.
The agy delegate probe was corrected to source its wake-library dependency.
The default-mode fixture was re-driven after removing synthetic task metadata too early during the first status attempt.
Final product transcripts are the `*-verified.log`, `*-final.log`, agy runtime logs and delivered terminal captures.
The first process-event regression was terminated by the caller's 300-second bound, below the repository's recorded duration hint.
A 1200-second rerun is recorded separately; its actual final status is in `procevent-repeat.json` and `procevent-repeat.log`.

The private agy primary, watcher, descendants and hc core were stopped after recording their product output.
Disposable reproduction drivers are retained under `reproduction/`.
No tracked source or permanent tests were changed.
