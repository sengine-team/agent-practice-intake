#!/usr/bin/env bash
# Install Agent Practice Intake for Claude Code, Codex, Grok, and Antigravity.
#
# Usage:
#   ./install.sh [--host auto|all|claude|codex|grok|agy|none|<csv>] [--dry-run] [--uninstall]
#
# set is the first command so the Bash header check sees strict options before
# any other command. Dash accepts that line, then re-execs bash. Bash started
# as sh is already in POSIX mode, and a failed redirection there exits before
# || can report it, so that process re-execs bash on the next line. Unset
# POSIXLY_CORRECT first, or the new bash is forced back into POSIX mode.
# shellcheck shell=bash
set -euo pipefail
if [ -z "${BASH_VERSION-}" ]; then
	exec bash "$0" "$@"
fi
if shopt -qo posix; then
	unset -v POSIXLY_CORRECT
	exec bash "$0" "$@"
fi
shopt -s inherit_errexit

PLUGIN=agent-practice-intake
MARKETPLACE=agent-practice-intake-local
PLUGIN_ID=$PLUGIN@$MARKETPLACE
readonly PLUGIN MARKETPLACE PLUGIN_ID

dry_run=0
do_uninstall=0
mode=
version_dir=
stage_root=
root=
work_dir=
build_tmp=
current_tmp=

usage() {
	cat <<'EOF'
Usage: ./install.sh [--host auto|all|claude|codex|grok|agy|none|<csv>] [--dry-run] [--uninstall]

  --host auto       Install for each of claude, codex, grok, and agy that is on PATH (default).
  --host all        Require all four host CLIs.
  --host <csv>      Install for those hosts. Repeat --host or separate names with commas.
  --host none       Skip host registration.
  --dry-run         Print the plan and do not change XDG state or host registrations.
  --uninstall       Remove this plugin's registrations for the selected hosts.
  -h, --help        Show this help.

Exit codes: 0 success, 1 a step failed or a required host is missing, 2 bad arguments.
A positional claude, codex, grok, or agy argument is a deprecated alias for --host.
EOF
}

die() {
	printf 'install.sh: %s\n' "$*" >&2
	exit 1
}

# cleanup_temps: drop this process's stage temps and keep the incoming status.
cleanup_temps() {
	local rc=$?
	local path
	trap - EXIT INT TERM
	for path in "$work_dir" "$build_tmp" "$current_tmp"; do
		if [[ -z $path || ! -e $path ]]; then
			continue
		fi
		if ! rm -rf -- "$path"; then
			printf 'install.sh: cleanup failed: %s\n' "$path" >&2
			if [[ $rc -eq 0 ]]; then
				rc=1
			fi
		fi
	done
	exit "$rc"
}

usage_err() {
	printf 'install.sh: %s\n' "$*" >&2
	usage >&2
	exit 2
}

host_label() {
	case $1 in
	claude) printf 'Claude Code' ;;
	codex) printf 'Codex' ;;
	grok) printf 'Grok' ;;
	agy) printf 'Antigravity (agy)' ;;
	*) printf '%s' "$1" ;;
	esac
}

have() {
	command -v "$1" >/dev/null 2>&1
}

need_tool() {
	have "$1" || die "$1 is required"
}

# add_host_token TOKEN: record one host or a mode keyword.
add_host_token() {
	local token=$1
	case $token in
	auto | all | none)
		if [[ -n $mode && $mode != "$token" ]]; then
			usage_err "cannot combine --host $mode with --host $token"
		fi
		if [[ ${#picked[@]} -gt 0 ]]; then
			usage_err "cannot combine --host $token with a host name"
		fi
		mode=$token
		;;
	claude | codex | grok | agy)
		if [[ $mode == auto || $mode == all || $mode == none ]]; then
			usage_err "cannot combine --host $mode with --host $token"
		fi
		mode=list
		local existing
		for existing in "${picked[@]+"${picked[@]}"}"; do
			if [[ $existing == "$token" ]]; then
				return 0
			fi
		done
		picked+=("$token")
		;;
	*)
		usage_err "unknown host: $token"
		;;
	esac
}

