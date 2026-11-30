import importlib.machinery
import importlib.util
import json
import subprocess
import threading
import time
from pathlib import Path

import pytest

SCRIPT_PATH = (
    Path(__file__).parent.parent
    / "home"
    / "dot_config"
    / "tmux"
    / "packages"
    / "claude"
    / "executable_claude-credits"
)


def load_module():
    loader = importlib.machinery.SourceFileLoader("claude_credits", str(SCRIPT_PATH))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def usage_response(five_hour=24.4, seven_day=10.0):
    return {
        "five_hour": {"utilization": five_hour, "resets_at": "2026-01-01T00:00:00Z"},
        "seven_day": {"utilization": seven_day, "resets_at": "2026-01-07T00:00:00Z"},
        "seven_day_opus": None,
    }


class FakeResponse:
    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None

    def read(self):
        return self.body


def test_formats_most_constrained_window_for_tmux():
    module = load_module()

    assert module.format_usage({"five_hour": 20.0, "seven_day": 85.4}) == "85%"
    assert module.format_usage({"five_hour": 61.6, "seven_day": 3.0}) == "62%"


@pytest.mark.parametrize(
    ("output", "expected"),
    [
        ("79%", "low"),
        ("80%", "medium"),
        ("99%", "medium"),
        ("100%", "high"),
        ("Claude unavailable", "low"),
    ],
)
def test_selects_status_at_usage_boundaries(output, expected):
    module = load_module()

    assert module._status_for_output(output, lambda _option: None) == expected


def test_formats_package_colors_from_option_values():
    module = load_module()
    options = {
        "@claude_medium_thresh": "70",
        "@claude_high_thresh": "90",
        "@claude_low_fg_color": "low-fg",
        "@claude_medium_fg_color": "medium-fg",
        "@claude_high_fg_color": "high-fg",
        "@claude_low_bg_color": "low-bg",
        "@claude_medium_bg_color": "medium-bg",
        "@claude_high_bg_color": "high-bg",
    }

    assert module._format_output("80%", "fg-color", options.get) == "medium-fg"
    assert module._format_output("100%", "bg-color", options.get) == "high-bg"
    assert (
        module._format_output("Claude unavailable", "fg-color", options.get)
        == "low-fg"
    )


def test_load_access_token_reads_keychain():
    module = load_module()
    calls = []
    credentials = {"claudeAiOauth": {"accessToken": "token", "refreshToken": "r"}}

    def run(*args, **kwargs):
        calls.append((args, kwargs))
        return subprocess.CompletedProcess(args[0], 0, json.dumps(credentials))

    assert module.load_access_token(run) == "token"
    args, kwargs = calls[0]
    assert args == (
        ["security", "find-generic-password", "-s", "Claude Code-credentials", "-w"],
    )
    assert kwargs["check"] is True


def test_fetch_usage_sends_oauth_headers():
    module = load_module()
    requests = []

    def open_url(request, timeout):
        requests.append((request, timeout))
        return FakeResponse(json.dumps(usage_response()).encode())

    assert module.fetch_usage("token", open_url) == usage_response()
    request, timeout = requests[0]
    assert request.full_url == "https://api.anthropic.com/api/oauth/usage"
    assert request.get_header("Authorization") == "Bearer token"
    assert request.get_header("Anthropic-beta") == "oauth-2025-04-20"
    assert timeout == 5.0


def test_returns_fresh_cached_usage_without_refresh():
    module = load_module()
    refreshes = []

    assert (
        module.get_output(
            clock=lambda: 400.0,
            read_cache=lambda: (200.0, {"five_hour": 24.4, "seven_day": 10.0}),
            write_cache=lambda _timestamp, _usage: None,
            load_access_token=lambda: "token",
            fetch_usage=lambda token: refreshes.append(token),
        )
        == "24%"
    )
    assert refreshes == []


def test_refreshes_stale_cache_and_writes_minimal_usage():
    module = load_module()
    saved_entries = []

    assert (
        module.get_output(
            clock=lambda: 400.0,
            read_cache=lambda: (1.0, {"five_hour": 50.0, "seven_day": 50.0}),
            write_cache=lambda timestamp, usage: saved_entries.append(
                (timestamp, usage)
            ),
            load_access_token=lambda: "token",
            fetch_usage=lambda _token: usage_response(),
        )
        == "24%"
    )
    assert saved_entries == [(400.0, {"five_hour": 24.4, "seven_day": 10.0})]


