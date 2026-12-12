#!/bin/sh
# Install Agent Practice Intake for Claude Code, Codex, Grok, and Antigravity.
#
# Usage:
#   ./install.sh [--host auto|all|claude|codex|grok|agy|none|<csv>] [--dry-run] [--uninstall]
#
# POSIX sh: dash, Bash 3.2, and Git Bash. flock locks the stage when that
# command is on PATH; otherwise a lock directory is used. Digests use
# sha256sum or shasum. cp -a is the BSD and GNU copy that keeps file modes.
# shellcheck shell=sh
set -eu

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
current_old=
hash_tmp=
lock_dir=
hash_cmd=
picked=
selected=
remove_stage_after=0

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

remove_temp() {
	if [ -z "${1-}" ] || [ ! -e "$1" ]; then
		return 0
	fi
	if rm -rf -- "$1"; then
		return 0
	fi
	printf 'install.sh: cleanup failed: %s\n' "$1" >&2
	if [ "$cleanup_rc" -eq 0 ]; then
		cleanup_rc=1
	fi
}

# cleanup_temps: drop this process's stage temps and keep the incoming status.
# A current.next link is the published current only when that name is missing.
cleanup_temps() {
	cleanup_rc=$?
	trap - 0 HUP INT TERM
	if [ -n "${current_tmp-}" ] && [ -e "$current_tmp" ] &&
		[ -n "${stage_root-}" ] && [ ! -e "$stage_root/current" ]; then
		if mv -- "$current_tmp" "$stage_root/current"; then
			current_tmp=
		else
			printf 'install.sh: cleanup failed: %s\n' "$stage_root/current" >&2
			if [ "$cleanup_rc" -eq 0 ]; then
				cleanup_rc=1
			fi
		fi
	fi
	if [ -n "${current_old-}" ] && [ -e "$current_old" ]; then
		if [ -n "${stage_root-}" ] && [ ! -e "$stage_root/current" ]; then
			if mv -- "$current_old" "$stage_root/current"; then
				current_old=
			else
				printf 'install.sh: cleanup failed: %s\n' "$stage_root/current" >&2
				if [ "$cleanup_rc" -eq 0 ]; then
					cleanup_rc=1
				fi
			fi
		fi
	fi
	remove_temp "$work_dir"
	remove_temp "$build_tmp"
	remove_temp "$current_tmp"
	if [ -z "${current_old-}" ] || [ ! -e "$current_old" ] ||
		{ [ -n "${stage_root-}" ] && [ -e "$stage_root/current" ]; }; then
		remove_temp "$current_old"
	fi
	remove_temp "$hash_tmp"
	remove_temp "$lock_dir"
	exit "$cleanup_rc"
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

need_hash() {
	if have sha256sum; then
		hash_cmd=sha256sum
	elif have shasum; then
		hash_cmd=shasum
	else
		die 'sha256sum or shasum is required'
	fi
}

list_has() {
	case " $1 " in
	*" $2 "*) return 0 ;;
	*) return 1 ;;
	esac
}

# add_host_token TOKEN: record one host or a mode keyword.
add_host_token() {
	token=$1
	case $token in
	auto | all | none)
		if [ -n "$mode" ] && [ "$mode" != "$token" ]; then
			usage_err "cannot combine --host $mode with --host $token"
		fi
		if [ -n "$picked" ]; then
			usage_err "cannot combine --host $token with a host name"
		fi
		mode=$token
		;;
	claude | codex | grok | agy)
		if [ "$mode" = auto ] || [ "$mode" = all ] || [ "$mode" = none ]; then
			usage_err "cannot combine --host $mode with --host $token"
		fi
		mode=list
		if list_has "$picked" "$token"; then
			return 0
		fi
		picked="$picked $token"
		picked=${picked# }
		;;
	*)
		usage_err "unknown host: $token"
		;;
	esac
}

add_host_spec() {
	spec=$1
	rest=$spec
	spec_done=0
	if [ -z "$spec" ]; then
		usage_err '--host needs a value'
	fi
	while [ "$spec_done" -eq 0 ]; do
		case $rest in
		*,*)
			part=${rest%%,*}
			rest=${rest#*,}
			;;
		*)
			part=$rest
			spec_done=1
			;;
		esac
		part=${part#"${part%%[![:space:]]*}"}
		part=${part%"${part##*[![:space:]]}"}
		if [ -z "$part" ]; then
			usage_err 'empty --host value'
		fi
		add_host_token "$part"
	done
}