add_host_spec() {
	local spec=$1 part
	local -a parts=()
	IFS=',' read -r -a parts <<<"$spec"
	if [[ ${#parts[@]} -eq 0 ]]; then
		usage_err '--host needs a value'
	fi
	for part in "${parts[@]}"; do
		part=${part#"${part%%[![:space:]]*}"}
		part=${part%"${part##*[![:space:]]}"}
		if [[ -z $part ]]; then
			usage_err 'empty --host value'
		fi
		add_host_token "$part"
	done
}

parse_args() {
	local -a positional=()
	local -a host_args=()
	while [[ $# -gt 0 ]]; do
		case $1 in
		--host)
			if [[ $# -lt 2 ]]; then
				usage_err '--host needs a value'
			fi
			host_args+=("$2")
			shift 2
			;;
		--host=*)
			host_args+=("${1#--host=}")
			shift
			;;
		--dry-run)
			dry_run=1
			shift
			;;
		--uninstall)
			do_uninstall=1
			shift
			;;
		-h | --help)
			usage
			exit 0
			;;
		--)
			shift
			positional+=("$@")
			break
			;;
		-*)
			usage_err "unknown option: $1"
			;;
		*)
			positional+=("$1")
			shift
			;;
		esac
	done

	local arg
	for arg in "${host_args[@]+"${host_args[@]}"}"; do
		add_host_spec "$arg"
	done
	if [[ ${#positional[@]} -gt 1 ]]; then
		usage_err 'pass one positional host, or use --host'
	fi
	if [[ ${#positional[@]} -eq 1 ]]; then
		if [[ -n $mode || ${#picked[@]} -gt 0 ]]; then
			usage_err 'use either --host or one positional host'
		fi
		case ${positional[0]} in
		claude | codex | grok | agy)
			printf 'install.sh: positional host %s is deprecated; use --host %s\n' \
				"${positional[0]}" "${positional[0]}" >&2
			add_host_token "${positional[0]}"
			;;
		*)
			usage_err "unknown argument: ${positional[0]}"
			;;
		esac
	fi
	if [[ -z $mode ]]; then
		mode=auto
	fi
}

resolve_root() {
	local script
	script=${BASH_SOURCE[0]}
	root=$(CDPATH='' cd -P "$(dirname "$script")" && pwd) || die 'cannot find the checkout'
}

require_checkout() {
	[[ -f $root/plugin/.claude-plugin/plugin.json ]] || die 'missing plugin/.claude-plugin/plugin.json'
	[[ -f $root/plugin/.codex-plugin/plugin.json ]] || die 'missing plugin/.codex-plugin/plugin.json'
	[[ -f $root/plugin/.antigravity-plugin/plugin.json ]] || die 'missing plugin/.antigravity-plugin/plugin.json'
	[[ -f $root/.claude-plugin/marketplace.json ]] || die 'missing .claude-plugin/marketplace.json'
	[[ -f $root/.agents/plugins/marketplace.json ]] || die 'missing .agents/plugins/marketplace.json'
}

resolve_data_root() {
	if [[ -z ${HOME:-} ]]; then
		die 'HOME is not set'
	fi
	local data
	data=${XDG_DATA_HOME:-$HOME/.local/share}
	if [[ -z $data ]]; then
		die 'XDG_DATA_HOME is empty'
	fi
	stage_root=$data/agent-practices/agent-practice-intake
}

# fill_selected: set selected[] from mode. Missing required hosts fail before any write.
fill_selected() {
	selected=()
	local host
	case $mode in
	auto)
		for host in claude codex grok agy; do
			if have "$host"; then
				selected+=("$host")
			else
				printf 'Skipped %s: %s is not on PATH.\n' "$(host_label "$host")" "$host"
			fi
		done
		if [[ ${#selected[@]} -eq 0 ]]; then
			if [[ $do_uninstall -eq 1 ]]; then
				printf 'No host CLI is on PATH. Nothing to uninstall.\n'
				exit 0
			fi
			die 'no host CLI is on PATH. Install claude, codex, grok, or agy, or pass --host none.'
		fi
		;;
	all)
		local -a missing=()
		for host in claude codex grok agy; do
			if have "$host"; then
				selected+=("$host")
			else
				missing+=("$host")
			fi
		done
		if [[ ${#missing[@]} -gt 0 ]]; then
			die "--host all needs these CLIs on PATH: ${missing[*]}"
		fi
		;;
	none)
		if [[ $do_uninstall -eq 1 ]]; then
			printf 'Host registration skipped (--host none). Nothing to uninstall.\n'
		else
			printf 'Host registration skipped (--host none).\n'
		fi
		exit 0
		;;
	list)
		for host in "${picked[@]}"; do
			if ! have "$host"; then
				die "--host $host needs $host on PATH"
			fi
			selected+=("$host")
		done
		;;
	*)
		usage_err "unknown host mode: $mode"
		;;
	esac
}

host_is_selected() {
	local host=$1 chosen
	for chosen in "${selected[@]}"; do
		if [[ $chosen == "$host" ]]; then
			return 0
		fi
	done
	return 1
}

# remove_stage_after: 0 when a host still on PATH was not selected.
remove_stage_after=0
plan_stage_removal() {
	remove_stage_after=1
	local host
	for host in claude codex grok agy; do
		if ! host_is_selected "$host" && have "$host"; then
			remove_stage_after=0
		fi
	done
}

print_plan() {
	local host
	if [[ $do_uninstall -eq 0 ]]; then
		printf 'dry-run: stage %s\n' "$stage_root/versions/<content-hash>"
	fi
	for host in "${selected[@]}"; do
		case $host in
		claude)
			if [[ $do_uninstall -eq 1 ]]; then
				printf 'dry-run: claude plugin uninstall --scope user %s\n' "$PLUGIN_ID"
				printf 'dry-run: claude plugin marketplace remove %s\n' "$MARKETPLACE"
			else
				printf 'dry-run: claude plugin marketplace add %s --scope user\n' "$stage_root/versions/<content-hash>"
				printf 'dry-run: claude plugin install --scope user %s\n' "$PLUGIN_ID"
			fi
			;;
		codex)
			if [[ $do_uninstall -eq 1 ]]; then
				printf 'dry-run: codex plugin remove %s\n' "$PLUGIN_ID"
				printf 'dry-run: codex plugin marketplace remove %s\n' "$MARKETPLACE"
			else
				printf 'dry-run: codex plugin marketplace add %s\n' "$stage_root/versions/<content-hash>"
				printf 'dry-run: codex plugin add %s\n' "$PLUGIN_ID"
			fi
			;;
		grok)
			if [[ $do_uninstall -eq 1 ]]; then
				printf 'dry-run: grok plugin uninstall --confirm %s\n' "$PLUGIN"
			else
				printf 'dry-run: grok plugin uninstall --confirm %s\n' "$PLUGIN"
				printf 'dry-run: grok plugin install %s --trust\n' "$stage_root/versions/<content-hash>/plugin"
			fi
			;;
		agy)
			if [[ $do_uninstall -eq 1 ]]; then
				printf 'dry-run: agy plugin uninstall %s\n' "$PLUGIN"
			else
				printf 'dry-run: agy plugin validate --strict %s\n' "$stage_root/versions/<content-hash>/plugin"
				printf 'dry-run: agy plugin install %s\n' "$stage_root/versions/<content-hash>/plugin"
			fi
			;;
		*)
			die "internal: unexpected host $host"
			;;
		esac
	done
	if [[ $do_uninstall -eq 1 && $remove_stage_after -eq 1 ]]; then
		printf 'dry-run: remove %s\n' "$stage_root"
	fi
}

content_hash() {
	local dir=$1 listing
	listing=$(
		cd "$dir" || exit 1
		find plugin .claude-plugin .agents -type f -print0 |
			LC_ALL=C sort -z |
			while IFS= read -r -d '' file; do
				sha256sum -- "$file" || exit 1
			done
	) || return 1
	if [[ -z $listing ]]; then
		return 1
	fi
	printf '%s\n' "$listing" | LC_ALL=C sha256sum | LC_ALL=C awk 'NR==1 { print $1 }'
}

write_build() {
	local dest=$1 hash version
	hash=${version_dir##*/}
	version=$(jq -r '.version' "$dest/plugin/.claude-plugin/plugin.json") || return 1
	if [[ -z $version || $version == null ]]; then
		return 1
	fi
	build_tmp=$(mktemp "$stage_root/.build.XXXXXX") || return 1
	if ! {
		printf 'repo=%s\n' "$PLUGIN" &&
			printf 'source=%s\n' "$root" &&
			printf 'hash=%s\n' "$hash" &&
			printf 'version=%s\n' "$version"
	} >"$build_tmp"; then
		return 1
	fi
	if ! mv -f -- "$build_tmp" "$dest/BUILD"; then
		return 1
	fi
	build_tmp=
}

discard_work() {
	if [[ -z $work_dir ]]; then
		return 0
	fi
	if [[ -e $work_dir ]]; then
		if ! rm -rf -- "$work_dir"; then
			return 1
		fi
	fi
	work_dir=
}

copy_checkout() {
	local dest=$1
	mkdir -p -- "$dest/.claude-plugin" "$dest/.agents/plugins" "$dest/plugin" || return 1
	cp -a -- "$root/plugin/." "$dest/plugin/" || return 1
	cp -a -- "$root/.claude-plugin/marketplace.json" "$dest/.claude-plugin/marketplace.json" || return 1
	cp -a -- "$root/.agents/plugins/marketplace.json" "$dest/.agents/plugins/marketplace.json" || return 1
}

publish_version() {
	local hash work
	mkdir -p -- "$stage_root/versions" || die 'cannot create the versions directory'
	work=$(mktemp -d "$stage_root/.work.XXXXXX") || die 'cannot create a staging directory'
	work_dir=$work
	if ! copy_checkout "$work"; then
		die 'cannot copy the plugin into staging'
	fi
	hash=$(content_hash "$work") || die 'cannot hash the staged plugin'
	if [[ ! $hash =~ ^[0-9a-f]{64}$ ]]; then
		die 'content hash was not a sha256 digest'
	fi
	version_dir=$stage_root/versions/$hash
	if [[ -f $version_dir/BUILD ]]; then
		if ! write_build "$version_dir"; then
			die 'cannot refresh the build marker'
		fi
		discard_work || die 'cannot remove the temporary stage'
		return 0
	fi
	if ! write_build "$work"; then
		die 'cannot write the build marker'
	fi
	if mv -T -- "$work" "$version_dir"; then
		work_dir=
		return 0
	fi
	if [[ -f $version_dir/BUILD ]]; then
		discard_work || die 'cannot remove the temporary stage'
		return 0
	fi
	die 'cannot publish the staged plugin'
}

point_current() {
	current_tmp=$stage_root/current.next.$$
	ln -s "versions/${version_dir##*/}" "$current_tmp" || die 'cannot create the current symlink'
	mv -Tf "$current_tmp" "$stage_root/current" || die 'cannot publish the current symlink'
	current_tmp=
}

# lock_stage: flock a sibling of the stage directory. Uninstall must not create
# the stage directory, and removing the stage must not unlink the lock.
lock_stage() {
	local parent=${stage_root%/*}
	mkdir -p -- "$parent" || die 'cannot create the practices directory'
	exec 9>"$parent/agent-practice-intake.lock" || die 'cannot open the staging lock'
	flock 9 || die 'cannot lock the staging directory'
}

register_claude() {
	local list current plugins present
	list=$(claude plugin marketplace list --json) || die 'claude plugin marketplace list failed'
	current=$(jq -r --arg name "$MARKETPLACE" '[.[] | select(.name == $name) | .path] | first // empty' <<<"$list") ||
		die 'cannot read the Claude marketplace list'
	if [[ $current == "$version_dir" ]]; then
		claude plugin marketplace update "$MARKETPLACE" || die 'claude marketplace update failed'
	else
		if [[ -n $current ]]; then
			claude plugin marketplace remove "$MARKETPLACE" || die 'claude marketplace remove failed'
		fi
		claude plugin marketplace add "$version_dir" --scope user || die 'claude marketplace add failed'
	fi
	plugins=$(claude plugin list --json) || die 'claude plugin list failed'
	present=$(jq -r --arg id "$PLUGIN_ID" '[.[] | select(.id == $id) | .id] | first // empty' <<<"$plugins") ||
		die 'cannot read the Claude plugin list'
	if [[ $present == "$PLUGIN_ID" ]]; then
		claude plugin update --scope user "$PLUGIN_ID" || die 'claude plugin update failed'
	else
		claude plugin install --scope user "$PLUGIN_ID" || die 'claude plugin install failed'
	fi
	plugins=$(claude plugin list --json) || die 'claude plugin list failed'
	jq -e --arg id "$PLUGIN_ID" '[.[] | select(.id == $id)] | length == 1' <<<"$plugins" >/dev/null ||
		die 'claude plugin list does not show one agent-practice-intake install'
	printf 'Registered the Claude Code plugin.\n'
}

register_codex() {
	local list current plugins present
	list=$(codex plugin marketplace list --json) || die 'codex plugin marketplace list failed'
	current=$(jq -r --arg name "$MARKETPLACE" '[.marketplaces[]? | select(.name == $name) | .root] | first // empty' <<<"$list") ||
		die 'cannot read the Codex marketplace list'
	if [[ $current != "$version_dir" ]]; then
		if [[ -n $current ]]; then
			codex plugin marketplace remove "$MARKETPLACE" || die 'codex marketplace remove failed'
		fi
		codex plugin marketplace add "$version_dir" || die 'codex marketplace add failed'
	fi
	plugins=$(codex plugin list --json) || die 'codex plugin list failed'
	present=$(jq -r --arg id "$PLUGIN_ID" '[.installed[]? | select(.pluginId == $id) | .pluginId] | first // empty' <<<"$plugins") ||
		die 'cannot read the Codex plugin list'
	if [[ $present != "$PLUGIN_ID" ]]; then
		codex plugin add "$PLUGIN_ID" || die 'codex plugin add failed'
	fi
	plugins=$(codex plugin list --json) || die 'codex plugin list failed'
	jq -e --arg id "$PLUGIN_ID" '[.installed[]? | select(.pluginId == $id)] | length == 1' <<<"$plugins" >/dev/null ||
		die 'codex plugin list does not show one agent-practice-intake install'
	printf 'Registered the Codex plugin.\n'
}

grok_count() {
	local list=$1 count
	count=$(jq -r --arg name "$PLUGIN" '[.[] | select(.name == $name)] | length' <<<"$list") || return 1
	printf '%s' "$count"
}

register_grok() {
	local list count guard=0
	while true; do
		list=$(grok plugin list --json) || die 'grok plugin list failed'
		count=$(grok_count "$list") || die 'cannot read the Grok plugin list'
		if [[ $count -eq 0 ]]; then
			break
		fi
		guard=$((guard + 1))
		if [[ $guard -gt 20 ]]; then
			die 'grok uninstall did not remove existing agent-practice-intake entries'
		fi
		grok plugin uninstall --confirm "$PLUGIN" || die 'grok plugin uninstall failed'
	done
	grok plugin install "$version_dir/plugin" --trust || die 'grok plugin install failed'
	list=$(grok plugin list --json) || die 'grok plugin list failed'
	count=$(grok_count "$list") || die 'cannot read the Grok plugin list'
	if [[ $count -ne 1 ]]; then
		die "grok plugin list has $count agent-practice-intake entries"
	fi
	printf 'Registered the Grok plugin.\n'
}

agy_count() {
	local list=$1 count
	count=$(jq -r --arg name "$PLUGIN" '[.[] | select(.name == $name)] | length' <<<"$list") || return 1
	printf '%s' "$count"
}

register_agy() {
	local list count
	agy plugin validate --strict "$version_dir/plugin" || die 'agy plugin validate --strict failed'
	list=$(agy plugin list --json) || die 'agy plugin list failed'
	count=$(agy_count "$list") || die 'cannot read the Antigravity plugin list'
	if [[ $count -gt 0 ]]; then
		agy plugin uninstall "$PLUGIN" || die 'agy plugin uninstall failed'
	fi
	agy plugin install "$version_dir/plugin" || die 'agy plugin install failed'
	list=$(agy plugin list --json) || die 'agy plugin list failed'
	count=$(agy_count "$list") || die 'cannot read the Antigravity plugin list'
	if [[ $count -ne 1 ]]; then
		die "agy plugin list has $count agent-practice-intake entries"
	fi
	printf 'Registered the Antigravity plugin.\n'
}

uninstall_claude() {
	local list current plugins present
	list=$(claude plugin marketplace list --json) || die 'claude plugin marketplace list failed'
	current=$(jq -r --arg name "$MARKETPLACE" '[.[] | select(.name == $name) | .path] | first // empty' <<<"$list") ||
		die 'cannot read the Claude marketplace list'
	plugins=$(claude plugin list --json) || die 'claude plugin list failed'
	present=$(jq -r --arg id "$PLUGIN_ID" '[.[] | select(.id == $id) | .id] | first // empty' <<<"$plugins") ||
		die 'cannot read the Claude plugin list'
	if [[ -n $present ]]; then
		claude plugin uninstall --scope user "$PLUGIN_ID" || die 'claude plugin uninstall failed'
	fi
	if [[ -n $current ]]; then
		claude plugin marketplace remove "$MARKETPLACE" || die 'claude marketplace remove failed'
	fi
	plugins=$(claude plugin list --json) || die 'claude plugin list failed'
	jq -e --arg id "$PLUGIN_ID" '[.[] | select(.id == $id)] | length == 0' <<<"$plugins" >/dev/null ||
		die 'claude plugin list still shows agent-practice-intake'
	printf 'Removed the Claude Code plugin.\n'
}

uninstall_codex() {
	local list current plugins present
	list=$(codex plugin marketplace list --json) || die 'codex plugin marketplace list failed'
	current=$(jq -r --arg name "$MARKETPLACE" '[.marketplaces[]? | select(.name == $name) | .root] | first // empty' <<<"$list") ||
		die 'cannot read the Codex marketplace list'
	plugins=$(codex plugin list --json) || die 'codex plugin list failed'
	present=$(jq -r --arg id "$PLUGIN_ID" '[.installed[]? | select(.pluginId == $id) | .pluginId] | first // empty' <<<"$plugins") ||
		die 'cannot read the Codex plugin list'
	if [[ -n $present ]]; then
		codex plugin remove "$PLUGIN_ID" || die 'codex plugin remove failed'
	fi
	if [[ -n $current ]]; then
		codex plugin marketplace remove "$MARKETPLACE" || die 'codex marketplace remove failed'
	fi
	plugins=$(codex plugin list --json) || die 'codex plugin list failed'
	jq -e --arg id "$PLUGIN_ID" '[.installed[]? | select(.pluginId == $id)] | length == 0' <<<"$plugins" >/dev/null ||
		die 'codex plugin list still shows agent-practice-intake'
	printf 'Removed the Codex plugin.\n'
}

uninstall_grok() {
	local list count guard=0
	while true; do
		list=$(grok plugin list --json) || die 'grok plugin list failed'
		count=$(grok_count "$list") || die 'cannot read the Grok plugin list'
		if [[ $count -eq 0 ]]; then
			break
		fi
		guard=$((guard + 1))
		if [[ $guard -gt 20 ]]; then
			die 'grok uninstall did not remove existing agent-practice-intake entries'
		fi
		grok plugin uninstall --confirm "$PLUGIN" || die 'grok plugin uninstall failed'
	done
	printf 'Removed the Grok plugin.\n'
}

uninstall_agy() {
	local list count
	list=$(agy plugin list --json) || die 'agy plugin list failed'
	count=$(agy_count "$list") || die 'cannot read the Antigravity plugin list'
	if [[ $count -gt 0 ]]; then
		agy plugin uninstall "$PLUGIN" || die 'agy plugin uninstall failed'
	fi
	list=$(agy plugin list --json) || die 'agy plugin list failed'
	count=$(agy_count "$list") || die 'cannot read the Antigravity plugin list'
	if [[ $count -ne 0 ]]; then
		die "agy plugin list still has $count agent-practice-intake entries"
	fi
	printf 'Removed the Antigravity plugin.\n'
}

apply_host() {
	local host=$1
	if [[ $do_uninstall -eq 1 ]]; then
		case $host in
		claude) uninstall_claude ;;
		codex) uninstall_codex ;;
		grok) uninstall_grok ;;
		agy) uninstall_agy ;;
		*) die "internal: unexpected host $host" ;;
		esac
		return 0
	fi
	case $host in
	claude) register_claude ;;
	codex) register_codex ;;
	grok) register_grok ;;
	agy) register_agy ;;
	*) die "internal: unexpected host $host" ;;
	esac
}

remove_stage_tree() {
	case $stage_root in
	*/agent-practices/agent-practice-intake) ;;
	*) die 'refusing to remove an unexpected stage path' ;;
	esac
	if [[ ! -e $stage_root ]]; then
		return 0
	fi
	if [[ -L $stage_root || ! -d $stage_root ]]; then
		die 'stage path is not a directory'
	fi
	rm -rf -- "$stage_root" || die 'cannot remove the staged plugin'
}

main() {
	picked=()
	selected=()
	parse_args "$@"
	resolve_root
	resolve_data_root
	if [[ $do_uninstall -eq 0 ]]; then
		require_checkout
	fi
	fill_selected
	plan_stage_removal
	if [[ $dry_run -eq 1 ]]; then
		print_plan
		exit 0
	fi
	need_tool jq
	need_tool flock
	need_tool sha256sum
	need_tool find
	need_tool sort
	need_tool mktemp
	trap 'cleanup_temps' EXIT
	trap 'exit 130' INT
	trap 'exit 143' TERM
	lock_stage
	if [[ $do_uninstall -eq 0 ]]; then
		publish_version
		point_current
	fi
	local host
	for host in "${selected[@]}"; do
		apply_host "$host"
	done
	if [[ $do_uninstall -eq 1 && $remove_stage_after -eq 1 ]]; then
		remove_stage_tree
	fi
}

picked=()
selected=()
main "$@"