def test_failed_refresh_keeps_stale_usage_and_records_attempt():
    module = load_module()
    saved_entries = []
    stale_usage = {"five_hour": 24.4, "seven_day": 10.0}

    assert (
        module.get_output(
            clock=lambda: 400.0,
            read_cache=lambda: (1.0, stale_usage),
            write_cache=lambda timestamp, usage: saved_entries.append(
                (timestamp, usage)
            ),
            load_access_token=lambda: "token",
            fetch_usage=lambda _token: (_ for _ in ()).throw(OSError("429")),
        )
        == "24%"
    )
    # The attempt time is saved so the next status refresh waits out the TTL
    # instead of hitting a rate-limited API again.
    assert saved_entries == [(400.0, stale_usage)]


def test_failed_refresh_without_cache_records_unavailable_attempt():
    module = load_module()
    saved_entries = []

    assert (
        module.get_output(
            clock=lambda: 400.0,
            read_cache=lambda: None,
            write_cache=lambda timestamp, usage: saved_entries.append(
                (timestamp, usage)
            ),
            load_access_token=lambda: "token",
            fetch_usage=lambda _token: (_ for _ in ()).throw(OSError("429")),
        )
        == "Claude unavailable"
    )
    assert saved_entries == [(400.0, None)]


def test_recent_failed_attempt_skips_refresh():
    module = load_module()
    refreshes = []

    assert (
        module.get_output(
            clock=lambda: 400.0,
            read_cache=lambda: (200.0, None),
            write_cache=lambda _timestamp, _usage: None,
            load_access_token=lambda: "token",
            fetch_usage=lambda token: refreshes.append(token),
        )
        == "Claude unavailable"
    )
    assert refreshes == []


def test_cache_write_failure_still_shows_fresh_usage():
    module = load_module()

    assert (
        module.get_output(
            clock=lambda: 400.0,
            read_cache=lambda: None,
            write_cache=lambda _timestamp, _usage: (_ for _ in ()).throw(
                OSError("read-only")
            ),
            load_access_token=lambda: "token",
            fetch_usage=lambda _token: usage_response(),
        )
        == "24%"
    )


def test_cache_file_round_trip(tmp_path):
    module = load_module()
    cache_path = tmp_path / "claude-credits.json"
    usage = {"five_hour": 24.4, "seven_day": 10.0}

    module.write_cache(cache_path, 123.0, usage)

    assert module.read_cache(cache_path) == (123.0, usage)


def test_cache_file_round_trips_failed_attempt(tmp_path):
    module = load_module()
    cache_path = tmp_path / "claude-credits.json"

    module.write_cache(cache_path, 123.0, None)

    assert module.read_cache(cache_path) == (123.0, None)


def test_cache_write_replaces_file_without_leftovers(tmp_path):
    module = load_module()
    cache_path = tmp_path / "claude-credits.json"

    module.write_cache(cache_path, 1.0, {"five_hour": 100.0, "seven_day": 100.0})
    module.write_cache(cache_path, 2.0, {"five_hour": 4.0, "seven_day": 1.0})

    assert json.loads(cache_path.read_text())["timestamp"] == 2.0
    assert sorted(path.name for path in tmp_path.iterdir()) == [
        "claude-credits.json"
    ]


def test_concurrent_runs_refresh_once(tmp_path):
    module = load_module()
    cache_path = tmp_path / "claude-credits.json"
    fetches = []
    outputs = []

    def slow_fetch(_token):
        fetches.append(1)
        time.sleep(0.2)
        return usage_response()

    def run_main():
        module.main(
            cache_path=cache_path,
            clock=lambda: 400.0,
            load_access_token=lambda: "token",
            fetch_usage=slow_fetch,
            print_output=outputs.append,
        )

    threads = [threading.Thread(target=run_main) for _ in range(3)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(fetches) == 1
    assert outputs == ["24%", "24%", "24%"]


def test_main_prints_clean_unavailable_status_when_usage_is_missing(tmp_path):
    module = load_module()
    output = []

    assert (
        module.main(
            cache_path=tmp_path / "claude-credits.json",
            clock=lambda: 400.0,
            load_access_token=lambda: (_ for _ in ()).throw(
                subprocess.CalledProcessError(44, "security")
            ),
            print_output=output.append,
        )
        == 0
    )
    assert output == ["Claude unavailable"]


def test_rejects_invalid_utilization():
    module = load_module()

    with pytest.raises(TypeError, match="five_hour utilization is invalid"):
        module._cacheable_usage(usage_response(five_hour="24"))
