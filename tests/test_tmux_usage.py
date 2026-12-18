import importlib.machinery
import importlib.util
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "home/dot_config/tmux/packages/usage/executable_usage-status"
loader = importlib.machinery.SourceFileLoader("usage_status", str(SCRIPT))
spec = importlib.util.spec_from_loader(loader.name, loader)
usage = importlib.util.module_from_spec(spec)
loader.exec_module(usage)


def test_compact_and_highest_usage():
    values = [("kiro", "42%"), ("codex", "?"), ("claude", "89%")]
    assert usage.render("compact", values) == " 󰚩 42% · 󰅩 ? · ✻ 89% "
    assert usage.render("highest", values) == " ✻ 89% "
    assert usage.render("highest", [("codex", "?")]) == " 󰅩 ? "


@pytest.mark.parametrize("value, expected", [("12%\n", "12%"), ("unavailable\n", "?")])
def test_provider_output(monkeypatch, value, expected):
    monkeypatch.setattr(usage.subprocess, "run", lambda *args, **kwargs: subprocess.CompletedProcess(args, 0, value))
    assert usage.read_usage("codex") == ("codex", expected)


def test_provider_flags_render_independently(tmp_path):
    config = tmp_path / "chezmoi.toml"
    config.write_text('[data]\nprofile = "work"\nenable_kiro = false\nenable_codex = true\nenable_claude = true\n')
    template = ROOT / "home/dot_config/tmux/tmux.conf.tmpl"
    result = subprocess.run(
        ["chezmoi", "--config", str(config), "execute-template", "--file", str(template)],
        capture_output=True, text=True, check=True,
    ).stdout
    assert 'source-file "~/.config/tmux/packages/kiro/kiro.conf"' not in result
    assert 'source-file "~/.config/tmux/packages/codex/codex.conf"' in result
    assert 'source-file "~/.config/tmux/packages/claude/claude.conf"' in result
    assert "usage-status compact codex claude" in result
    assert "kiro-cli chat" not in result


@pytest.mark.parametrize("enabled", ["kiro", "codex", "claude", "copilot", None])
def test_provider_flags_control_brew_and_managed_config(tmp_path, enabled):
    config = tmp_path / "chezmoi.toml"
    flags = "".join(f"enable_{name} = {str(name == enabled).lower()}\n" for name in ("kiro", "codex", "claude", "copilot"))
    config.write_text('[data]\nprofile = "work"\n' + flags)

    def render(path):
        return subprocess.run(
            ["chezmoi", "--config", str(config), "execute-template", "--file", str(ROOT / path)],
            capture_output=True, text=True, check=True,
        ).stdout

    brew = render("home/dot_Brewfile.tmpl")
    ignored = render("home/.chezmoiignore.tmpl").splitlines()
    aliases = render("home/dot_oh-my-zsh/custom/aliases.zsh.tmpl")
    worktrees = render("home/dot_oh-my-zsh/custom/git-worktrees.zsh.tmpl")
    for name, cask in (("kiro", "kiro-cli"), ("codex", "codex"), ("claude", "claude-code"), ("copilot", "copilot-cli")):
        assert (f'cask "{cask}"' in brew) == (enabled == name)
        assert (f".config/tmux/packages/{name}" in ignored) == (enabled != name)
    assert (".claude" in ignored) == (enabled != "claude")
    assert (".config/nvim/lua/plugins/ai.lua" in ignored) == (enabled != "kiro")
    assert ('alias_if ki="kiro-cli"' in aliases) == (enabled == "kiro")
    assert ('alias_if co="copilot"' in aliases) == (enabled == "copilot")
    assert ('alias_if cl="claude"' in aliases) == (enabled == "claude")
    assert ('alias_if cx="codex"' in aliases) == (enabled == "codex")
    command = {"kiro": "kiro-cli chat", "codex": "codex", "claude": "claude", "copilot": "copilot", None: ""}[enabled]
    assert f'${{GIT_WORKTREE_AGENT_COMMAND-{command}}}' in worktrees
    tmux = render("home/dot_config/tmux/tmux.conf.tmpl")
    assert "bind K split-window" not in tmux
    assert "bind C-k split-window" not in tmux
    for name in ("kiro", "codex", "claude", "copilot"):
        assert (f'packages/{name}/{name}.conf"' in tmux) == (enabled == name)


@pytest.mark.parametrize("profile", ["work", "personal"])
def test_missing_provider_flags_default_to_disabled(tmp_path, profile):
    config = tmp_path / "chezmoi.toml"
    config.write_text(f'[data]\nprofile = "{profile}"\n')
    for path in ("home/dot_Brewfile.tmpl", "home/dot_config/tmux/tmux.conf.tmpl"):
        result = subprocess.run(
            ["chezmoi", "--config", str(config), "execute-template", "--file", str(ROOT / path)],
            capture_output=True, text=True, check=True,
        ).stdout
        for name in ("kiro-cli", 'cask "codex"', "claude-code", "copilot-cli"):
            assert name not in result
        if path.endswith("tmux.conf.tmpl"):
            assert "usage-status compact" not in result


def test_brew_install_script_tracks_rendered_provider_selection(tmp_path):
    config = tmp_path / "chezmoi.toml"
    hashes = []
    for enabled in (False, True):
        config.write_text(f'[data]\nprofile = "work"\nenable_codex = {str(enabled).lower()}\n')
        result = subprocess.run(
            ["chezmoi", "--config", str(config), "execute-template", "--file",
             str(ROOT / "home/.chezmoiscripts/darwin/run_onchange_install_packages.sh.tmpl")],
            capture_output=True, text=True, check=True,
        )
        hashes.append(result.stdout.splitlines()[2])
    assert hashes[0] != hashes[1]
