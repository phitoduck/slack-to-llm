from slack_export.permalink import make_permalink


def test_basic_permalink():
    url = make_permalink("mycompany", "C01ABCDEF", "1709812345.123456")
    assert url == "https://mycompany.slack.com/archives/C01ABCDEF/p1709812345123456"


def test_permalink_strips_dots():
    """The timestamp dot must be removed to form the Slack URL."""
    url = make_permalink("acme", "C99ZZZZZZ", "1600000000.000100")
    assert url == "https://acme.slack.com/archives/C99ZZZZZZ/p1600000000000100"


def test_thread_permalink():
    url = make_permalink(
        "mycompany",
        "C01ABCDEF",
        "1709812400.654321",
        thread_ts="1709812345.123456",
    )
    assert url == (
        "https://mycompany.slack.com/archives/C01ABCDEF/p1709812400654321"
        "?thread_ts=1709812345.123456&cid=C01ABCDEF"
    )


def test_thread_permalink_no_thread_ts():
    """When thread_ts is None, no query params are added."""
    url = make_permalink("acme", "C01ABCDEF", "1709812345.123456", thread_ts=None)
    assert "?" not in url


def test_workspace_name_substitution():
    """Different workspace names produce different base URLs."""
    url1 = make_permalink("alpha", "C01A", "1000000000.000000")
    url2 = make_permalink("beta", "C01A", "1000000000.000000")
    assert "alpha.slack.com" in url1
    assert "beta.slack.com" in url2
    assert url1 != url2
