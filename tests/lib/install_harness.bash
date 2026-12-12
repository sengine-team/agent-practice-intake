#!/usr/bin/env bash
# shellcheck shell=bash
# shellcheck disable=SC2034 # real_agy, dash_bin, just_bin, and tools are read by the case files.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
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

if type -ap just >/dev/null; then
	while IFS= read -r candidate; do
		resolved=$(readlink -f -- "$candidate") || fail "cannot resolve $candidate"
		case $resolved in */mise) continue ;; esac # mise shim fails when PATH is only test tools
		just_bin=$candidate
		break
	done < <(type -ap just)
fi

put_tool() {
	local bin=$2; case $bin in /*) ;; *) bin=$(cd -- "$(dirname -- "$bin")" && pwd -P)/${bin##*/} ;; esac
	printf '#!/bin/sh\nexec %q "$@"\n' "$bin" >"$tools/$1"; chmod +x -- "$tools/$1"
}
tools=$tmp/tools
mkdir -p -- "$tools"
for cmd in sh bash dirname jq find sort mktemp cp mv ln rm mkdir cat chmod awk grep sed env sleep; do
	bin=; [[ -x /usr/bin/$cmd ]] && bin=/usr/bin/$cmd
	[[ -n $bin ]] || { [[ -x /bin/$cmd ]] && bin=/bin/$cmd; }
	[[ -n $bin ]] || bin=$(command -v "$cmd") || fail "missing $cmd"
	put_tool "$cmd" "$bin"
done
bin=$(command -v sha256sum || command -v shasum) || fail 'missing sha256sum or shasum'
put_tool "${bin##*/}" "$bin"
if bin=$(command -v flock); then put_tool flock "$bin"; fi
[[ $(head -n 1 -- "$tools/cat") == '#!/bin/sh' ]] || fail 'isolated tools are not wrappers'

assert_eq() {
	local got=$1 want=$2 label=$3
	if [[ $got != "$want" ]]; then
		fail "$label: got $(printf '%q' "$got") want $(printf '%q' "$want")"
	fi
}

assert_status() {
	local got=$1 want=$2 label=$3
	[[ $got -eq $want ]] || { cat -- "$case_dir/out" >&2 || :; fail "$label: exit $got, want $want"; }
}

write_prelude() {
	local quoted_state=$1
	cat <<EOF
#!/usr/bin/env bash
set -euo pipefail
state=$quoted_state
log_call() { { printf '%s' "\$1"; printf ' %q' "\${@:2}"; printf '\\n'; } >>"\$state/log"; }
jq_save() { local file=\$1; shift; jq "\$@" "\$file" >"\$file.tmp" && mv -f -- "\$file.tmp" "\$file"; }
EOF
}

make_stubs() {
	local dir=$1 stubs=$1/stubs state=$1/state
	mkdir -p -- "$stubs" "$state" "$dir/home" "$dir/data"
	local quoted_state name
	quoted_state=$(printf '%q' "$state")
	for name in claude-market claude-plugins codex-market codex-plugins grok agy; do
		printf '[]\n' >"$state/$name.json"
	done
	: >"$state/log"

	{
		write_prelude "$quoted_state"
		cat <<'EOF'
log_call claude "$@"
[[ ${1:-} == plugin ]] || exit 1
action=${2:-}
shift 2
case $action in
marketplace)
	sub=${1:-}
	shift
	case $sub in
	list)
		[[ ${1:-} == --json ]] || exit 1
		jq -c '.' "$state/claude-market.json"
		;;
	add)
		path=${1:-}
		[[ -n $path && -d $path ]] || exit 1
		jq_save "$state/claude-market.json" --arg name agent-practice-intake-local --arg path "$path" \
			'map(select(.name != $name)) + [{name:$name, path:$path}]'
		;;
	remove | rm)
		jq_save "$state/claude-market.json" --arg name "${1:-}" 'map(select(.name != $name))'
		;;
	update)
		jq -e --arg name "${1:-}" 'any(.[]; .name == $name)' "$state/claude-market.json" >/dev/null
		;;
	*) exit 1 ;;
	esac
	;;
install | i | update | uninstall | remove)
	id=
	verb=$action
	while [[ $# -gt 0 ]]; do
		case $1 in
		--scope | -s) shift 2 ;;
		--scope=*) shift ;;
		--yes | -y | --json | --keep-data) shift ;;
		*) id=$1; shift ;;
		esac
	done
	[[ -n $id ]] || exit 1
	case $verb in
	install | i)
		jq_save "$state/claude-plugins.json" --arg id "$id" 'map(select(.id != $id)) + [{id:$id}]'
		;;
	update)
		jq -e --arg id "$id" 'any(.[]; .id == $id)' "$state/claude-plugins.json" >/dev/null
		;;
	uninstall | remove)
		jq_save "$state/claude-plugins.json" --arg id "$id" 'map(select(.id != $id))'
		;;
	esac
	;;
list)
	[[ ${1:-} == --json ]] || exit 1
	jq -c '.' "$state/claude-plugins.json"
	;;
