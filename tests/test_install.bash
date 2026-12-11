#!/usr/bin/env bash
# Behavioral checks for install.sh. Host CLIs are stubs. HOME and XDG state are disposable.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
real_agy=
just_bin=
dash_bin=
if found=$(command -v agy); then
	real_agy=$found
fi
if found=$(command -v dash); then
	dash_bin=$found
fi
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT

fail() {
	printf 'test_install: %s\n' "$*" >&2
	exit 1
}

# Prefer a real just binary. The mise shim fails when PATH is only the test tools.
if type -ap just >/dev/null; then
	while IFS= read -r candidate; do
		resolved=$(readlink -f -- "$candidate") || fail "cannot resolve $candidate"
		case $resolved in */mise) continue ;; esac
		just_bin=$candidate
		break
	done < <(type -ap just)
fi

tools=$tmp/tools
mkdir -p -- "$tools"
for cmd in sh bash dirname jq flock sha256sum find sort mktemp cp mv ln rm mkdir cat chmod awk grep sed env; do
	if [[ -x /usr/bin/$cmd ]]; then
		bin=/usr/bin/$cmd
	elif [[ -x /bin/$cmd ]]; then
		bin=/bin/$cmd
	else
		bin=$(command -v "$cmd") || fail "missing $cmd"
	fi
	ln -s -- "$bin" "$tools/$cmd"
done

assert_eq() {
	local got=$1 want=$2 label=$3
	if [[ $got != "$want" ]]; then
		fail "$label: got $(printf '%q' "$got") want $(printf '%q' "$want")"
	fi
}

assert_status() {
	local got=$1 want=$2 label=$3
	if [[ $got -ne $want ]]; then
		fail "$label: exit $got, want $want"
	fi
}

# make_stubs DIR: logging host CLIs whose state lives in DIR/state.
make_stubs() {
	local dir=$1 stubs=$1/stubs state=$1/state
	mkdir -p -- "$stubs" "$state" "$dir/home" "$dir/data"
	local quoted_state
	quoted_state=$(printf '%q' "$state")
	printf '[]\n' >"$state/claude-market.json"
	printf '[]\n' >"$state/claude-plugins.json"
	printf '[]\n' >"$state/codex-market.json"
	printf '[]\n' >"$state/codex-plugins.json"
	printf '[]\n' >"$state/grok.json"
	printf '[]\n' >"$state/agy.json"
	: >"$state/log"

	cat >"$stubs/claude" <<EOF
#!/usr/bin/env bash
set -euo pipefail
state=$quoted_state
{
	printf 'claude'
	printf ' %q' "\$@"
	printf '\\n'
} >>"\$state/log"
[[ \${1:-} == plugin ]] || exit 1
action=\${2:-}
shift 2
case \$action in
marketplace)
	sub=\${1:-}
	shift
	case \$sub in
	list)
		[[ \${1:-} == --json ]] || exit 1
		jq -c '.' "\$state/claude-market.json"
		;;
	add)
		path=\${1:-}
		[[ -n \$path && -d \$path ]] || exit 1
		jq --arg name agent-practice-intake-local --arg path "\$path" \\
			'map(select(.name != \$name)) + [{name:\$name, path:\$path}]' \\
			"\$state/claude-market.json" >"\$state/claude-market.tmp"
		mv -f -- "\$state/claude-market.tmp" "\$state/claude-market.json"
		;;
	remove | rm)
		jq --arg name "\${1:-}" 'map(select(.name != \$name))' \\
			"\$state/claude-market.json" >"\$state/claude-market.tmp"
		mv -f -- "\$state/claude-market.tmp" "\$state/claude-market.json"
		;;
	update)
		jq -e --arg name "\${1:-}" 'any(.[]; .name == \$name)' "\$state/claude-market.json" >/dev/null
		;;
	*) exit 1 ;;
	esac
	;;