parse_args() {
	picked=
	mode=
	positional_count=0
	positional_host=
	while [ "$#" -gt 0 ]; do
		case $1 in
		--host)
			if [ "$#" -lt 2 ]; then
				usage_err '--host needs a value'
			fi
			add_host_spec "$2"
			shift 2
			;;
		--host=*)
			add_host_spec "${1#--host=}"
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
			while [ "$#" -gt 0 ]; do
				positional_count=$((positional_count + 1))
				positional_host=$1
				shift
			done
			;;
		-*)
			usage_err "unknown option: $1"
			;;
		*)
			positional_count=$((positional_count + 1))
			positional_host=$1
			shift
			;;
		esac
	done

	if [ "$positional_count" -gt 1 ]; then
		usage_err 'pass one positional host, or use --host'
	fi
	if [ "$positional_count" -eq 1 ]; then
		if [ -n "$mode" ] || [ -n "$picked" ]; then
			usage_err 'use either --host or one positional host'
		fi
		case $positional_host in
		claude | codex | grok | agy)
			printf 'install.sh: positional host %s is deprecated; use --host %s\n' \
				"$positional_host" "$positional_host" >&2
			add_host_token "$positional_host"
			;;
		*)
			usage_err "unknown argument: $positional_host"
			;;
		esac
	fi
	if [ -z "$mode" ]; then
		mode=auto
	fi
}

resolve_root() {
	root=$(CDPATH='' cd -P "$(dirname "$0")" && pwd) || die 'cannot find the checkout'
}

require_checkout() {
	[ -f "$root/plugin/.claude-plugin/plugin.json" ] || die 'missing plugin/.claude-plugin/plugin.json'
	[ -f "$root/plugin/.codex-plugin/plugin.json" ] || die 'missing plugin/.codex-plugin/plugin.json'
	[ -f "$root/plugin/.antigravity-plugin/plugin.json" ] || die 'missing plugin/.antigravity-plugin/plugin.json'
	[ -f "$root/.claude-plugin/marketplace.json" ] || die 'missing .claude-plugin/marketplace.json'
	[ -f "$root/.agents/plugins/marketplace.json" ] || die 'missing .agents/plugins/marketplace.json'
}

resolve_data_root() {
	if [ -z "${HOME-}" ]; then
		die 'HOME is not set'
	fi
	data=${XDG_DATA_HOME:-$HOME/.local/share}
	if [ -z "$data" ]; then
		die 'XDG_DATA_HOME is empty'
	fi
	stage_root=$data/agent-practices/agent-practice-intake
}

# fill_selected: set selected from mode. Missing required hosts fail before any write.
fill_selected() {
	selected=
	case $mode in
	auto)
		for host in claude codex grok agy; do
			if have "$host"; then
				selected="$selected $host"
			else
				printf 'Skipped %s: %s is not on PATH.\n' "$(host_label "$host")" "$host"
			fi
		done
		selected=${selected# }
		if [ -z "$selected" ]; then
			if [ "$do_uninstall" -eq 1 ]; then
				printf 'No host CLI is on PATH. Nothing to uninstall.\n'
				exit 0
			fi
			die 'no host CLI is on PATH. Install claude, codex, grok, or agy, or pass --host none.'
		fi
		;;
	all)
		missing=
		for host in claude codex grok agy; do
			if have "$host"; then
				selected="$selected $host"
			else
				missing="$missing $host"
			fi
		done
		selected=${selected# }
		missing=${missing# }
		if [ -n "$missing" ]; then
			die "--host all needs these CLIs on PATH: $missing"
		fi
		;;
	none)
		if [ "$do_uninstall" -eq 1 ]; then
			printf 'Host registration skipped (--host none). Nothing to uninstall.\n'
		else
			printf 'Host registration skipped (--host none).\n'
		fi
		exit 0
		;;
	list)
		# shellcheck disable=SC2086
		for host in $picked; do
			if ! have "$host"; then
				die "--host $host needs $host on PATH"
			fi
			selected="$selected $host"
		done
		selected=${selected# }
		;;
	*)
		usage_err "unknown host mode: $mode"
		;;
	esac
}

host_is_selected() {
	list_has "$selected" "$1"
}