*) exit 1 ;;
esac
EOF
	} >"$stubs/claude"

	{
		write_prelude "$quoted_state"
		cat <<'EOF'
log_call codex "$@"
[[ ${1:-} == plugin ]] || exit 1
action=${2:-}
shift 2
case $action in
marketplace)
	sub=${1:-}
	shift
	case $sub in
	list)
		[[ ${1:-} == --json ]] || exit 1
		jq -c '{marketplaces: .}' "$state/codex-market.json"
		;;
	add)
		path=${1:-}
		[[ -n $path && -d $path ]] || exit 1
		jq_save "$state/codex-market.json" --arg name agent-practice-intake-local --arg root "$path" \
			'map(select(.name != $name)) + [{name:$name, root:$root}]'
		;;
	remove)
		jq_save "$state/codex-market.json" --arg name "${1:-}" 'map(select(.name != $name))'
		;;
	*) exit 1 ;;
	esac
	;;
add)
	id=${1:-}
	[[ -n $id ]] || exit 1
	name=${id%%@*}
	market=${id#*@}
	jq_save "$state/codex-plugins.json" --arg id "$id" --arg name "$name" --arg market "$market" \
		'map(select(.pluginId != $id)) + [{name:$name, pluginId:$id, marketplaceName:$market, installed:true}]'
	;;
remove)
	id=${1:-}
	jq_save "$state/codex-plugins.json" --arg id "$id" 'map(select(.pluginId != $id))'
	;;
list)
	[[ ${1:-} == --json ]] || exit 1
	jq -c '{installed: .}' "$state/codex-plugins.json"
	;;
*) exit 1 ;;
esac
EOF
	} >"$stubs/codex"

	{
		write_prelude "$quoted_state"
		cat <<'EOF'
log_call grok "$@"
[[ ${1:-} == plugin ]] || exit 1
action=${2:-}
shift 2
case $action in
list)
	[[ ${1:-} == --json ]] || exit 1
	jq -c '.' "$state/grok.json"
	;;
uninstall)
	name=
	confirm=0
	for arg in "$@"; do
		case $arg in
		--confirm) confirm=1 ;;
		--keep-data) ;;
		*) name=$arg ;;
		esac
	done
	[[ $confirm -eq 1 && -n $name ]] || exit 1
	jq_save "$state/grok.json" --arg name "$name" '
		(map(.name == $name) | index(true)) as $i
		| if $i == null then . else del(.[$i]) end
	'
	;;
install)
	source=
	trust=0
	for arg in "$@"; do
		case $arg in
		--trust) trust=1 ;;
		--*) ;;
		*) source=$arg ;;
		esac
	done
	[[ $trust -eq 1 && -d $source ]] || exit 1
	plugin_name=$(jq -r '.name' "$source/.claude-plugin/plugin.json")
	[[ -n $plugin_name && $plugin_name != null ]] || exit 1
	jq_save "$state/grok.json" --arg name "$plugin_name" --arg path "$source" \
		'. + [{name:$name, path:$path, repo_key:("plugin-" + ($path | gsub("[^a-zA-Z0-9]"; "")))}]'
	;;
*) exit 1 ;;
esac
EOF
	} >"$stubs/grok"

	{
		write_prelude "$quoted_state"
		cat <<'EOF'
log_call agy "$@"
[[ ${1:-} == plugin ]] || exit 1
action=${2:-}
shift 2
case $action in
validate)
	strict=0
	target=
	for arg in "$@"; do
		case $arg in
		--strict) strict=1 ;;
		--json) ;;
		*) target=$arg ;;
		esac
	done
	[[ $strict -eq 1 && -f $target/.antigravity-plugin/plugin.json ]] || exit 1
	;;
list)
	[[ ${1:-} == --json ]] || exit 1
	jq -c '.' "$state/agy.json"
	;;
install)
	target=${1:-}
	[[ -d $target ]] || exit 1
	plugin_name=$(jq -r '.name' "$target/.antigravity-plugin/plugin.json")
	[[ -n $plugin_name && $plugin_name != null ]] || exit 1
	jq_save "$state/agy.json" --arg name "$plugin_name" --arg path "$target" \
		'map(select(.name != $name)) + [{name:$name, path:$path}]'
	;;
uninstall)
	name=${1:-}
	[[ -n $name ]] || exit 1
	jq_save "$state/agy.json" --arg name "$name" 'map(select(.name != $name))'
	;;
*) exit 1 ;;
esac
EOF
	} >"$stubs/agy"
	chmod +x "$stubs"/*
}

run_captured() {
	local dir=$1
	shift
	if "$@" >"$dir/out" 2>&1; then
		status=0
	else
		status=$?
	fi
	printf '%s\n' "$status" >"$dir/status"
}

run_sh() {
	local dir=$1 shell=$2
	shift 2
	HOME="$dir/home" XDG_DATA_HOME="$dir/data" PATH="$dir/stubs:$tools" \
		run_captured "$dir" "$shell" "$root/install.sh" "$@"
}

run_copy() {
	local dir=$1 copy=$2
	shift 2
	HOME="$dir/home" XDG_DATA_HOME="$dir/data" PATH="$dir/stubs:$tools" \
		run_captured "$dir" bash "$copy/install.sh" "$@"
}

run_locale() {
	local dir=$1 locale=$2
	shift 2
	HOME="$dir/home" XDG_DATA_HOME="$dir/data" PATH="$dir/stubs:$tools" LC_ALL="$locale" \
		run_captured "$dir" bash "$root/install.sh" "$@"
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
