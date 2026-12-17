import importlib.machinery
import importlib.util
import json
import threading
import time
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "home/dot_config/tmux/packages/codex/executable_codex-credits"
loader = importlib.machinery.SourceFileLoader("codex_credits", str(SCRIPT))
spec = importlib.util.spec_from_loader(loader.name, loader)
module = importlib.util.module_from_spec(spec)
loader.exec_module(module)


def response(primary=20, secondary=85):
    return {"rate_limit": {"primary_window": {"used_percent": primary},
                           "secondary_window": {"used_percent": secondary}}}


def test_windows_and_colors():
    assert module.format_usage(module._cacheable_usage(response())) == "85%"
    assert module.format_usage(module._cacheable_usage({"rate_limit": {
        "primary_window": {"used_percent": 42}, "secondary_window": None}})) == "42%"
    assert module._status_for_output("79%", lambda _: None) == "low"
    assert module._status_for_output("80%", lambda _: None) == "medium"
    assert module._status_for_output("100%", lambda _: None) == "high"
    assert module._format_output("80%", "fg-color", {"@codex_medium_fg_color": "yellow"}.get) == "yellow"


@pytest.mark.parametrize("value", [None, True, "80", float("nan")])
def test_invalid_usage(value):
    with pytest.raises(TypeError):
        module._cacheable_usage(response(primary=value))


def test_credentials_and_request(tmp_path):
    path = tmp_path / "auth.json"
    path.write_text(json.dumps({"tokens": {"access_token": "secret", "account_id": "account"}}))
    credentials = module.load_access_token(path)
    calls = []

    class Response:
        def __enter__(self): return self
        def __exit__(self, *_args): return None
        def read(self): return json.dumps(response()).encode()

    def open_url(request, timeout):
        calls.append((request, timeout))
        return Response()

    assert module.fetch_usage(credentials, open_url) == response()
    request, timeout = calls[0]
    assert request.full_url == "https://chatgpt.com/backend-api/wham/usage"
    assert request.get_header("Authorization") == "Bearer secret"
    assert request.get_header("Chatgpt-account-id") == "account"
    assert timeout == 5.0


def test_cache_and_failed_refresh(tmp_path):
    path = tmp_path / "cache.json"
    module.write_cache(path, 1, {"used_percent": 55.0})
    assert module.read_cache(path) == (1.0, {"used_percent": 55.0})
    saved = []
    result = module.get_output(clock=lambda: 400, read_cache=lambda: module.read_cache(path),
        write_cache=lambda *args: saved.append(args), load_access_token=lambda: ("a", None),
        fetch_usage=lambda _: (_ for _ in ()).throw(OSError("offline")))
    assert result == "55%"
    assert saved == [(400, {"used_percent": 55.0})]


def test_concurrent_refreshes_share_cache(tmp_path):
    calls, outputs = [], []
    def fetch(_credentials):
        calls.append(1)
        time.sleep(0.1)
        return response()
    def run():
        module.main(cache_path=tmp_path / "cache.json", clock=lambda: 400,
            load_access_token=lambda: ("a", None), fetch_usage=fetch, print_output=outputs.append)
    threads = [threading.Thread(target=run) for _ in range(3)]
    for thread in threads: thread.start()
    for thread in threads: thread.join()
    assert calls == [1]
    assert outputs == ["85%"] * 3
