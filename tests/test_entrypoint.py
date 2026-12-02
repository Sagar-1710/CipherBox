"""Regression tests for command-line argument handling."""

import pytest

from main import parse_args


def test_default_vault_path_argument():
    args = parse_args([])
    assert args.vault is None


def test_custom_vault_path_argument(tmp_path):
    target = tmp_path / "custom.db"
    args = parse_args(["--vault", str(target)])
    assert args.vault == target


def test_help_text_formats(capsys):
    """A literal % in help text used to raise 'badly formed help string'."""
    with pytest.raises(SystemExit) as exit_info:
        parse_args(["--help"])
    assert exit_info.value.code == 0
    assert "APPDATA" in capsys.readouterr().out
