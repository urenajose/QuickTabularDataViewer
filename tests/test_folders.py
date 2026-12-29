"""The folder navigator (b) and the messages for a folder with nothing to show."""

import asyncio
import os
import sys

import pytest
from rich.style import Style
from textual.widgets import DataTable, Input, Label, Static

from qtdv.ui import screens
from qtdv.ui.app import QtdvApp
from qtdv.ui.screens import FolderPicker


def run(scenario):
    asyncio.run(scenario())


async def until(pilot, condition):
    """Wait up to 5 seconds for something that happens in the background."""
    for _ in range(100):
        if condition():
            return
        await pilot.pause(0.05)
    raise AssertionError("it did not happen in 5 seconds")


@pytest.fixture
def folder(tmp_path):
    """root (no tables) > data > a.csv, notes.txt, ~$a.xlsx, deep > b.csv; and root > [red]"""
    deep = tmp_path / "root" / "data" / "deep"
    deep.mkdir(parents=True)
    (tmp_path / "root" / "[red]").mkdir()
    (deep.parent / "a.csv").write_text("x,y\n1,2\n")
    (deep.parent / "notes.txt").write_text("no table")
    (deep.parent / "~$a.xlsx").write_bytes(b"")
    (deep / "b.csv").write_text("z\n9\n")
    return tmp_path / "root"


async def open_picker(app, pilot):
    await until(pilot, lambda: "Scanning" not in app.status_message and app.status_message)
    await pilot.press("b")
    await until(pilot, lambda: isinstance(app.screen, FolderPicker) and names(app))
    return app.screen


def names(app):
    return [child.data.path.name for child in app.screen.query_one("#folder-tree").root.children]


def preview(app):
    return str(app.query_one("#preview", Static).render())


def test_a_folder_without_tables_says_so_and_what_to_do(folder):
    async def scenario():
        app = QtdvApp(folder)
        async with app.run_test(size=(140, 45)) as pilot:
            await until(pilot, lambda: "No supported files in this folder" in app.status_message)
            assert "Press b" in preview(app) and ".csv" in preview(app)

    run(scenario)


def test_filters_that_hide_every_file_get_their_own_message(folder):
    async def scenario():
        app = QtdvApp(folder / "data")
        async with app.run_test(size=(140, 45)) as pilot:
            await until(pilot, lambda: "1 of 1" in app.status_message)
            assert "Select a file" in preview(app)
            app.query_one("#search", Input).value = "zzz"
            await until(pilot, lambda: "No files match" in app.status_message)
            assert "filter" in preview(app)
            app.query_one("#search", Input).value = ""
            await until(pilot, lambda: "Select a file" in preview(app))

    run(scenario)


def test_the_title_shows_the_full_path(folder, monkeypatch):
    monkeypatch.chdir(folder)

    async def scenario():
        app = QtdvApp(".")
        async with app.run_test(size=(140, 45)):
            assert app.sub_title == os.path.abspath(folder)

    run(scenario)


def test_the_tree_shows_folders_and_table_files_only(folder):
    async def scenario():
        app = QtdvApp(folder)
        async with app.run_test(size=(140, 45)) as pilot:
            picker = await open_picker(app, pilot)
            assert names(app) == ["[red]", "data"]
            tree = picker.query_one("#folder-tree")
            node = tree.root.children[1]
            assert "[red]" in str(tree.render_label(tree.root.children[0], Style(), Style()))
            await pilot.press("down", "down", "space")  # space opens a branch and stays in the tree
            await until(pilot, lambda: len(node.children) == 2)
            assert [child.data.path.name for child in node.children] == ["deep", "a.csv"]
            assert app.screen is picker

    run(scenario)


