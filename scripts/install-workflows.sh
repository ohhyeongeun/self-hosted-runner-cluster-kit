#!/usr/bin/env bash
set -euo pipefail

# Copies hardened workflow templates from templates/workflows/ into .github/workflows/.
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SRC_DIR="${REPO_ROOT}/templates/workflows"
DST_DIR="${REPO_ROOT}/.github/workflows"

if [[ ! -d "${SRC_DIR}" ]]; then
  echo "ERROR: Template directory not found: ${SRC_DIR}" >&2
  exit 1
fi

mkdir -p "${DST_DIR}"
for wf in "${SRC_DIR}"/*.yml; do
  base="$(basename "${wf}")"
  cp "${wf}" "${DST_DIR}/${base}"
  echo "Installed: .github/workflows/${base}"
done

echo "Done. Review the installed workflows before committing to your PRIVATE repository."
