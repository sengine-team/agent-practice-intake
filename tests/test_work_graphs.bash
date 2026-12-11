#!/usr/bin/env bash
# Both entry points must report the source lines for a malformed closing fence.
set -euo pipefail

root=$(cd "$(dirname "$0")/.." && pwd)
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
cd "$scratch"
reference=plugin/skills/collect-requirements/references
mkdir -p scripts docs "$reference"
cp "$root"/scripts/*.py scripts/
cp "$root/$reference/work-graph.schema.json" "$reference/"
cat >docs/case.md <<'MARKDOWN'
## Work graph
```yaml
[]
``` `extra`
MARKDOWN

check_diagnostic() {
	local status=0
	python "$@" >output 2>&1 || status=$?
	if [[ $status != 1 ]] ||
		! grep -Fxq 'docs/case.md:2: fence is never closed' output ||
		! grep -Fxq 'docs/case.md:1: Work graph has no YAML block' output; then
		cat output >&2
		printf 'Unexpected diagnostics or exit %s from python %s\n' "$status" "$*" >&2
		exit 1
	fi
}

check_diagnostic scripts/check_work_graphs.py
check_diagnostic -m scripts.check_work_graphs
