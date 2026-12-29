"""Pop-up screens for qtdv."""

from __future__ import annotations

import os
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import DirectoryTree, Input, Label, SelectionList

from qtdv.profiler import MAX_PREVIEW_ROWS, resolve_row_counts
from qtdv.scanner import is_supported


class ConfirmLargeFile(ModalScreen[bool]):
    """Ask before loading a file over the 50 MB limit. ``y`` loads it, ``n`` or Escape cancels."""

    BINDINGS = [
        ("y", "answer(True)", "Load anyway"),
        ("n", "answer(False)", "Cancel"),
        ("escape", "answer(False)", "Cancel"),
    ]

    def __init__(self, size_bytes: int) -> None:
        super().__init__()
        self.size_mb = size_bytes / (1024 * 1024)

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Label(f"Large file ({self.size_mb:,.1f} MB). Load anyway?")
            yield Label("Press y to load, n to cancel")

    def action_answer(self, answer: bool) -> None:
        self.dismiss(answer)


class _Checklist(SelectionList[str]):
    """A checklist where Space toggles an item and Enter applies the choice.

    The built-in list uses Enter to toggle, which would leave the pop-up open.
    """

    BINDINGS = [("enter", "apply", "Apply")]

    def action_apply(self) -> None:
        self.screen.action_confirm()


@dataclass(frozen=True)
class ViewChoice:
    """What the Columns / Rows menu returns."""

    columns: list[str]  # checked names in table order; [] means "use the default view"
    head_rows: int
    tail_rows: int


class ColumnPicker(ModalScreen["ViewChoice | None"]):
    """Columns / Rows menu: a checkbox list of column names and the Head / Tail row counts.

    Enter applies, Escape cancels. Returns a ``ViewChoice``, or ``None`` when cancelled.
    The row boxes take a whole number or ``max``; a bad entry keeps the menu open with a message.
    """

    BINDINGS = [("enter", "confirm", "Apply"), ("escape", "cancel", "Cancel")]

    def __init__(self, all_columns: list[str], checked: set[str], head_rows: int = 10, tail_rows: int = 10) -> None:
        super().__init__()
        self.all_columns = all_columns
        self.checked = checked
        self.head_rows = head_rows
        self.tail_rows = tail_rows

    def compose(self) -> ComposeResult:
        with Vertical(id="picker"):
            yield Label("Columns (space = toggle, Tab = next box, Enter = apply, Esc = cancel)")
            # Text(...) so names such as [/] are shown literally instead of read as markup
            yield _Checklist(*[(Text(name), name, name in self.checked) for name in self.all_columns])
            yield Label(f"Rows to show: a number, or max (up to {MAX_PREVIEW_ROWS:,})")
            with Horizontal(id="picker-rows"):
                yield Label("Head")
                yield Input(str(self.head_rows), id="head-rows", restrict=r"[0-9A-Za-z]*", max_length=6)
                yield Label("Tail")
                yield Input(str(self.tail_rows), id="tail-rows", restrict=r"[0-9A-Za-z]*", max_length=6)
            yield Label("", id="picker-error")

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        self.action_confirm()

    def action_confirm(self) -> None:
        try:
            head, tail = resolve_row_counts(self.query_one("#head-rows", Input).value, self.query_one("#tail-rows", Input).value)
        except ValueError as exc:
            self.query_one("#picker-error", Label).update(Text(str(exc), style="bold red"))
            return
        chosen = set(self.query_one(_Checklist).selected)
        self.dismiss(ViewChoice([name for name in self.all_columns if name in chosen], head, tail))

    def action_cancel(self) -> None:
        self.dismiss(None)


def list_drives() -> list[str]:
    """Windows drives such as ``C:\\``. Other systems have one tree, so the list is empty."""
    return os.listdrives() if hasattr(os, "listdrives") else []


class _FolderTree(DirectoryTree):
    """Folders and the table files in them. Enter chooses, Space opens or closes a branch."""

    BINDINGS = [
        ("enter", "choose", "Open"),
        ("j", "cursor_down", "Down"),
        ("k", "cursor_up", "Up"),
    ]
    # plain characters: the older Windows console cannot draw the built-in folder pictures
    ICON_NODE = "► "
    ICON_NODE_EXPANDED = "▼ "
    ICON_FILE = "  "

    def filter_paths(self, paths: Iterable[Path]) -> Iterable[Path]:
        return [path for path in paths if self._safe_is_dir(path) or is_supported(path)]

    def action_choose(self) -> None:
        node = self.cursor_node
        if node is not None and node.data is not None:
            self.screen.dismiss(node.data.path)


class FolderPicker(ModalScreen["Path | None"]):
    """Folder navigator. Returns the chosen folder or file, or ``None`` when cancelled."""

    BINDINGS = [
        ("backspace", "up", "Up one level"),
        ("d", "next_drive", "Next drive"),
        ("escape", "cancel", "Cancel"),
    ]

    def __init__(self, folder: Path) -> None:
        super().__init__()
        self.start = folder
        self._drive = folder.anchor.upper()  # the last drive tried, so d moves past one that cannot be opened

    def compose(self) -> ComposeResult:
        with Vertical(id="folders"):
            keys = "Enter = open, Space = expand, Backspace = up one level, "
            keys += "d = next drive, " if list_drives() else ""
            yield Label(f"{keys}Esc = cancel")
            yield Input(str(self.start), placeholder="Type or paste a folder", id="folder-path")
            yield _FolderTree(self.start, id="folder-tree")
            yield Label("", id="folder-error")

    def on_mount(self) -> None:
        self.query_one(_FolderTree).focus()

    def _show(self, folder: Path) -> None:
        """Make ``folder`` the top of the tree, or say why that is not possible."""
        error = self.query_one("#folder-error", Label)
        try:
            with os.scandir(folder) as entries:
                next(entries, None)
        except (OSError, ValueError) as exc:
            reason = getattr(exc, "strerror", None) or exc
            error.update(Text(f"Cannot open {folder}: {reason}", style="bold red"))
            return
        error.update("")
        if folder.anchor.upper() in list_drives():
            self._drive = folder.anchor.upper()
        self.query_one("#folder-path", Input).value = str(folder)
        tree = self.query_one(_FolderTree)
        tree.path = folder
        tree.focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        text = event.value.strip().strip('"')
        if not text:
            return
        path = Path(os.path.abspath(os.path.expanduser(text)))
        if path.is_file() and is_supported(path):
            self.dismiss(path)
        else:
            self._show(path)

    def on_directory_tree_file_selected(self, event: DirectoryTree.FileSelected) -> None:
        self.dismiss(event.path)  # a mouse click on a file

    def action_up(self) -> None:
        self._show(Path(self.query_one(_FolderTree).path).parent)

    def action_next_drive(self) -> None:
        drives = list_drives()
        if drives:
            position = drives.index(self._drive) if self._drive in drives else -1
            self._drive = drives[(position + 1) % len(drives)]
            self._show(Path(self._drive))

    def action_cancel(self) -> None:
        self.dismiss(None)
