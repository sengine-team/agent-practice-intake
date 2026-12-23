# agent-practice-intake task runner. `just` lists the recipes; `just check` is the full gate.
set shell := ["sh", "-eu", "-c"]
set positional-arguments

py := "uv run --no-project --with jsonschema --with pyyaml"

# List available recipes.
default:
    @just --list --unsorted

# Wait for host CPU load when wait-for-cpu is on PATH.
_wait-cpu:
    @if command -v wait-for-cpu >/dev/null 2>&1; then wait-for-cpu; fi

# Run every repository check.
check: _wait-cpu check-plugin check-work-graphs test-work-graphs test-intake-cli lint docs sprawl test-install

# Full CI gate.
ci: _wait-cpu check

# Remove local cache and index artifacts. Tracked files and dispatch worktrees stay.
clean:
    rm -rf -- .agent-practice-docs .pytest_cache .ruff_cache .complexipy_cache .coverage htmlcov coverage.xml
    find . \( -name .git -o -name .worktrees \) -prune -o -type d \( -name __pycache__ -o -name .pytest_cache -o -name .ruff_cache -o -name .complexipy_cache -o -name '*.egg-info' \) -exec rm -rf -- {} +

# Register host plugins. Forwards every argument to ./install.sh.
install *args:
    ./install.sh "$@"

# Run the installer against stub host CLIs.
test-install:
    bash tests/test_install.bash

# Check that all three plugin manifests parse and agree, and the bundled request template matches the repo's.
check-plugin:
    jq -e '.name == "agent-practice-intake" and (.version | type == "string")' plugin/.claude-plugin/plugin.json >/dev/null
    jq -e -n --slurpfile a plugin/.claude-plugin/plugin.json --slurpfile b plugin/.codex-plugin/plugin.json '$a[0].name == $b[0].name and $a[0].version == $b[0].version and $a[0].description == $b[0].description' >/dev/null
    jq -e -n --slurpfile a plugin/.claude-plugin/plugin.json --slurpfile b plugin/.antigravity-plugin/plugin.json '$a[0].name == $b[0].name and $a[0].version == $b[0].version and $a[0].description == $b[0].description' >/dev/null
    jq -e '.name == "agent-practice-intake-local" and .plugins[0].name == "agent-practice-intake" and .plugins[0].source == "./plugin"' .claude-plugin/marketplace.json >/dev/null
    jq -e '.name == "agent-practice-intake-local" and .plugins[0].name == "agent-practice-intake" and .plugins[0].source.path == "./plugin"' .agents/plugins/marketplace.json >/dev/null
    cmp docs/feature-requests/TEMPLATE.md plugin/skills/collect-requirements/references/feature-request.md

# Check work-graph YAML: schema, duplicate IDs and self-links. Links between nodes are not resolved.
check-work-graphs:
    {{ py }} python scripts/check_work_graphs.py

# Check work-graph diagnostics through the script and module entry points.
test-work-graphs:
    {{ py }} bash tests/test_work_graphs.bash

# Run unit tests for the cross-repo work-graph, scaffolder, plan compiler, and loop pass.
test-intake-cli:
    PYTHONPATH=plugin/scripts {{ py }} --with pytest pytest tests/intake_cli tests/intake_loop

# Lint, format-check and type-check the Python scripts and tests.
lint:
    uvx ruff check scripts plugin/scripts tests/intake_cli tests/intake_loop
    uvx ruff format --check scripts plugin/scripts tests/intake_cli tests/intake_loop
    {{ py }} --with types-PyYAML --with types-jsonschema --with pytest --with basedpyright basedpyright

# Check the documentation graph.
docs:
    agent-practice-docs reindex >/dev/null
    agent-practice-docs check --strict

# Compare growth with the Sprawl baseline. Pass options such as --format json.
sprawl *args:
    agent-practice-sprawl check --no-update "$@"

# Run read-only Sprawl audit against per-language base standards and integration-point complexity.
sprawl-audit *args:
    @agent-practice-sprawl audit "$@"

# Time `just ci` against its recorded wall-time budget. Runs the full CI 11 times, so never call it from ci.
sprawl-perf *args:
    @agent-practice-sprawl perf --no-update "$@"

[doc("Run pytest for changes since BASE and direct consumers. Uncertain selections run the full suite.")]
test-changed base="origin/master" *args:
    #!/usr/bin/env bash
    set -euo pipefail
    base=$1; shift
    files=()
    if selection=$("${SPRAWL_BIN:-agent-practice-sprawl}" test-select --base "$base" --format pytest --record-selection) && [[ -n "$selection" ]]; then
        mapfile -t files <<<"$selection"
    else
        just test-work-graphs test-install
        files=(tests/intake_cli tests/intake_loop)
    fi
    PYTHONPATH=plugin/scripts exec {{ py }} --with pytest pytest "$@" "${files[@]}"
