#!/usr/bin/env bash
set -euo pipefail

# Hardened GitHub Actions self-hosted runner setup helper for Linux (x64/arm64).
# SECURITY WARNING:
#   Register self-hosted runners ONLY on a PRIVATE repository under your control.
#   Never attach personal PC runners to a public repository.

REPO_URL=""
RUNNER_NAME="$(hostname -s)-runner"
RUNNER_LABELS="experiment"
RUNNER_VERSION="2.323.0"
RUNNER_SHA256=""
INSTALL_DIR="${HOME}/actions-runner"
EPHEMERAL=false
ARCH="x64"

usage() {
  cat <<'EOF'
Usage: setup-runner-linux.sh --url <PRIVATE_REPO_URL> [options]

Options:
  --url <URL>         Private GitHub repository URL (required)
  --name <NAME>       Runner name (default: <hostname>-runner)
  --labels <LABELS>   Comma-separated labels (default: experiment)
  --version <VER>     actions/runner version (default: 2.323.0)
  --sha256 <HASH>     Expected SHA-256 checksum for archive verification (recommended)
  --arch <ARCH>       Architecture: x64 or arm64 (default: x64)
  --dir <PATH>        Install directory (default: ~/actions-runner)
  --ephemeral         Register as an ephemeral single-job runner (recommended)
  -h, --help          Show this help message

Token handling:
  Export RUNNER_TOKEN in your shell before running, or enter it interactively.
  Never pass registration tokens as CLI arguments (they leak into shell history / ps).
EOF
}

if [[ "${EUID}" -eq 0 ]]; then
  echo "ERROR: Do not run this script as root. Use a dedicated non-root user (e.g., 'ghrunner')." >&2
  exit 1
fi

while [[ $# -gt 0 ]]; do
  case "$1" in
    --url) REPO_URL="${2:-}"; shift 2 ;;
    --name) RUNNER_NAME="${2:-}"; shift 2 ;;
    --labels) RUNNER_LABELS="${2:-}"; shift 2 ;;
    --version) RUNNER_VERSION="${2:-}"; shift 2 ;;
    --sha256) RUNNER_SHA256="${2:-}"; shift 2 ;;
    --arch) ARCH="${2:-}"; shift 2 ;;
    --dir) INSTALL_DIR="${2:-}"; shift 2 ;;
    --ephemeral) EPHEMERAL=true; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage; exit 1 ;;
  esac
done

if [[ -z "${REPO_URL}" ]]; then
  echo "ERROR: --url <PRIVATE_REPO_URL> is required." >&2
  usage
  exit 1
fi

if [[ "${REPO_URL}" != https://github.com/* ]]; then
  echo "ERROR: --url must start with https://github.com/" >&2
  exit 1
fi

if [[ "${ARCH}" != "x64" && "${ARCH}" != "arm64" ]]; then
  echo "ERROR: --arch must be x64 or arm64." >&2
  exit 1
fi

echo "[!] SECURITY CHECK: Confirm '${REPO_URL}' is a PRIVATE repository."

mkdir -p "${INSTALL_DIR}"
cd "${INSTALL_DIR}"

ARCHIVE="actions-runner-linux-${ARCH}-${RUNNER_VERSION}.tar.gz"
DOWNLOAD_URL="https://github.com/actions/runner/releases/download/v${RUNNER_VERSION}/${ARCHIVE}"

if [[ ! -f "${ARCHIVE}" ]]; then
  echo "Downloading ${ARCHIVE}..."
  curl -fsSL -o "${ARCHIVE}" "${DOWNLOAD_URL}"
fi

if [[ -n "${RUNNER_SHA256}" ]]; then
  echo "Verifying SHA-256 checksum..."
  echo "${RUNNER_SHA256}  ${ARCHIVE}" | sha256sum -c -
else
  echo "WARNING: --sha256 not provided. Verify the official SHA-256 from:"
  echo "  https://github.com/actions/runner/releases/tag/v${RUNNER_VERSION}"
  echo "  Current local checksum: $(sha256sum "${ARCHIVE}")"
fi

if [[ ! -f "./config.sh" ]]; then
  tar xzf "./${ARCHIVE}"
fi

TOKEN="${RUNNER_TOKEN:-}"
if [[ -z "${TOKEN}" ]]; then
  read -r -s -p "Enter GitHub runner registration token (hidden): " TOKEN
  echo
fi

CONFIG_ARGS=(
  --url "${REPO_URL}"
  --token "${TOKEN}"
  --name "${RUNNER_NAME}"
  --labels "${RUNNER_LABELS}"
  --work "_work"
  --unattended
  --replace
)

if [[ "${EPHEMERAL}" == "true" ]]; then
  CONFIG_ARGS+=(--ephemeral)
fi

./config.sh "${CONFIG_ARGS[@]}"
unset TOKEN RUNNER_TOKEN

cat <<EOF

Runner configured in: ${INSTALL_DIR}
Labels: ${RUNNER_LABELS}
Ephemeral: ${EPHEMERAL}

Next steps:
  1. Run interactively (recommended for testing):
       cd "${INSTALL_DIR}" && ./run.sh
  2. Or install as a systemd service under your non-root user:
       cd "${INSTALL_DIR}"
       sudo ./svc.sh install "$(id -un)"
       sudo ./svc.sh start
       sudo ./svc.sh status
  Note: For ephemeral runners, wrap './run.sh' in a clean container/VM restart loop.
EOF