# remove_stage_after: 0 when a host still on PATH was not selected.
plan_stage_removal() {
	remove_stage_after=1
	for host in claude codex grok agy; do
		if ! host_is_selected "$host" && have "$host"; then
			remove_stage_after=0
		fi
	done
}

print_plan() {
	if [ "$do_uninstall" -eq 0 ]; then
		printf 'dry-run: stage %s\n' "$stage_root/versions/<content-hash>"
	fi
	# shellcheck disable=SC2086
	for host in $selected; do
		case $host in
		claude)
			if [ "$do_uninstall" -eq 1 ]; then
				printf 'dry-run: claude plugin uninstall --scope user %s\n' "$PLUGIN_ID"
				printf 'dry-run: claude plugin marketplace remove %s\n' "$MARKETPLACE"
			else
				printf 'dry-run: claude plugin marketplace add %s --scope user\n' "$stage_root/versions/<content-hash>"
				printf 'dry-run: claude plugin install --scope user %s\n' "$PLUGIN_ID"
			fi
			;;
		codex)
			if [ "$do_uninstall" -eq 1 ]; then
				printf 'dry-run: codex plugin remove %s\n' "$PLUGIN_ID"
				printf 'dry-run: codex plugin marketplace remove %s\n' "$MARKETPLACE"
			else
				printf 'dry-run: codex plugin marketplace add %s\n' "$stage_root/versions/<content-hash>"
				printf 'dry-run: codex plugin add %s\n' "$PLUGIN_ID"
			fi
			;;
		grok)
			if [ "$do_uninstall" -eq 1 ]; then
				printf 'dry-run: grok plugin uninstall --confirm %s\n' "$PLUGIN"
			else
				printf 'dry-run: grok plugin uninstall --confirm %s\n' "$PLUGIN"
				printf 'dry-run: grok plugin install %s --trust\n' "$stage_root/versions/<content-hash>/plugin"
			fi
			;;
		agy)
			if [ "$do_uninstall" -eq 1 ]; then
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
	if [ "$do_uninstall" -eq 1 ] && [ "$remove_stage_after" -eq 1 ]; then
		printf 'dry-run: remove %s\n' "$stage_root"
	fi
}

file_digest() {
	if [ "$hash_cmd" = sha256sum ]; then
		sha256sum -- "$1" >"$hash_tmp/raw" || return 1
	else
		shasum -a 256 -- "$1" >"$hash_tmp/raw" || return 1
	fi
	awk 'NR==1 { print $1; exit }' "$hash_tmp/raw"
}

build_hash() {
	dir=$1
	if ! (
		cd "$dir" || exit 1
		find plugin .claude-plugin .agents -type f -exec sh -c '
			for file do
				printf "%s\n" "$file"
			done
		' find_files {} +
	) >"$hash_tmp/found"; then
		return 1
	fi
	if ! LC_ALL=C sort "$hash_tmp/found" >"$hash_tmp/sorted"; then
		return 1
	fi
	if [ ! -s "$hash_tmp/sorted" ]; then
		return 1
	fi
	: >"$hash_tmp/lines"
	while IFS= read -r file; do
		sum=$(file_digest "$dir/$file") || return 1
		printf '%s  %s\n' "$sum" "$file" >>"$hash_tmp/lines" || return 1
	done <"$hash_tmp/sorted"
	file_digest "$hash_tmp/lines"
}

content_hash() {
	dir=$1
	hash_tmp=$(mktemp -d "${TMPDIR:-/tmp}/intake-hash.XXXXXX") || return 1
	status=0
	result=$(build_hash "$dir") || status=$?
	rm -rf -- "$hash_tmp" || status=1
	hash_tmp=
	[ "$status" -eq 0 ] || return "$status"
	printf '%s\n' "$result"
}

