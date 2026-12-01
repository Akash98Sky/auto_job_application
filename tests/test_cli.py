from auto_job_application.__main__ import parse_args


def test_parse_args_search_and_apply() -> None:
    """Verify CLI parses search_and_apply flags."""
    args = parse_args(
        [
            "--workflow",
            "search_and_apply",
            "--query",
            "Python Developer",
            "--limit",
            "3",
            "--max-tabs",
            "2",
        ]
    )
    assert args.workflow == "search_and_apply"
    assert args.query == "Python Developer"
    assert args.limit == 3
    assert args.max_tabs == 2
    assert args.urls == []


def test_parse_args_apply_urls() -> None:
    """Verify CLI parses apply_urls with multiple URLs."""
    args = parse_args(
        [
            "--workflow",
            "apply_urls",
            "--urls",
            "https://example.com/1",
            "https://example.com/2",
        ]
    )
    assert args.workflow == "apply_urls"
    assert args.urls == ["https://example.com/1", "https://example.com/2"]
