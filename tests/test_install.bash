#!/usr/bin/env bash
# Behavioral checks for install.sh. Host CLIs are stubs. HOME and XDG state are disposable.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/install_harness.bash disable=SC1091
source "$here/lib/install_harness.bash"
# shellcheck source=install_cli.bash disable=SC1091
source "$here/install_cli.bash"
# shellcheck source=install_publish.bash disable=SC1091
source "$here/install_publish.bash"
# shellcheck source=install_remove.bash disable=SC1091
source "$here/install_remove.bash"

printf 'test_install: passed\n'
