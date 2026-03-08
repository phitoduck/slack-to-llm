import json

from toon_format import encode

from slack_export.convert import transform_channel, resolve_user


USERS_BY_ID = {
    "U01ALICE": {"real_name": "Alice Smith", "name": "alice", "deleted": False},
    "U02BOB": {"real_name": "Bob Jones", "name": "bob", "deleted": False},
    "U03GONE": {"real_name": "Gone User", "name": "gone", "deleted": True},
    "USLACKBOT": {"real_name": "Slackbot", "name": "slackbot", "deleted": False, "is_bot": True},
}


class TestResolveUser:
    def test_known_user(self):
        assert resolve_user("U01ALICE", USERS_BY_ID) == "alice"

    def test_deleted_user(self):
        assert resolve_user("U03GONE", USERS_BY_ID) == "gone"

    def test_bot_user(self):
        assert resolve_user("USLACKBOT", USERS_BY_ID) == "slackbot"

    def test_unknown_user(self):
        assert resolve_user("U99UNKNOWN", USERS_BY_ID) == "U99UNKNOWN"


class TestTransformChannel:
    def test_basic_messages(self):
        messages = [
            {"type": "message", "user": "U01ALICE", "text": "Hello world", "ts": "1709812345.123456"},
            {"type": "message", "user": "U02BOB", "text": "Hi there", "ts": "1709812400.654321"},
        ]
        result = transform_channel(
            messages=messages,
            channel_name="general",
            channel_id="C01ABCDEF",
            workspace="mycompany",
            users_by_id=USERS_BY_ID,
        )
        assert result["channel"] == "#general"
        assert len(result["messages"]) == 2
        assert result["messages"][0]["user"] == "alice"
        assert result["messages"][0]["text"] == "Hello world"
        assert "mycompany.slack.com" in result["messages"][0]["permalink"]

    def test_field_extraction_drops_extra_fields(self):
        """Only ts, user, text, permalink, thread_ts should be kept."""
        messages = [
            {
                "type": "message",
                "user": "U01ALICE",
                "text": "test",
                "ts": "1709812345.123456",
                "client_msg_id": "xxx-yyy-zzz",
                "team": "T01234",
                "blocks": [{"type": "rich_text"}],
                "reactions": [{"name": "thumbsup"}],
            },
        ]
        result = transform_channel(
            messages=messages,
            channel_name="general",
            channel_id="C01ABCDEF",
            workspace="mycompany",
            users_by_id=USERS_BY_ID,
        )
        msg = result["messages"][0]
        assert set(msg.keys()) == {"ts", "user", "text", "permalink", "thread_ts"}

    def test_thread_flattening(self):
        """Thread replies should be flattened chronologically with thread_ts set."""
        parent_ts = "1709812345.000000"
        messages = [
            {
                "type": "message",
                "user": "U01ALICE",
                "text": "Parent message",
                "ts": parent_ts,
                "thread_ts": parent_ts,
                "reply_count": 2,
                "replies": [
                    {"user": "U02BOB", "ts": "1709812346.000000"},
                    {"user": "U01ALICE", "ts": "1709812347.000000"},
                ],
            },
            {
                "type": "message",
                "user": "U02BOB",
                "text": "Reply 1",
                "ts": "1709812346.000000",
                "thread_ts": parent_ts,
            },
            {
                "type": "message",
                "user": "U01ALICE",
                "text": "Reply 2",
                "ts": "1709812347.000000",
                "thread_ts": parent_ts,
            },
            {
                "type": "message",
                "user": "U02BOB",
                "text": "Separate message",
                "ts": "1709812400.000000",
            },
        ]
        result = transform_channel(
            messages=messages,
            channel_name="eng",
            channel_id="C02GH",
            workspace="co",
            users_by_id=USERS_BY_ID,
        )
        msgs = result["messages"]
        # All 4 messages should be present, in chronological order
        assert len(msgs) == 4
        assert msgs[0]["text"] == "Parent message"
        assert msgs[0]["thread_ts"] == parent_ts  # parent has its own ts as thread_ts
        assert msgs[1]["text"] == "Reply 1"
        assert msgs[1]["thread_ts"] == parent_ts
        assert msgs[2]["text"] == "Reply 2"
        assert msgs[2]["thread_ts"] == parent_ts
        assert msgs[3]["text"] == "Separate message"
        assert msgs[3]["thread_ts"] is None

    def test_chronological_ordering(self):
        """Messages should be sorted by timestamp."""
        messages = [
            {"type": "message", "user": "U02BOB", "text": "Second", "ts": "1709812400.000000"},
            {"type": "message", "user": "U01ALICE", "text": "First", "ts": "1709812345.000000"},
        ]
        result = transform_channel(
            messages=messages,
            channel_name="general",
            channel_id="C01A",
            workspace="co",
            users_by_id=USERS_BY_ID,
        )
        assert result["messages"][0]["text"] == "First"
        assert result["messages"][1]["text"] == "Second"

    def test_user_id_resolution(self):
        """User IDs should be resolved to usernames."""
        messages = [
            {"type": "message", "user": "U01ALICE", "text": "known", "ts": "1.0"},
            {"type": "message", "user": "U99UNKNOWN", "text": "unknown", "ts": "2.0"},
        ]
        result = transform_channel(
            messages=messages,
            channel_name="g",
            channel_id="C01",
            workspace="co",
            users_by_id=USERS_BY_ID,
        )
        assert result["messages"][0]["user"] == "alice"
        assert result["messages"][1]["user"] == "U99UNKNOWN"

    def test_skips_non_message_types(self):
        """Events like channel_join should be skipped."""
        messages = [
            {"type": "message", "user": "U01ALICE", "text": "real msg", "ts": "1.0"},
            {"type": "message", "subtype": "channel_join", "user": "U02BOB", "text": "joined", "ts": "2.0"},
        ]
        result = transform_channel(
            messages=messages,
            channel_name="g",
            channel_id="C01",
            workspace="co",
            users_by_id=USERS_BY_ID,
        )
        assert len(result["messages"]) == 1
        assert result["messages"][0]["text"] == "real msg"

    def test_permalink_for_thread_reply(self):
        """Thread replies should have thread_ts in their permalink."""
        parent_ts = "1709812345.000000"
        messages = [
            {"type": "message", "user": "U01ALICE", "text": "parent", "ts": parent_ts, "thread_ts": parent_ts},
            {"type": "message", "user": "U02BOB", "text": "reply", "ts": "1709812346.000000", "thread_ts": parent_ts},
        ]
        result = transform_channel(
            messages=messages,
            channel_name="eng",
            channel_id="C02GH",
            workspace="co",
            users_by_id=USERS_BY_ID,
        )
        reply = result["messages"][1]
        assert "thread_ts=" in reply["permalink"]
        assert parent_ts in reply["permalink"]

    def test_toon_encoding_roundtrip(self):
        """Transformed output should encode cleanly to TOON tabular format."""
        messages = [
            {"type": "message", "user": "U01ALICE", "text": "Hello", "ts": "1709812345.123456"},
            {"type": "message", "user": "U02BOB", "text": "World", "ts": "1709812400.654321"},
        ]
        result = transform_channel(
            messages=messages,
            channel_name="general",
            channel_id="C01ABCDEF",
            workspace="mycompany",
            users_by_id=USERS_BY_ID,
        )
        toon = encode(result)
        assert "channel: #general" in toon
        # Should use tabular format for messages array
        assert "messages[2]" in toon
        assert "alice" in toon
        assert "Hello" in toon