install | i | update | uninstall | remove)
	id=
	verb=\$action
	while [[ \$# -gt 0 ]]; do
		case \$1 in
		--scope | -s)
			shift 2
			;;
		--scope=*)
			shift
			;;
		--yes | -y | --json | --keep-data)
			shift
			;;
		*)
			id=\$1
			shift
			;;
		esac
	done
	[[ -n \$id ]] || exit 1
	case \$verb in
	install | i)
		jq --arg id "\$id" 'map(select(.id != \$id)) + [{id:\$id}]' \\
			"\$state/claude-plugins.json" >"\$state/claude-plugins.tmp"
		mv -f -- "\$state/claude-plugins.tmp" "\$state/claude-plugins.json"
		;;
	update)
		jq -e --arg id "\$id" 'any(.[]; .id == \$id)' "\$state/claude-plugins.json" >/dev/null
		;;
	uninstall | remove)
		jq --arg id "\$id" 'map(select(.id != \$id))' \\
			"\$state/claude-plugins.json" >"\$state/claude-plugins.tmp"
		mv -f -- "\$state/claude-plugins.tmp" "\$state/claude-plugins.json"
		;;
	esac
	;;
list)
	[[ \${1:-} == --json ]] || exit 1
	jq -c '.' "\$state/claude-plugins.json"
	;;
*) exit 1 ;;
esac
EOF

	cat >"$stubs/codex" <<EOF
#!/usr/bin/env bash
set -euo pipefail
state=$quoted_state
{
	printf 'codex'
	printf ' %q' "\$@"
	printf '\\n'
} >>"\$state/log"
[[ \${1:-} == plugin ]] || exit 1
action=\${2:-}
shift 2
case \$action in
marketplace)
	sub=\${1:-}
	shift
	case \$sub in
	list)
		[[ \${1:-} == --json ]] || exit 1
		jq -c '{marketplaces: .}' "\$state/codex-market.json"
		;;
	add)
		path=\${1:-}
		[[ -n \$path && -d \$path ]] || exit 1
		jq --arg name agent-practice-intake-local --arg root "\$path" \\
			'map(select(.name != \$name)) + [{name:\$name, root:\$root}]' \\
			"\$state/codex-market.json" >"\$state/codex-market.tmp"
		mv -f -- "\$state/codex-market.tmp" "\$state/codex-market.json"
		;;
	remove)
		jq --arg name "\${1:-}" 'map(select(.name != \$name))' \\
			"\$state/codex-market.json" >"\$state/codex-market.tmp"
		mv -f -- "\$state/codex-market.tmp" "\$state/codex-market.json"
		;;
	*) exit 1 ;;
	esac
	;;
add)
	id=\${1:-}
	[[ -n \$id ]] || exit 1
	name=\${id%%@*}
	market=\${id#*@}
	jq --arg id "\$id" --arg name "\$name" --arg market "\$market" \\
		'map(select(.pluginId != \$id)) + [{name:\$name, pluginId:\$id, marketplaceName:\$market, installed:true}]' \\
		"\$state/codex-plugins.json" >"\$state/codex-plugins.tmp"
	mv -f -- "\$state/codex-plugins.tmp" "\$state/codex-plugins.json"
	;;
remove)
	id=\${1:-}
	jq --arg id "\$id" 'map(select(.pluginId != \$id))' \\
		"\$state/codex-plugins.json" >"\$state/codex-plugins.tmp"
	mv -f -- "\$state/codex-plugins.tmp" "\$state/codex-plugins.json"
	;;
list)
	[[ \${1:-} == --json ]] || exit 1
	jq -c '{installed: .}' "\$state/codex-plugins.json"
	;;
*) exit 1 ;;
esac
EOF

	cat >"$stubs/grok" <<EOF
#!/usr/bin/env bash
set -euo pipefail
state=$quoted_state
{
	printf 'grok'
	printf ' %q' "\$@"
	printf '\\n'
} >>"\$state/log"
[[ \${1:-} == plugin ]] || exit 1
action=\${2:-}
shift 2
case \$action in
list)
	[[ \${1:-} == --json ]] || exit 1
	jq -c '.' "\$state/grok.json"
	;;
uninstall)
	name=
	confirm=0
	for arg in "\$@"; do
		case \$arg in
		--confirm) confirm=1 ;;
		--keep-data) ;;
		*) name=\$arg ;;
		esac
	done
	[[ \$confirm -eq 1 && -n \$name ]] || exit 1
	jq --arg name "\$name" '
		(map(.name == \$name) | index(true)) as \$i
		| if \$i == null then . else del(.[\$i]) end
	' "\$state/grok.json" >"\$state/grok.tmp"
	mv -f -- "\$state/grok.tmp" "\$state/grok.json"
	;;
