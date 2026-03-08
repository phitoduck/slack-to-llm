#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

SLACKDUMP="./bin/slackdump"
CONFIG="./channels.yaml"
ARCHIVE_DIR="./archive"
EXPORT_DIR="./export"
TOON_DIR="./toon"

# Parse flags
FILES_FLAG="-files=false"
for arg in "$@"; do
    case "$arg" in
        --with-files)
            FILES_FLAG="-files"
            ;;
        --help|-h)
            echo "Usage: ./sync.sh [--with-files]"
            echo ""
            echo "Sync Slack messages to TOON format."
            echo ""
            echo "Options:"
            echo "  --with-files    Download file attachments"
            echo "  --help, -h      Show this help"
            exit 0
            ;;
        *)
            echo "Unknown flag: $arg" >&2
            exit 1
            ;;
    esac
done

# Check prerequisites
if [[ ! -x "$SLACKDUMP" ]]; then
    echo "Error: slackdump not found at $SLACKDUMP" >&2
    echo "Download it from https://github.com/rusq/slackdump/releases" >&2
    exit 1
fi

if [[ ! -f "$CONFIG" ]]; then
    echo "Error: channels.yaml not found" >&2
    exit 1
fi

if ! command -v uv &>/dev/null; then
    echo "Error: uv not found. Install it from https://docs.astral.sh/uv/" >&2
    exit 1
fi

# Read workspace and channel IDs from config
WORKSPACE=$(uv run python -c "
import yaml
with open('$CONFIG') as f:
    config = yaml.safe_load(f)
print(config.get('workspace', 'unknown'))
")

# Collect channel/DM IDs
CHANNEL_IDS=$(uv run python -c "
import yaml
with open('$CONFIG') as f:
    config = yaml.safe_load(f)
ids = []
for ch in config.get('channels', []):
    ids.append(ch['id'])
for dm in config.get('dms', []):
    ids.append(dm['id'])
print(' '.join(ids))
")

if [[ -z "$CHANNEL_IDS" ]]; then
    echo "Error: no channels or DMs configured in $CONFIG" >&2
    exit 1
fi

echo "=== Slack Sync ==="
echo "Workspace: $WORKSPACE"
echo "Channels: $CHANNEL_IDS"
echo ""

# Step 1: Archive — incrementally fetch messages into SQLite database
echo "--- Step 1: Archive (incremental fetch) ---"
mkdir -p "$ARCHIVE_DIR"

# Build the slackdump archive command with all channel IDs
ARCHIVE_CMD=("$SLACKDUMP" archive -o "$ARCHIVE_DIR" "$FILES_FLAG" -y)
for cid in $CHANNEL_IDS; do
    ARCHIVE_CMD+=("$cid")
done

"${ARCHIVE_CMD[@]}"
echo ""

# Step 2: Convert archive to Slack JSON export format
echo "--- Step 2: Convert to JSON export ---"
rm -rf "$EXPORT_DIR"
mkdir -p "$EXPORT_DIR"
"$SLACKDUMP" convert -f export -o "$EXPORT_DIR" "$FILES_FLAG" "$ARCHIVE_DIR"
echo ""

# Step 3: Convert JSON export to TOON format with permalinks
echo "--- Step 3: Convert to TOON ---"
uv run python -m slack_export.convert \
    --export-dir "$EXPORT_DIR" \
    --output-dir "$TOON_DIR" \
    --config "$CONFIG"
echo ""

echo "=== Done ==="
echo "TOON files written to $TOON_DIR/"
ls -la "$TOON_DIR/"
