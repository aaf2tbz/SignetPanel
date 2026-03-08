#!/bin/bash
# GreptileWatcher - Auto-fix Greptile PR comments via Claude Code
# Double-click to start watching!

cd "$(dirname "$0")"

# Activate venv
if [ ! -d ".venv" ]; then
    echo "Run ./setup.command first!"
    read -p ""
    exit 1
fi
source .venv/bin/activate

# Load config
if [ -f config.env ]; then
    set -a; source config.env; set +a
fi

echo "========================================="
echo "  Greptile Watcher"
echo "========================================="
echo ""

REPO="${1:-${SIGNET_REPO:-Signet-AI/signetai}}"
POLL="${2:-${GREPTILE_POLL:-900}}"

echo "  Repo: $REPO"
echo "  User: ${GITHUB_USER:-(not set!)}"
echo "  Poll: ${POLL}s"
echo ""

python3 greptile_watcher.py --repo "$REPO" --poll "$POLL"

echo ""
echo "Watcher stopped. Close this window."
read -p ""
