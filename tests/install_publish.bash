#!/usr/bin/env bash
# shellcheck shell=bash
# shellcheck disable=SC2154 # root, tmp, tools, and case_dir come from the harness.
set -euo pipefail

new_case empty-xdg
run_sh "$case_dir" bash --host claude
rm -rf -- "$case_dir/data" "$case_dir/home/.local"
HOME="$case_dir/home" XDG_DATA_HOME='' PATH="$case_dir/stubs:$tools" \
	run_captured "$case_dir" bash "$root/install.sh" --host claude
assert_status "$status" 0 'empty XDG_DATA_HOME'
[[ -d $case_dir/home/.local/share/agent-practices/agent-practice-intake/versions ]] ||
	fail 'empty XDG_DATA_HOME did not use HOME/.local/share'

new_case auto-subset
rm -f -- "$case_dir/stubs/grok" "$case_dir/stubs/agy"
run_sh "$case_dir" bash --host auto
assert_status "$(cat "$case_dir/status")" 0 'auto subset'
grep -q 'Skipped Grok' "$case_dir/out" || fail 'auto did not skip Grok'
grep -q 'Skipped Antigravity' "$case_dir/out" || fail 'auto did not skip agy'
log_has "$case_dir" 'claude plugin marketplace add' || fail 'auto did not add Claude'
log_has "$case_dir" 'codex plugin add' || fail 'auto did not add Codex'
log_lacks "$case_dir" 'grok '
log_lacks "$case_dir" 'agy '
stage=$(stage_of "$case_dir")
[[ -f $stage/current/plugin/.claude-plugin/plugin.json ]] || fail 'auto did not stage the plugin'
[[ -L $stage/current || -d $stage/current ]] || fail 'current is not a symlink'
cmp -s "$root/plugin/.claude-plugin/plugin.json" "$stage/current/plugin/.claude-plugin/plugin.json" ||
	fail 'staged manifest differs'

case_dir=$tmp/space\ dir/case
make_stubs "$case_dir"
run_sh "$case_dir" bash --host claude,codex
assert_status "$(cat "$case_dir/status")" 0 'spaced XDG'
claude_path=$(jq -r '.[] | select(.name=="agent-practice-intake-local") | .path' "$case_dir/state/claude-market.json")
[[ -d $claude_path ]] || fail "Claude path is not a directory: $claude_path"
[[ $claude_path == *"space dir"* ]] || fail 'Claude path lost the space'

new_case idempotent
seed_foreign "$case_dir"
seed_grok_duplicates "$case_dir"
run_sh "$case_dir" bash --host all
assert_status "$(cat "$case_dir/status")" 0 'first all install'
if grep -F -q 'grok plugin uninstall' "$case_dir/state/log"; then
	uninstalls=$(grep -c -F 'grok plugin uninstall' "$case_dir/state/log")
else
	uninstalls=0
fi
if [[ $uninstalls -lt 2 ]]; then
	fail "first install uninstalled Grok $uninstalls times, want at least 2"
fi
assert_eq "$(count_name "$case_dir/state/grok.json" agent-practice-intake)" 1 'grok entries after first install'
assert_eq "$(count_name "$case_dir/state/grok.json" other-plugin)" 1 'foreign grok after first install'
assert_eq "$(jq -r '[.[] | select(.name=="other-market")] | length' "$case_dir/state/claude-market.json")" 1 \
	'foreign claude marketplace'
