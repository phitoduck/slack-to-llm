"""E2E tests for sync idempotency guarantees.

These tests verify that re-running sync does not reprocess old data.

Prerequisites:
- Run `./bin/slackdump login` to authenticate
- Create a #slack-utils-test channel
- Add the channel ID to channels.yaml
"""

from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).parent.parent.parent

pytestmark = pytest.mark.slow


def test_no_redownload_on_resync():
    """Run sync twice with no new messages. TOON output should be unchanged."""
    pytest.skip("Requires slackdump auth and test channel — run manually")


def test_incremental_new_messages():
    """Post a new message, re-sync. Only the new message should be added."""
    pytest.skip("Requires slackdump auth and test channel — run manually")


def test_incremental_thread_reply():
    """Post a thread reply, re-sync. Reply should appear under parent."""
    pytest.skip("Requires slackdump auth and test channel — run manually")


def test_no_duplicate_attachments():
    """Re-sync with --files. Attachments should not be re-downloaded."""
    pytest.skip("Requires slackdump auth and test channel — run manually")