install)
	source=
	trust=0
	for arg in "\$@"; do
		case \$arg in
		--trust) trust=1 ;;
		--*) ;;
		*) source=\$arg ;;
		esac
	done
	[[ \$trust -eq 1 && -d \$source ]] || exit 1
	plugin_name=\$(jq -r '.name' "\$source/.claude-plugin/plugin.json")
	[[ -n \$plugin_name && \$plugin_name != null ]] || exit 1
	jq --arg name "\$plugin_name" --arg path "\$source" \\
		'. + [{name:\$name, path:\$path, repo_key:("plugin-" + (\$path | gsub("[^a-zA-Z0-9]"; "")))}]' \\
		"\$state/grok.json" >"\$state/grok.tmp"
	mv -f -- "\$state/grok.tmp" "\$state/grok.json"
	;;
*) exit 1 ;;
esac
EOF

	cat >"$stubs/agy" <<EOF
#!/usr/bin/env bash
set -euo pipefail
state=$quoted_state
{
	printf 'agy'
	printf ' %q' "\$@"
	printf '\\n'
} >>"\$state/log"
[[ \${1:-} == plugin ]] || exit 1
action=\${2:-}
shift 2
case \$action in
validate)
	strict=0
	target=
	for arg in "\$@"; do
		case \$arg in
		--strict) strict=1 ;;
		--json) ;;
		*) target=\$arg ;;
		esac
	done
	[[ \$strict -eq 1 && -f \$target/.antigravity-plugin/plugin.json ]] || exit 1
	;;
list)
	[[ \${1:-} == --json ]] || exit 1
	jq -c '.' "\$state/agy.json"
	;;
install)
	target=\${1:-}
	[[ -d \$target ]] || exit 1
	plugin_name=\$(jq -r '.name' "\$target/.antigravity-plugin/plugin.json")
	[[ -n \$plugin_name && \$plugin_name != null ]] || exit 1
	jq --arg name "\$plugin_name" --arg path "\$target" \\
		'map(select(.name != \$name)) + [{name:\$name, path:\$path}]' \\
		"\$state/agy.json" >"\$state/agy.tmp"
	mv -f -- "\$state/agy.tmp" "\$state/agy.json"
	;;
uninstall)
	name=\${1:-}
	[[ -n \$name ]] || exit 1
	jq --arg name "\$name" 'map(select(.name != \$name))' \\
		"\$state/agy.json" >"\$state/agy.tmp"
	mv -f -- "\$state/agy.tmp" "\$state/agy.json"
	;;
