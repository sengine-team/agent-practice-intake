#!/usr/bin/env bash
# shellcheck shell=bash
# shellcheck disable=SC2154 # root, tmp, tools, and case_dir come from the harness.
set -euo pipefail

[[ -x $root/install.sh ]] || fail 'install.sh is not executable'

new_case help
run_sh "$case_dir" bash --help
assert_status "$(cat "$case_dir/status")" 0 'help'
grep -q -- '--host' "$case_dir/out" || fail 'help text omits --host'
[[ ! -e $(stage_of "$case_dir") ]] || fail 'help created a stage directory'

if [[ -n $dash_bin ]]; then
	new_case dash-install
	run_sh "$case_dir" "$dash_bin" --host claude
	assert_status "$(cat "$case_dir/status")" 0 'dash install'
fi

new_case bad-flag
run_sh "$case_dir" bash --bogus
assert_status "$(cat "$case_dir/status")" 2 'unknown flag'
[[ ! -e $(stage_of "$case_dir") ]] || fail 'bad flag created a stage directory'

new_case bad-host
run_sh "$case_dir" bash --host nope
assert_status "$(cat "$case_dir/status")" 2 'unknown host'

new_case missing-host-value
run_sh "$case_dir" bash --host
assert_status "$(cat "$case_dir/status")" 2 'missing --host value'

new_case none
run_sh "$case_dir" bash --host none
assert_status "$(cat "$case_dir/status")" 0 '--host none'
grep -q 'skipped' "$case_dir/out" || fail '--host none did not say it skipped'
log_lacks "$case_dir" 'claude '
[[ ! -e $(stage_of "$case_dir") ]] || fail '--host none created a stage directory'
[[ ! -e $(lock_of "$case_dir") ]] || fail '--host none created the staging lock'

new_case auto-none
HOME="$case_dir/home" XDG_DATA_HOME="$case_dir/data" PATH="$tools" \
	run_captured "$case_dir" bash "$root/install.sh" --host auto
assert_status "$status" 1 'auto with no hosts'
[[ ! -e $(stage_of "$case_dir") ]] || fail 'auto with no hosts created a stage directory'

new_case all-missing
rm -f -- "$case_dir/stubs/agy"
run_sh "$case_dir" bash --host all
assert_status "$(cat "$case_dir/status")" 1 '--host all with agy missing'
[[ ! -s $case_dir/state/log ]] || fail '--host all invoked a host CLI before failing'
[[ ! -e $(stage_of "$case_dir") ]] || fail '--host all created a stage directory'
grep -q 'agy' "$case_dir/out" || fail '--host all did not name the missing CLI'

new_case dry-missing
rm -f -- "$case_dir/stubs/agy"
run_sh "$case_dir" bash --dry-run --host all
assert_status "$(cat "$case_dir/status")" 1 'dry-run --host all with agy missing'
[[ ! -e $(stage_of "$case_dir") ]] || fail 'failed dry-run created a stage directory'

new_case unset-home
XDG_DATA_HOME="$case_dir/data" PATH="$case_dir/stubs:$tools" \
	run_captured "$case_dir" env -u HOME bash "$root/install.sh" --host none
assert_status "$status" 1 'unset HOME'

new_case posix-lock
mkdir -p -- "$case_dir/data/agent-practices/agent-practice-intake.lock"
HOME="$case_dir/home" XDG_DATA_HOME="$case_dir/data" PATH="$case_dir/stubs:$tools" \
	run_captured "$case_dir" "$tools/bash" --posix "$root/install.sh" --host claude
assert_status "$status" 1 'posix lock open failure'
grep -F -q 'cannot open the staging lock' "$case_dir/out" || fail 'posix mode exited before the lock error'
[[ ! -e $(stage_of "$case_dir") ]] || fail 'posix lock failure created the stage directory'

new_case posixly-correct
mkdir -p -- "$case_dir/data/agent-practices/agent-practice-intake.lock"
HOME="$case_dir/home" XDG_DATA_HOME="$case_dir/data" PATH="$case_dir/stubs:$tools" \
	POSIXLY_CORRECT=y run_captured "$case_dir" "$tools/bash" "$root/install.sh" --host claude
assert_status "$status" 1 'POSIXLY_CORRECT lock open failure'
grep -F -q 'cannot open the staging lock' "$case_dir/out" || fail 'POSIXLY_CORRECT exited before the lock error'

new_case positional
run_sh "$case_dir" bash claude
assert_status "$(cat "$case_dir/status")" 0 'positional claude'
grep -q 'deprecated' "$case_dir/out" || fail 'positional host did not warn'
log_has "$case_dir" 'claude plugin install' || fail 'positional claude did not install'
log_lacks "$case_dir" 'codex '

new_case csv
run_sh "$case_dir" bash --host claude --host grok
assert_status "$(cat "$case_dir/status")" 0 'repeatable --host'
log_has "$case_dir" 'claude plugin install' || fail 'repeatable host skipped Claude'
log_has "$case_dir" 'grok plugin install' || fail 'repeatable host skipped Grok'
log_lacks "$case_dir" 'codex '
log_lacks "$case_dir" 'agy '

if [[ -n $just_bin ]]; then
	new_case just-delegate
	HOME="$case_dir/home" XDG_DATA_HOME="$case_dir/data" PATH="$case_dir/stubs:$tools:$(dirname "$just_bin")" \
		run_captured "$case_dir" "$just_bin" --justfile "$root/justfile" install --host none
	assert_status "$status" 0 'just install --host none'
	grep -q 'skipped' "$case_dir/out" || fail 'just install did not run ./install.sh'
	[[ ! -e $(stage_of "$case_dir") ]] || fail 'just install --host none created a stage directory'
	[[ ! -e $(lock_of "$case_dir") ]] || fail 'just install --host none created the staging lock'
fi

new_case dir-lock-wait
flock_off=$tools/flock.off; rm -f -- "$flock_off"; if [[ -e $tools/flock || -L $tools/flock ]]; then mv -- "$tools/flock" "$flock_off"; fi
parent=$case_dir/data/agent-practices/agent-practice-intake.lock.d; mkdir -p -- "$parent"; printf '%s\n' "$$" >"$parent/pid"
if ! set -m 2>/dev/null; then :; fi; HOME="$case_dir/home" XDG_DATA_HOME="$case_dir/data" PATH="$case_dir/stubs:$tools" "$tools/bash" "$root/install.sh" --host claude >"$case_dir/out" 2>&1 &
waiter=$!; sleep 1; kill -0 "$waiter" && [[ -d $parent && $(cat "$parent/pid") == "$$" ]] || fail 'waiter removed the held directory lock'
if ! kill -INT "$waiter" 2>/dev/null; then :; fi; sleep 1; if kill -0 "$waiter" 2>/dev/null; then kill -TERM "$waiter" || fail 'cannot stop the directory-lock waiter'; fi
if wait "$waiter"; then fail 'waiter installed while the directory lock was held'; fi; [[ -d $parent && $(cat "$parent/pid") == "$$" ]] || fail 'signal removed the held directory lock'
set +m; if [[ -e $flock_off || -L $flock_off ]]; then mv -- "$flock_off" "$tools/flock"; fi
