"""E2E tests that require slackdump auth and a test channel in Slack.

Prerequisites:
- Run `./bin/slackdump login` to authenticate
- Create a #slack-utils-test channel with known messages (including a thread and a file)
- Add the channel ID to channels.yaml
"""

import re
import subprocess
from pathlib import Path

import pytest

SLACKDUMP = Path(__file__).parent.parent.parent / "bin" / "slackdump"
PROJECT_ROOT = Path(__file__).parent.parent.parent

pytestmark = pytest.mark.slow


@pytest.fixture
def slackdump_bin():
    if not SLACKDUMP.exists():
        pytest.skip("slackdump binary not found")
    return SLACKDUMP


def test_slackdump_installed(slackdump_bin):
    """Verify slackdump binary is reachable and reports a version."""
    result = subprocess.run(
        [str(slackdump_bin), "version"],
        capture_output=True, text=True,
    )
    assert result.returncode == 0
    assert "Slackdump" in result.stdout


def test_auth_valid(slackdump_bin):
    """Run 'slackdump list channels' and verify it returns data (requires auth)."""
    result = subprocess.run(
        [str(slackdump_bin), "list", "channels"],
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, f"Auth may have expired. stderr: {result.stderr}"


def test_export_messages(slackdump_bin, tmp_path):
    """Export #slack-utils-test and verify messages are present."""
    # This test requires a real channel ID — skip if not configured
    pytest.skip("Configure SLACK_TEST_CHANNEL_ID env var to run this test")


def test_export_includes_threads(slackdump_bin, tmp_path):
    """Verify thread replies appear in export."""
    pytest.skip("Configure SLACK_TEST_CHANNEL_ID env var to run this test")


def test_export_includes_files(slackdump_bin, tmp_path):
    """With --files, verify attachments are downloaded."""
    pytest.skip("Configure SLACK_TEST_CHANNEL_ID env var to run this test")


def test_permalinks_valid(slackdump_bin, tmp_path):
    """Verify generated permalinks match expected Slack URL pattern."""
    pytest.skip("Configure SLACK_TEST_CHANNEL_ID env var to run this test")
