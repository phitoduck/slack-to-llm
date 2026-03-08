"""Convert slackdump JSON export to TOON format with Slack permalinks."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml
from toon_format import encode

from slack_export.permalink import make_permalink

# Subtypes that are system events, not real user messages
SKIP_SUBTYPES = {
    "channel_join",
    "channel_leave",
    "channel_topic",
    "channel_purpose",
    "channel_name",
    "channel_archive",
    "channel_unarchive",
    "pinned_item",
    "unpinned_item",
    "bot_add",
    "bot_remove",
    "file_comment",
    "group_join",
    "group_leave",
    "group_topic",
    "group_purpose",
    "group_name",
    "group_archive",
    "group_unarchive",
}


def resolve_user(user_id: str, users_by_id: dict) -> str:
    """Resolve a Slack user ID to a username. Falls back to the raw ID."""
    user = users_by_id.get(user_id)
    if user is None:
        return user_id
    return user.get("name", user_id)


def transform_channel(
    messages: list[dict],
    channel_name: str,
    channel_id: str,
    workspace: str,
    users_by_id: dict,
) -> dict:
    """Transform raw Slack export messages into a clean structure for TOON encoding.

    - Resolves user IDs to usernames
    - Constructs permalinks
    - Extracts only relevant fields (ts, user, text, permalink, thread_ts)
    - Sorts chronologically
    - Skips system event subtypes
    """
    transformed = []
    for msg in messages:
        if msg.get("type") != "message":
            continue
        if msg.get("subtype") in SKIP_SUBTYPES:
            continue

        ts = msg.get("ts", "")
        thread_ts = msg.get("thread_ts")

        # A parent message has thread_ts == ts; only treat as "threaded" for
        # permalink purposes when it's a reply (thread_ts != ts)
        is_reply = thread_ts is not None and thread_ts != ts
        permalink = make_permalink(
            workspace, channel_id, ts,
            thread_ts=thread_ts if is_reply else None,
        )

        transformed.append({
            "ts": ts,
            "user": resolve_user(msg.get("user", ""), users_by_id),
            "text": msg.get("text", ""),
            "permalink": permalink,
            "thread_ts": thread_ts if thread_ts else None,
        })

    transformed.sort(key=lambda m: m["ts"])

    return {
        "channel": f"#{channel_name}",
        "messages": transformed,
    }


def load_users(export_dir: Path) -> dict:
    """Load users.json from a Slack export and return a {user_id: user} dict."""
    users_file = export_dir / "users.json"
    if not users_file.exists():
        return {}
    with open(users_file) as f:
        users = json.load(f)
    return {u["id"]: u for u in users}


def load_channel_messages(channel_dir: Path) -> list[dict]:
    """Load all messages from a channel directory (one JSON file per day)."""
    messages = []
    for json_file in sorted(channel_dir.glob("*.json")):
        with open(json_file) as f:
            messages.extend(json.load(f))
    return messages


def load_channels_config(config_path: Path) -> dict:
    """Load channels.yaml configuration."""
    with open(config_path) as f:
        return yaml.safe_load(f)


def convert_export(
    export_dir: Path,
    output_dir: Path,
    config_path: Path,
) -> None:
    """Convert a full Slack JSON export to TOON files.

    Reads channels.yaml for workspace name and channel list,
    processes each channel directory in the export, writes TOON output.
    """
    config = load_channels_config(config_path)
    workspace = config.get("workspace", "unknown")
    users_by_id = load_users(export_dir)

    # Build lookup from channel name to channel config
    all_channels = config.get("channels", []) + config.get("dms", [])
    channel_lookup = {ch["name"]: ch for ch in all_channels}

    output_dir.mkdir(parents=True, exist_ok=True)

    # Process each channel directory in the export
    for channel_dir in sorted(export_dir.iterdir()):
        if not channel_dir.is_dir():
            continue
        channel_name = channel_dir.name

        # If we have a config, only process channels listed in it
        if channel_lookup and channel_name not in channel_lookup:
            continue

        channel_config = channel_lookup.get(channel_name, {})
        channel_id = channel_config.get("id", channel_name)

        messages = load_channel_messages(channel_dir)
        if not messages:
            continue

        result = transform_channel(
            messages=messages,
            channel_name=channel_name,
            channel_id=channel_id,
            workspace=workspace,
            users_by_id=users_by_id,
        )

        toon_path = output_dir / f"{channel_name}.toon"
        toon_path.write_text(encode(result) + "\n")


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Convert Slack JSON export to TOON format")
    parser.add_argument("--workspace", help="Workspace name (overrides channels.yaml)")
    parser.add_argument("--export-dir", required=True, help="Path to Slack JSON export directory")
    parser.add_argument("--output-dir", required=True, help="Path to write TOON output files")
    parser.add_argument("--config", default="channels.yaml", help="Path to channels.yaml config")
    args = parser.parse_args()

    export_dir = Path(args.export_dir)
    output_dir = Path(args.output_dir)
    config_path = Path(args.config)

    if not export_dir.exists():
        print(f"Error: export directory not found: {export_dir}", file=sys.stderr)
        sys.exit(1)

    if not config_path.exists():
        print(f"Error: config file not found: {config_path}", file=sys.stderr)
        sys.exit(1)

    convert_export(export_dir, output_dir, config_path)


if __name__ == "__main__":
    main()