def test_enter_on_a_folder_opens_it_in_qtdv(folder):
    async def scenario():
        app = QtdvApp(folder)
        async with app.run_test(size=(140, 45)) as pilot:
            await open_picker(app, pilot)
            await pilot.press("down", "down", "enter")
            await until(pilot, lambda: "1 of 1" in app.status_message)
            assert app.folder == folder / "data" and app.sub_title == str(folder / "data")
            assert [r.name for r in app.shown_files] == ["a.csv"]
            assert app.focused is app.query_one("#files", DataTable)

    run(scenario)


def test_enter_on_a_file_goes_to_its_folder_and_previews_it(folder):
    async def scenario():
        app = QtdvApp(folder)
        async with app.run_test(size=(140, 45)) as pilot:
            picker = await open_picker(app, pilot)
            await pilot.press("down", "down", "space")
            await until(pilot, lambda: picker.query_one("#folder-tree").root.children[1].children)
            await pilot.press("down", "down", "enter")
            await until(pilot, lambda: app.df is not None)
            assert app.folder == folder / "data" and app.current.name == "a.csv"

    run(scenario)


def test_changing_folder_closes_the_open_file(folder):
    async def scenario():
        app = QtdvApp(folder / "data")
        async with app.run_test(size=(140, 45)) as pilot:
            await until(pilot, lambda: app.shown_files)
            await pilot.press("enter")
            await until(pilot, lambda: app.df is not None)
            app.change_folder(folder)
            await until(pilot, lambda: "No supported files" in app.status_message)
            assert app.current is None and app.df is None and app.sub_title == str(folder)

    run(scenario)


def test_a_slow_scan_of_the_previous_folder_is_ignored(folder):
    async def scenario():
        app = QtdvApp(folder / "data")
        async with app.run_test(size=(140, 45)) as pilot:
            await until(pilot, lambda: app.shown_files)
            old_folder, old_records = app.folder, app.records
            app.change_folder(folder)
            await until(pilot, lambda: "No supported files" in app.status_message)
            app._set_records(old_folder, old_records)
            assert app.records == []

    run(scenario)


def test_backspace_goes_up_and_escape_changes_nothing(folder):
    async def scenario():
        app = QtdvApp(folder / "data")
        async with app.run_test(size=(140, 45)) as pilot:
            picker = await open_picker(app, pilot)
            await pilot.press("backspace")
            await until(pilot, lambda: names(app) == ["[red]", "data"])
            assert picker.query_one("#folder-path", Input).value == str(folder)
            await pilot.press("escape")
            await pilot.pause()
            assert not isinstance(app.screen, FolderPicker) and app.folder == folder / "data"

    run(scenario)


def test_a_typed_path_moves_the_tree_and_a_wrong_one_says_so(folder):
    async def scenario():
        app = QtdvApp(folder)
        async with app.run_test(size=(140, 45)) as pilot:
            picker = await open_picker(app, pilot)
            box = picker.query_one("#folder-path", Input)
            box.focus()
            box.value = str(folder / "nope")
            await pilot.press("enter")
            await pilot.pause()
            assert "Cannot open" in str(picker.query_one("#folder-error", Label).render())
            box.value = f'"{folder / "data"}"'  # Windows' "Copy as path" adds the quotes
            await pilot.press("enter")
            await until(pilot, lambda: names(app) == ["deep", "a.csv"])
            assert app.focused is picker.query_one("#folder-tree")

    run(scenario)


def test_d_goes_to_the_next_drive_on_windows(folder, tmp_path, monkeypatch):
    other = tmp_path / "other"
    (other / "inside").mkdir(parents=True)
    monkeypatch.setattr(screens, "list_drives", lambda: [str(folder), str(other)])

    async def scenario():
        app = QtdvApp(folder)
        async with app.run_test(size=(140, 45)) as pilot:
            await open_picker(app, pilot)
            await pilot.press("d", "d")  # the first drive in the list, then the second
            await until(pilot, lambda: names(app) == ["inside"])

    run(scenario)


def test_list_drives_matches_the_system():
    assert bool(screens.list_drives()) == (sys.platform == "win32")
