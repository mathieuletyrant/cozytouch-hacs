#!/bin/bash
# The checks CI runs, in the order that fails fastest ; commit messages are
# held to .gitlint. Builds the venv on first use ; extra arguments go to pytest.
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -x .venv/bin/pytest ] || [ ! -x .venv/bin/pyright ] \
    || [ ! -x .venv/bin/gitlint ]; then
  uv venv -q --allow-existing  # Python from .python-version
  uv pip install -q -r requirements_test.txt -r requirements_lint.txt \
    -r requirements_typecheck.txt
fi

if git rev-parse -q --verify origin/main >/dev/null; then
  .venv/bin/gitlint --ignore-stdin --commits origin/main..HEAD
fi
.venv/bin/ruff check .
.venv/bin/pyright
.venv/bin/pytest tests/ -q "$@"