*) exit 1 ;;
esac
EOF
	chmod +x "$stubs"/*
}

# run_sh DIR SHELL [ARGS...]: run install.sh and store the combined output.
# SHELL is a command name such as bash, sh, or dash.
run_sh() {
	local dir=$1 shell=$2
	shift 2
	local path=$dir/stubs:$tools
	set +e
	HOME="$dir/home" XDG_DATA_HOME="$dir/data" PATH="$path" \
		"$shell" "$root/install.sh" "$@" >"$dir/out" 2>&1
	status=$?
	set -e
	printf '%s\n' "$status" >"$dir/status"
}

run_copy() {
	local dir=$1 copy=$2
	shift 2
	local path=$dir/stubs:$tools
	set +e
	HOME="$dir/home" XDG_DATA_HOME="$dir/data" PATH="$path" \
		bash "$copy/install.sh" "$@" >"$dir/out" 2>&1
	status=$?
	set -e
	printf '%s\n' "$status" >"$dir/status"
}

run_locale() {
	local dir=$1 locale=$2
	shift 2
	local path=$dir/stubs:$tools
	set +e
	HOME="$dir/home" XDG_DATA_HOME="$dir/data" PATH="$path" LC_ALL="$locale" \
		bash "$root/install.sh" "$@" >"$dir/out" 2>&1
	status=$?
	set -e
	printf '%s\n' "$status" >"$dir/status"
}

new_case() {
	local name=$1
	case_dir=$tmp/$name
	rm -rf -- "$case_dir"
	make_stubs "$case_dir"
}

seed_foreign() {
	local dir=$1
	jq -n '[{name:"other-market", path:"/opt/other"}]' >"$dir/state/claude-market.json"
	jq -n '[{name:"other-plugin", pluginId:"other-plugin@other", marketplaceName:"other", installed:true}]' \
		>"$dir/state/codex-plugins.json"
	jq -n '[{name:"other-plugin", path:"/opt/other", repo_key:"plugin-other"}]' >"$dir/state/grok.json"
	jq -n '[{name:"other-plugin", path:"/opt/other"}]' >"$dir/state/agy.json"
	mkdir -p -- "$dir/data/agent-practices/other-repo"
	printf 'keep\n' >"$dir/data/agent-practices/other-repo/keep.txt"
	printf 'keep\n' >"$dir/data/keep.txt"
}

seed_grok_duplicates() {
	local dir=$1
	jq -n '[
		{name:"agent-practice-intake", path:"/old/a", repo_key:"plugin-aaa"},
		{name:"agent-practice-intake", path:"/old/b", repo_key:"plugin-bbb"},
		{name:"other-plugin", path:"/opt/other", repo_key:"plugin-other"}
	]' >"$dir/state/grok.json"
}

stage_of() {
	local dir=$1
	printf '%s\n' "$dir/data/agent-practices/agent-practice-intake"
}

lock_of() {
	local dir=$1
	printf '%s\n' "$dir/data/agent-practices/agent-practice-intake.lock"
}

version_dirs() {
	local dir=$1
	find "$(stage_of "$dir")/versions" -mindepth 1 -maxdepth 1 -type d
}

count_name() {
	local file=$1 name=$2
	jq -r --arg name "$name" '[.[] | select(.name == $name)] | length' "$file"
}

log_has() {
	local dir=$1 pattern=$2
	grep -F -q -e "$pattern" "$dir/state/log"
}

log_lacks() {
	local dir=$1 pattern=$2
	if grep -F -q -e "$pattern" "$dir/state/log"; then
		fail "$dir log contains $pattern"
	fi
}

copy_checkout() {
	local dest=$1
	mkdir -p -- "$dest/.claude-plugin" "$dest/.agents/plugins"
	cp -a -- "$root/install.sh" "$dest/install.sh"
	chmod +x "$dest/install.sh"
	cp -a -- "$root/.claude-plugin/marketplace.json" "$dest/.claude-plugin/marketplace.json"
	cp -a -- "$root/.agents/plugins/marketplace.json" "$dest/.agents/plugins/marketplace.json"
	cp -a -- "$root/plugin" "$dest/plugin"
}

[[ -x $root/install.sh ]] || fail 'install.sh is not executable'

new_case help
run_sh "$case_dir" bash --help
assert_status "$(cat "$case_dir/status")" 0 'help'
grep -q -- '--host' "$case_dir/out" || fail 'help text omits --host'
[[ ! -e $(stage_of "$case_dir") ]] || fail 'help created a stage directory'

if [[ -n $dash_bin ]]; then
	new_case dash-help
	run_sh "$case_dir" "$dash_bin" --help
	assert_status "$(cat "$case_dir/status")" 0 'dash help'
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
# Stubs exist but are not on PATH.
set +e
HOME="$case_dir/home" XDG_DATA_HOME="$case_dir/data" PATH="$tools" \
	bash "$root/install.sh" --host auto >"$case_dir/out" 2>&1
status=$?
set -e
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
set +e
env -u HOME XDG_DATA_HOME="$case_dir/data" PATH="$case_dir/stubs:$tools" \
	bash "$root/install.sh" --host none >"$case_dir/out" 2>&1
status=$?
set -e
assert_status "$status" 1 'unset HOME'

new_case empty-xdg
run_sh "$case_dir" bash --host claude
# run_sh sets XDG_DATA_HOME. Repeat with an empty value.
rm -rf -- "$case_dir/data" "$case_dir/home/.local"
set +e
HOME="$case_dir/home" XDG_DATA_HOME='' PATH="$case_dir/stubs:$tools" \
	bash "$root/install.sh" --host claude >"$case_dir/out" 2>&1
status=$?
set -e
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
[[ -L $stage/current ]] || fail 'current is not a symlink'
cmp -s "$root/plugin/.claude-plugin/plugin.json" "$stage/current/plugin/.claude-plugin/plugin.json" ||
	fail 'staged manifest differs'

new_case spaced-xdg
rm -rf -- "$case_dir"
mkdir -p -- "$tmp/space dir"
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
versions=$(find "$(stage_of "$case_dir")/versions" -mindepth 1 -maxdepth 1 -type d | wc -l)
versions=${versions//[[:space:]]/}
assert_eq "$versions" 1 'version directories after first install'
: >"$case_dir/state/log"
run_sh "$case_dir" bash --host all
assert_status "$(cat "$case_dir/status")" 0 'second all install'
log_has "$case_dir" 'claude plugin marketplace update' || fail 'rerun did not update Claude'
log_lacks "$case_dir" 'claude plugin marketplace add'
log_lacks "$case_dir" 'claude plugin marketplace remove'
log_lacks "$case_dir" 'codex plugin marketplace add'
log_lacks "$case_dir" 'codex plugin marketplace remove'
assert_eq "$(count_name "$case_dir/state/grok.json" agent-practice-intake)" 1 'grok entries after rerun'
assert_eq "$(count_name "$case_dir/state/agy.json" agent-practice-intake)" 1 'agy entries after rerun'
assert_eq "$(count_name "$case_dir/state/agy.json" other-plugin)" 1 'foreign agy after rerun'
versions=$(find "$(stage_of "$case_dir")/versions" -mindepth 1 -maxdepth 1 -type d | wc -l)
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

new_case locale-hash
run_locale "$case_dir" C --host claude
assert_status "$(cat "$case_dir/status")" 0 'install under LC_ALL=C'
c_version=$(version_dirs "$case_dir")
run_locale "$case_dir" en_US.utf8 --host claude
assert_status "$(cat "$case_dir/status")" 0 'install under en_US.utf8'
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
[[ -z $(find "$(stage_of "$case_dir")" -maxdepth 1 \( -name '.work.*' -o -name '.build.*' -o -name 'current.next.*' \) -print) ]] || fail 'collision left a temp path'

new_case posix-lock
mkdir -p -- "$case_dir/data/agent-practices/agent-practice-intake.lock"
set +e
HOME="$case_dir/home" XDG_DATA_HOME="$case_dir/data" PATH="$case_dir/stubs:$tools" \
	"$tools/bash" --posix "$root/install.sh" --host claude >"$case_dir/out" 2>&1
status=$?
set -e
printf '%s\n' "$status" >"$case_dir/status"
assert_status "$status" 1 'posix lock open failure'
grep -F -q 'cannot open the staging lock' "$case_dir/out" || fail 'posix mode exited before the lock error'
[[ ! -e $(stage_of "$case_dir") ]] || fail 'posix lock failure created the stage directory'

new_case posixly-correct
mkdir -p -- "$case_dir/data/agent-practices/agent-practice-intake.lock"
set +e
HOME="$case_dir/home" XDG_DATA_HOME="$case_dir/data" PATH="$case_dir/stubs:$tools" \
	POSIXLY_CORRECT=y /usr/bin/timeout 5 "$tools/bash" "$root/install.sh" --host claude \
	>"$case_dir/out" 2>&1
status=$?
set -e
printf '%s\n' "$status" >"$case_dir/status"
[[ $status -ne 124 ]] || fail 'POSIXLY_CORRECT re-exec did not finish'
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

if [[ -n $real_agy ]]; then
	new_case agy-validate
	run_sh "$case_dir" bash --host claude
	assert_status "$(cat "$case_dir/status")" 0 'install before real agy validate'
	plugin=$(stage_of "$case_dir")/current/plugin
	set +e
	"$real_agy" plugin validate --strict "$plugin" >"$case_dir/agy-out" 2>&1
	status=$?
	set -e
	assert_status "$status" 0 'agy plugin validate --strict'
else
	fail 'agy is not on PATH, so strict validation could not run'
fi

if [[ -n $just_bin ]]; then
	new_case just-delegate
	set +e
	HOME="$case_dir/home" XDG_DATA_HOME="$case_dir/data" PATH="$case_dir/stubs:$tools:$(dirname "$just_bin")" \
		"$just_bin" --justfile "$root/justfile" install --host none >"$case_dir/out" 2>&1
	status=$?
	set -e
	assert_status "$status" 0 'just install --host none'
	grep -q 'skipped' "$case_dir/out" || fail 'just install did not run ./install.sh'
	[[ ! -e $(stage_of "$case_dir") ]] || fail 'just install --host none created a stage directory'
	[[ ! -e $(lock_of "$case_dir") ]] || fail 'just install --host none created the staging lock'
fi

printf 'test_install: passed\n'
