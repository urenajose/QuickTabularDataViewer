"""Pop-up screens for qtdv."""

from __future__ import annotations

from dataclasses import dataclass

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Input, Label, SelectionList

from qtdv.profiler import MAX_PREVIEW_ROWS, resolve_row_counts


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
