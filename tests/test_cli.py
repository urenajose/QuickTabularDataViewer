import subprocess
import sys

import pytest

from qtdv import __version__
from qtdv.cli import main, parse_args
from qtdv.scanner import ALL_LEVELS


def test_defaults_are_current_folder_and_depth_zero():
    args = parse_args([])
    assert args.folder == "." and args.depth == 0


def test_folder_and_depth_are_read():
    args = parse_args(["some/folder", "-r", "3"])
    assert args.folder == "some/folder" and args.depth == 3


def test_negative_depth_is_rejected():
    with pytest.raises(SystemExit):
        parse_args(["-r", "-1"])


def test_non_number_depth_is_rejected():
    with pytest.raises(SystemExit):
        parse_args(["-r", "abc"])


def test_missing_folder_returns_error_code(tmp_path, capsys):
    assert main([str(tmp_path / "nope")]) == 2
    assert "not a folder" in capsys.readouterr().err.lower()


@pytest.mark.parametrize("flags", [["-ra"], ["-r", "a"], ["-r", "all"], ["--depth", "ALL"]])
def test_a_means_all_levels(flags):
    assert parse_args(flags).depth == ALL_LEVELS


def test_all_levels_is_larger_than_any_real_folder_depth():
    assert ALL_LEVELS > 1000


def test_version_is_printed(capsys):
    with pytest.raises(SystemExit) as stop:
        parse_args(["--version"])
    assert stop.value.code == 0
    assert capsys.readouterr().out.strip() == f"qtdv {__version__}"


def test_python_dash_m_starts_the_command_line():  # Briefcase starts the app this way
    result = subprocess.run([sys.executable, "-m", "qtdv", "--version"], capture_output=True, text=True, timeout=60)
    assert result.returncode == 0 and __version__ in result.stdout