versions=$(version_dirs "$case_dir" | wc -l)
versions=${versions//[[:space:]]/}
assert_eq "$versions" 1 'version directories after first install'
stage=$(stage_of "$case_dir")
[[ -L $stage/current ]] && {
	t=$(readlink "$stage/current")
	rm -f -- "$stage/current"
	cp -a -- "$stage/$t" "$stage/current"
}
: >"$case_dir/state/log"
# Model a host that reports the same directory under a different spelling.
run_sh "$case_dir/." bash --host all
assert_status "$(cat "$case_dir/status")" 0 'second all install'
log_has "$case_dir" 'claude plugin marketplace update' || fail 'rerun did not update Claude'
log_lacks "$case_dir" 'claude plugin marketplace add'
log_lacks "$case_dir" 'claude plugin marketplace remove'
log_lacks "$case_dir" 'codex plugin marketplace add'
log_lacks "$case_dir" 'codex plugin marketplace remove'
assert_eq "$(count_name "$case_dir/state/grok.json" agent-practice-intake)" 1 'grok entries after rerun'
assert_eq "$(count_name "$case_dir/state/agy.json" agent-practice-intake)" 1 'agy entries after rerun'
assert_eq "$(count_name "$case_dir/state/agy.json" other-plugin)" 1 'foreign agy after rerun'
versions=$(version_dirs "$case_dir" | wc -l)
versions=${versions//[[:space:]]/}
assert_eq "$versions" 1 'version directories after rerun'
first_path=$(jq -r '.[] | select(.name=="agent-practice-intake-local") | .path' "$case_dir/state/claude-market.json")
[[ -f $first_path/BUILD ]] || fail 'registered Claude path has no BUILD marker'
grep -q '^repo=agent-practice-intake$' "$first_path/BUILD" || fail 'BUILD marker missing repo'

new_case new-path
seed_foreign "$case_dir"
run_sh "$case_dir" bash --host claude,codex,grok,agy
assert_status "$(cat "$case_dir/status")" 0 'install from the worktree'
old_path=$(jq -r '.[] | select(.name=="agent-practice-intake-local") | .path' "$case_dir/state/claude-market.json")
copy=$case_dir/checkout
copy_checkout "$copy"
jq '.version = "0.1.1"' "$root/plugin/.claude-plugin/plugin.json" >"$copy/plugin/.claude-plugin/plugin.json"
: >"$case_dir/state/log"
run_copy "$case_dir" "$copy" --host all
assert_status "$(cat "$case_dir/status")" 0 'reinstall from a new checkout'
new_path=$(jq -r '.[] | select(.name=="agent-practice-intake-local") | .path' "$case_dir/state/claude-market.json")
[[ $new_path != "$old_path" ]] || fail 'reinstall kept the old Claude path'
log_has "$case_dir" 'claude plugin marketplace remove' || fail 'reinstall did not replace Claude'
log_has "$case_dir" 'claude plugin marketplace add' || fail 'reinstall did not add the new Claude path'
log_has "$case_dir" 'codex plugin marketplace remove' || fail 'reinstall did not replace Codex'
assert_eq "$(count_name "$case_dir/state/grok.json" agent-practice-intake)" 1 'grok entries after path change'
grok_path=$(jq -r '.[] | select(.name=="agent-practice-intake") | .path' "$case_dir/state/grok.json")
[[ $grok_path == "$new_path/plugin" ]] || fail "grok path $grok_path does not follow $new_path"
[[ -d $old_path ]] || fail 'old staged version was removed while publishing the new one'
assert_eq "$(jq -r '.version' "$new_path/plugin/.claude-plugin/plugin.json")" 0.1.1 'staged version'
assert_eq "$(jq -r '[.[] | select(.name=="other-market")] | length' "$case_dir/state/claude-market.json")" 1 \
	'foreign marketplace after path change'

new_case dry-run
seed_foreign "$case_dir"
before=$(jq -c '.' "$case_dir/state/claude-market.json")
run_sh "$case_dir" bash --dry-run --host all
assert_status "$(cat "$case_dir/status")" 0 'dry-run'
grep -q 'dry-run: claude plugin marketplace add' "$case_dir/out" || fail 'dry-run omitted Claude'
grep -q 'dry-run: agy plugin validate --strict' "$case_dir/out" || fail 'dry-run omitted agy validate'
[[ ! -s $case_dir/state/log ]] || fail 'dry-run invoked a host CLI'
[[ ! -e $(stage_of "$case_dir") ]] || fail 'dry-run created a stage directory'
[[ ! -e $(lock_of "$case_dir") ]] || fail 'dry-run created the staging lock'
after=$(jq -c '.' "$case_dir/state/claude-market.json")
assert_eq "$after" "$before" 'dry-run changed Claude state'

new_case locale-hash
run_locale "$case_dir" C --host claude
assert_status "$(cat "$case_dir/status")" 0 'install under LC_ALL=C'
grep -F -x -q 'LC_ALL=C' "$case_dir/out" || fail 'C install did not report LC_ALL=C'
c_version=$(version_dirs "$case_dir")
run_locale "$case_dir" en_US.utf8 --host claude
assert_status "$(cat "$case_dir/status")" 0 'install under en_US.utf8'
grep -F -x -q 'LC_ALL=en_US.utf8' "$case_dir/out" || fail 'utf8 install did not report LC_ALL=en_US.utf8'
assert_eq "$(version_dirs "$case_dir")" "$c_version" 'locale changed the version id'

new_case unstaged-skill
copy=$case_dir/checkout
copy_checkout "$copy"
mkdir -p -- "$copy/.agents/skills/verify-app"
printf 'one\n' >"$copy/.agents/skills/verify-app/SKILL.md"
run_copy "$case_dir" "$copy" --host claude
assert_status "$(cat "$case_dir/status")" 0 'install ignores unstaged skill'
staged=$(version_dirs "$case_dir")
[[ -f $staged/.agents/plugins/marketplace.json ]] || fail 'staged marketplace missing'
[[ ! -e $staged/.agents/skills ]] || fail 'staged tree included .agents/skills'
printf 'two\n' >"$copy/.agents/skills/verify-app/SKILL.md"
run_copy "$case_dir" "$copy" --host claude
assert_status "$(cat "$case_dir/status")" 0 'skill edit install'
assert_eq "$(version_dirs "$case_dir")" "$staged" 'unstaged skill change published a new version'

new_case publish-collision
run_sh "$case_dir" bash --host claude
assert_status "$(cat "$case_dir/status")" 0 'install before collision'
published=$(version_dirs "$case_dir")
rm -f -- "$published/BUILD"
printf 'sentinel\n' >"$published/sentinel"
run_sh "$case_dir" bash --host claude
assert_status "$(cat "$case_dir/status")" 1 'publish onto an incomplete version'
grep -F -q 'cannot publish the staged plugin' "$case_dir/out" || fail 'collision did not report publish failure'
[[ -f $published/sentinel ]] || fail 'collision replaced the existing version directory'
[[ -z $(find "$published" -name '.work.*' -print) ]] || fail 'collision nested a work directory'
[[ -z $(find "$(stage_of "$case_dir")" -maxdepth 1 \( -name '.work.*' -o -name '.build.*' -o -name 'current.next.*' -o -name 'current.old.*' \) -print) ]] || fail 'collision left a temp path'

if [[ -n $real_agy ]]; then
	new_case agy-validate
	run_sh "$case_dir" bash --host claude
	assert_status "$(cat "$case_dir/status")" 0 'install before real agy validate'
	plugin=$(stage_of "$case_dir")/current/plugin
	run_captured "$case_dir" "$real_agy" plugin validate --strict "$plugin"
	assert_status "$status" 0 'agy plugin validate --strict'
else
	printf 'test_install: agy is not on PATH; skipped strict validation\n'
fi
