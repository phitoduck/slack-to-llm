def make_permalink(
    workspace: str,
    channel_id: str,
    ts: str,
    thread_ts: str | None = None,
) -> str:
    """Construct a Slack permalink from channel ID and message timestamp.

    Slack permalinks follow the pattern:
        https://{workspace}.slack.com/archives/{channel_id}/p{ts_without_dots}

    For threaded messages, query params are appended:
        ?thread_ts={thread_ts}&cid={channel_id}
    """
    p_ts = "p" + ts.replace(".", "")
    url = f"https://{workspace}.slack.com/archives/{channel_id}/{p_ts}"
    if thread_ts is not None:
        url += f"?thread_ts={thread_ts}&cid={channel_id}"
    return url
