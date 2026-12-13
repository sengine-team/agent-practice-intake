#!/usr/bin/env bash
# shellcheck shell=bash
# shellcheck disable=SC2154 # case_dir comes from the harness.
set -euo pipefail

new_case uninstall
seed_foreign "$case_dir"
run_sh "$case_dir" bash --host all
assert_status "$(cat "$case_dir/status")" 0 'install before uninstall'
: >"$case_dir/state/log"
run_sh "$case_dir" bash --uninstall --host all
assert_status "$(cat "$case_dir/status")" 0 'uninstall all'
[[ ! -e $(stage_of "$case_dir") ]] || fail 'uninstall left the stage directory'
[[ -f $(lock_of "$case_dir") ]] || fail 'uninstall removed the staging lock'
assert_eq "$(jq -r '[.[] | select(.name=="agent-practice-intake-local")] | length' "$case_dir/state/claude-market.json")" 0 \
	'claude marketplace after uninstall'
assert_eq "$(jq -r '[.[] | select(.name=="other-market")] | length' "$case_dir/state/claude-market.json")" 1 \
	'foreign claude marketplace after uninstall'
assert_eq "$(count_name "$case_dir/state/grok.json" agent-practice-intake)" 0 'grok after uninstall'
assert_eq "$(count_name "$case_dir/state/grok.json" other-plugin)" 1 'foreign grok after uninstall'
assert_eq "$(count_name "$case_dir/state/agy.json" agent-practice-intake)" 0 'agy after uninstall'
assert_eq "$(count_name "$case_dir/state/agy.json" other-plugin)" 1 'foreign agy after uninstall'
assert_eq "$(count_name "$case_dir/state/codex-market.json" agent-practice-intake-local)" 0 \
	'codex marketplace after uninstall'
assert_eq "$(jq -r '[.[] | select(.pluginId=="other-plugin@other")] | length' "$case_dir/state/codex-plugins.json")" 1 \
	'foreign codex plugin after uninstall'
[[ $(cat "$case_dir/data/agent-practices/other-repo/keep.txt") == keep ]] || fail 'uninstall removed another repo'
[[ $(cat "$case_dir/data/keep.txt") == keep ]] || fail 'uninstall removed unrelated data'
run_sh "$case_dir" bash --uninstall --host all
assert_status "$(cat "$case_dir/status")" 0 'second uninstall'

new_case uninstall-one
run_sh "$case_dir" bash --host all
assert_status "$(cat "$case_dir/status")" 0 'install before partial uninstall'
run_sh "$case_dir" bash --uninstall --host claude
assert_status "$(cat "$case_dir/status")" 0 'uninstall claude only'
assert_eq "$(jq -r '[.[] | select(.name=="agent-practice-intake-local")] | length' "$case_dir/state/claude-market.json")" 0 \
	'partial uninstall left Claude'
assert_eq "$(count_name "$case_dir/state/grok.json" agent-practice-intake)" 1 'partial uninstall removed Grok'
[[ -d $(stage_of "$case_dir")/versions ]] || fail 'partial uninstall removed the stage'
[[ -f $(lock_of "$case_dir") ]] || fail 'partial uninstall removed the staging lock'

new_case uninstall-absent
run_sh "$case_dir" bash --uninstall --host claude
assert_status "$(cat "$case_dir/status")" 0 'uninstall when nothing is installed'
[[ ! -e $(stage_of "$case_dir") ]] || fail 'absent uninstall created the stage directory'
[[ -f $(lock_of "$case_dir") ]] || fail 'absent uninstall did not lock beside the stage'