write_build() {
	dest=$1
	digest=${version_dir##*/}
	version=$(jq -r '.version' "$dest/plugin/.claude-plugin/plugin.json") || return 1
	if [ -z "$version" ] || [ "$version" = null ]; then
		return 1
	fi
	build_tmp=$(mktemp "$stage_root/.build.XXXXXX") || return 1
	if ! {
		printf 'repo=%s\n' "$PLUGIN" &&
			printf 'source=%s\n' "$root" &&
			printf 'hash=%s\n' "$digest" &&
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
	if [ -z "$work_dir" ]; then
		return 0
	fi
	if [ -e "$work_dir" ]; then
		rm -rf -- "$work_dir" || return 1
	fi
	work_dir=
}

copy_checkout() {
	dest=$1
	mkdir -p -- "$dest/.claude-plugin" "$dest/.agents/plugins" "$dest/plugin" || return 1
	cp -a -- "$root/plugin/." "$dest/plugin/" || return 1
	cp -a -- "$root/.claude-plugin/marketplace.json" "$dest/.claude-plugin/marketplace.json" || return 1
	cp -a -- "$root/.agents/plugins/marketplace.json" "$dest/.agents/plugins/marketplace.json" || return 1
}

publish_version() {
	mkdir -p -- "$stage_root/versions" || die 'cannot create the versions directory'
	work=$(mktemp -d "$stage_root/.work.XXXXXX") || die 'cannot create a staging directory'
	work_dir=$work
	if ! copy_checkout "$work"; then
		die 'cannot copy the plugin into staging'
	fi
	digest=$(content_hash "$work") || die 'cannot hash the staged plugin'
	case $digest in
	*[!0-9a-f]*) die 'content hash was not a sha256 digest' ;;
	esac
	if [ "${#digest}" -ne 64 ]; then
		die 'content hash was not a sha256 digest'
	fi
	version_dir=$stage_root/versions/$digest
	if [ -f "$version_dir/BUILD" ]; then
		if ! write_build "$version_dir"; then
			die 'cannot refresh the build marker'
		fi
		discard_work || die 'cannot remove the temporary stage'
		return 0
	fi
	if ! write_build "$work"; then
		die 'cannot write the build marker'
	fi
	if [ -e "$version_dir" ]; then
		die 'cannot publish the staged plugin'
	fi
	if mv -- "$work" "$version_dir"; then
		work_dir=
		return 0
	fi
	if [ -f "$version_dir/BUILD" ]; then
		discard_work || die 'cannot remove the temporary stage'
		return 0
	fi
	die 'cannot publish the staged plugin'
}

point_current() {
	next=$stage_root/current.next.$$
	if [ -e "$next" ] || [ -L "$next" ]; then
		die 'cannot create the current symlink'
	fi
	ln -s "versions/${version_dir##*/}" "$next" || die 'cannot create the current symlink'
	current_tmp=$next
	if [ -L "$stage_root/current" ]; then
		rm -f -- "$stage_root/current" || die 'cannot publish the current symlink'
	elif [ -d "$stage_root/current" ] && [ -f "$stage_root/current/plugin/.claude-plugin/plugin.json" ]; then
		# Git Bash ln -s copies the version directory instead of linking it.
		old=$stage_root/current.old.$$
		if [ -e "$old" ] || [ -L "$old" ]; then
			die 'cannot publish the current symlink'
		fi
		mv -- "$stage_root/current" "$old" || die 'cannot publish the current symlink'
		current_old=$old
	elif [ -e "$stage_root/current" ]; then
		die 'cannot publish the current symlink'
	fi
	if mv -- "$current_tmp" "$stage_root/current"; then
		current_tmp=
		if [ -n "$current_old" ]; then
			rm -rf -- "$current_old" || die 'cannot publish the current symlink'
			current_old=
		fi
		return 0
	fi
	if [ ! -e "$stage_root/current" ] && [ -e "$current_tmp" ]; then
		if mv -- "$current_tmp" "$stage_root/current"; then
			current_tmp=
			if [ -n "$current_old" ]; then
				rm -rf -- "$current_old" || die 'cannot publish the current symlink'
				current_old=
			fi
			return 0
		fi
	fi
	if [ -n "$current_old" ] && [ ! -e "$stage_root/current" ] && [ -e "$current_old" ]; then
		mv -- "$current_old" "$stage_root/current" || die 'cannot publish the current symlink'
		current_old=
	fi
	die 'cannot publish the current symlink'
}

# lock_stage: hold a sibling of the stage directory. Uninstall must not create
# the stage directory, and removing the stage must not unlink the lock file.
lock_stage() {
	parent=${stage_root%/*}
	mkdir -p -- "$parent" || die 'cannot create the practices directory'
	lock=$parent/agent-practice-intake.lock
	if [ -d "$lock" ]; then
		die 'cannot open the staging lock'
	fi
	if ! : >>"$lock"; then
		die 'cannot open the staging lock'
	fi
	if have flock; then
		if ! exec 9>>"$lock"; then
			die 'cannot open the staging lock'
		fi
		flock 9 || die 'cannot lock the staging directory'
		return 0
	fi
	take_dir_lock "$parent/agent-practice-intake.lock.d"
}

dir_lock_holder() {
	lock_pid=
	if [ -f "$1/pid" ]; then
		lock_pid=$(cat "$1/pid" 2>/dev/null || true)
	fi
	case $lock_pid in
	'' | *[!0-9]* | 0) return 0 ;;
	esac
	printf '%s\n' "$lock_pid"
}

# take_dir_lock: own the directory only after mkdir. A waiter must not remove
# another process's lock. A dead lock is renamed aside and only that copy is removed.
take_dir_lock() {
	target=$1
	tries=0
	while :; do
		if mkdir -- "$target" 2>/dev/null; then
			lock_dir=$target
			printf '%s\n' "$$" >"$lock_dir/pid" || die 'cannot lock the staging directory'
			return 0
		fi
		if [ ! -d "$target" ]; then
			die 'cannot lock the staging directory'
		fi
		tries=$((tries + 1))
		if [ "$tries" -ge 30 ]; then
			die 'cannot lock the staging directory'
		fi
		holder=$(dir_lock_holder "$target")
		if [ -n "$holder" ] && kill -0 "$holder" 2>/dev/null; then
			sleep 1
			continue
		fi
		if [ ! -f "$target/pid" ]; then
			sleep 1
			if [ ! -d "$target" ]; then
				continue
			fi
			holder=$(dir_lock_holder "$target")
			if [ -n "$holder" ] && kill -0 "$holder" 2>/dev/null; then
				continue
			fi
		fi
		stale=$target.stale.$$
		if mv -- "$target" "$stale" 2>/dev/null; then
			stolen=$(dir_lock_holder "$stale")
			if [ -n "$stolen" ] && kill -0 "$stolen" 2>/dev/null; then
				mv -- "$stale" "$target" || die 'cannot lock the staging directory'
				sleep 1
				continue
			fi
			rm -rf -- "$stale" || die 'cannot lock the staging directory'
		fi
	done
}

# Native Windows tools can report C:/... for a Git Bash path such as /c/...
physical_dir() {
	CDPATH='' cd -P -- "$1" 2>/dev/null && pwd -P
}

is_current_version() {
	[ "$1" = "$version_dir" ] && return 0
	[ -n "$1" ] && registered_dir=$(physical_dir "$1") || return 1
	staged_dir=$(physical_dir "$version_dir") || die 'cannot resolve the staged version'
	[ "$registered_dir" = "$staged_dir" ]
}

register_claude() {
	list=$(claude plugin marketplace list --json) || die 'claude plugin marketplace list failed'
	current=$(printf '%s\n' "$list" | jq -r --arg name "$MARKETPLACE" '[.[] | select(.name == $name) | .path] | first // empty') ||
		die 'cannot read the Claude marketplace list'
	if is_current_version "$current"; then
		claude plugin marketplace update "$MARKETPLACE" || die 'claude marketplace update failed'
	else
		if [ -n "$current" ]; then
			claude plugin marketplace remove "$MARKETPLACE" || die 'claude marketplace remove failed'
		fi
		claude plugin marketplace add "$version_dir" --scope user || die 'claude marketplace add failed'
	fi
	plugins=$(claude plugin list --json) || die 'claude plugin list failed'
	present=$(printf '%s\n' "$plugins" | jq -r --arg id "$PLUGIN_ID" '[.[] | select(.id == $id) | .id] | first // empty') ||
		die 'cannot read the Claude plugin list'
	if [ "$present" = "$PLUGIN_ID" ]; then
		claude plugin update --scope user "$PLUGIN_ID" || die 'claude plugin update failed'
	else
		claude plugin install --scope user "$PLUGIN_ID" || die 'claude plugin install failed'
	fi
	plugins=$(claude plugin list --json) || die 'claude plugin list failed'
	if ! printf '%s\n' "$plugins" | jq -e --arg id "$PLUGIN_ID" '[.[] | select(.id == $id)] | length == 1' >/dev/null; then
		die 'claude plugin list does not show one agent-practice-intake install'
	fi
	printf 'Registered the Claude Code plugin.\n'
}

register_codex() {
	list=$(codex plugin marketplace list --json) || die 'codex plugin marketplace list failed'
	current=$(printf '%s\n' "$list" | jq -r --arg name "$MARKETPLACE" '[.marketplaces[]? | select(.name == $name) | .root] | first // empty') ||
		die 'cannot read the Codex marketplace list'
	if ! is_current_version "$current"; then
		if [ -n "$current" ]; then
			codex plugin marketplace remove "$MARKETPLACE" || die 'codex marketplace remove failed'
		fi
		codex plugin marketplace add "$version_dir" || die 'codex marketplace add failed'
	fi
	plugins=$(codex plugin list --json) || die 'codex plugin list failed'
	present=$(printf '%s\n' "$plugins" | jq -r --arg id "$PLUGIN_ID" '[.installed[]? | select(.pluginId == $id) | .pluginId] | first // empty') ||
		die 'cannot read the Codex plugin list'
	if [ "$present" != "$PLUGIN_ID" ]; then
		codex plugin add "$PLUGIN_ID" || die 'codex plugin add failed'
	fi
	plugins=$(codex plugin list --json) || die 'codex plugin list failed'
	if ! printf '%s\n' "$plugins" | jq -e --arg id "$PLUGIN_ID" '[.installed[]? | select(.pluginId == $id)] | length == 1' >/dev/null; then
		die 'codex plugin list does not show one agent-practice-intake install'
	fi
	printf 'Registered the Codex plugin.\n'
}

count_named() {
	printf '%s\n' "$1" | jq -r --arg name "$PLUGIN" '[.[] | select(.name == $name)] | length'
}

register_grok() {
	guard=0
	while :; do
		list=$(grok plugin list --json) || die 'grok plugin list failed'
		count=$(count_named "$list") || die 'cannot read the Grok plugin list'
		if [ "$count" -eq 0 ]; then
			break
		fi
		guard=$((guard + 1))
		if [ "$guard" -gt 20 ]; then
			die 'grok uninstall did not remove existing agent-practice-intake entries'
		fi
		grok plugin uninstall --confirm "$PLUGIN" || die 'grok plugin uninstall failed'
	done
	grok plugin install "$version_dir/plugin" --trust || die 'grok plugin install failed'
	list=$(grok plugin list --json) || die 'grok plugin list failed'
	count=$(count_named "$list") || die 'cannot read the Grok plugin list'
	if [ "$count" -ne 1 ]; then
		die "grok plugin list has $count agent-practice-intake entries"
	fi
	printf 'Registered the Grok plugin.\n'
}

register_agy() {
	agy plugin validate --strict "$version_dir/plugin" || die 'agy plugin validate --strict failed'
	list=$(agy plugin list --json) || die 'agy plugin list failed'
	count=$(count_named "$list") || die 'cannot read the Antigravity plugin list'
	if [ "$count" -gt 0 ]; then
		agy plugin uninstall "$PLUGIN" || die 'agy plugin uninstall failed'
	fi
	agy plugin install "$version_dir/plugin" || die 'agy plugin install failed'
	list=$(agy plugin list --json) || die 'agy plugin list failed'
	count=$(count_named "$list") || die 'cannot read the Antigravity plugin list'
	if [ "$count" -ne 1 ]; then
		die "agy plugin list has $count agent-practice-intake entries"
	fi
	printf 'Registered the Antigravity plugin.\n'
}

uninstall_claude() {
	list=$(claude plugin marketplace list --json) || die 'claude plugin marketplace list failed'
	current=$(printf '%s\n' "$list" | jq -r --arg name "$MARKETPLACE" '[.[] | select(.name == $name) | .path] | first // empty') ||
		die 'cannot read the Claude marketplace list'
	plugins=$(claude plugin list --json) || die 'claude plugin list failed'
	present=$(printf '%s\n' "$plugins" | jq -r --arg id "$PLUGIN_ID" '[.[] | select(.id == $id) | .id] | first // empty') ||
		die 'cannot read the Claude plugin list'
	if [ -n "$present" ]; then
		claude plugin uninstall --scope user "$PLUGIN_ID" || die 'claude plugin uninstall failed'
	fi
	if [ -n "$current" ]; then
		claude plugin marketplace remove "$MARKETPLACE" || die 'claude marketplace remove failed'
	fi
	plugins=$(claude plugin list --json) || die 'claude plugin list failed'
	if ! printf '%s\n' "$plugins" | jq -e --arg id "$PLUGIN_ID" '[.[] | select(.id == $id)] | length == 0' >/dev/null; then
		die 'claude plugin list still shows agent-practice-intake'
	fi
	printf 'Removed the Claude Code plugin.\n'
}

uninstall_codex() {
	list=$(codex plugin marketplace list --json) || die 'codex plugin marketplace list failed'
	current=$(printf '%s\n' "$list" | jq -r --arg name "$MARKETPLACE" '[.marketplaces[]? | select(.name == $name) | .root] | first // empty') ||
		die 'cannot read the Codex marketplace list'
	plugins=$(codex plugin list --json) || die 'codex plugin list failed'
	present=$(printf '%s\n' "$plugins" | jq -r --arg id "$PLUGIN_ID" '[.installed[]? | select(.pluginId == $id) | .pluginId] | first // empty') ||
		die 'cannot read the Codex plugin list'
	if [ -n "$present" ]; then
		codex plugin remove "$PLUGIN_ID" || die 'codex plugin remove failed'
	fi
	if [ -n "$current" ]; then
		codex plugin marketplace remove "$MARKETPLACE" || die 'codex marketplace remove failed'
	fi
	plugins=$(codex plugin list --json) || die 'codex plugin list failed'
	if ! printf '%s\n' "$plugins" | jq -e --arg id "$PLUGIN_ID" '[.installed[]? | select(.pluginId == $id)] | length == 0' >/dev/null; then
		die 'codex plugin list still shows agent-practice-intake'
	fi
	printf 'Removed the Codex plugin.\n'
}

uninstall_grok() {
	guard=0
	while :; do
		list=$(grok plugin list --json) || die 'grok plugin list failed'
		count=$(count_named "$list") || die 'cannot read the Grok plugin list'
		if [ "$count" -eq 0 ]; then
			break
		fi
		guard=$((guard + 1))
		if [ "$guard" -gt 20 ]; then
			die 'grok uninstall did not remove existing agent-practice-intake entries'
		fi
		grok plugin uninstall --confirm "$PLUGIN" || die 'grok plugin uninstall failed'
	done
	printf 'Removed the Grok plugin.\n'
}

uninstall_agy() {
	list=$(agy plugin list --json) || die 'agy plugin list failed'
	count=$(count_named "$list") || die 'cannot read the Antigravity plugin list'
	if [ "$count" -gt 0 ]; then
		agy plugin uninstall "$PLUGIN" || die 'agy plugin uninstall failed'
	fi
	list=$(agy plugin list --json) || die 'agy plugin list failed'
	count=$(count_named "$list") || die 'cannot read the Antigravity plugin list'
	if [ "$count" -ne 0 ]; then
		die "agy plugin list still has $count agent-practice-intake entries"
	fi
	printf 'Removed the Antigravity plugin.\n'
}

apply_host() {
	host=$1
	if [ "$do_uninstall" -eq 1 ]; then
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
	if [ ! -e "$stage_root" ]; then
		return 0
	fi
	if [ -L "$stage_root" ] || [ ! -d "$stage_root" ]; then
		die 'stage path is not a directory'
	fi
	rm -rf -- "$stage_root" || die 'cannot remove the staged plugin'
}

main() {
	picked=
	selected=
	parse_args "$@"
	resolve_root
	resolve_data_root
	if [ "$do_uninstall" -eq 0 ]; then
		require_checkout
	fi
	fill_selected
	plan_stage_removal
	if [ "$dry_run" -eq 1 ]; then
		print_plan
		exit 0
	fi
	need_tool jq
	need_tool find
	need_tool sort
	need_tool mktemp
	need_tool awk
	need_hash
	trap 'cleanup_temps' 0
	trap 'exit 129' HUP
	trap 'exit 130' INT
	trap 'exit 143' TERM
	lock_stage
	if [ "$do_uninstall" -eq 0 ]; then
		publish_version
		point_current
	fi
	# shellcheck disable=SC2086
	for host in $selected; do
		apply_host "$host"
	done
	if [ "$do_uninstall" -eq 1 ] && [ "$remove_stage_after" -eq 1 ]; then
		remove_stage_tree
	fi
}

main "$@"
