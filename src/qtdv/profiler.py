"""Turn a DataFrame into plain results for the screen.

No file reading and no UI code lives here.
"""

from __future__ import annotations

import datetime
import numbers
from collections.abc import Sequence
from dataclasses import dataclass

import pandas as pd


DEFAULT_PREVIEW_ROWS = 10  # rows shown from the top, and from the bottom
MAX_PREVIEW_ROWS = 1000  # most rows the Preview ever draws (head + tail): Rich gets slow beyond this


@dataclass(frozen=True)
class Preview:
    """The slice of a table that the preview panel shows."""

    head: pd.DataFrame
    tail: pd.DataFrame  # empty when every row already fits in ``head``
    gap_after: int | None  # put a "..." column after this many columns
    hidden_cols: int
    total_rows: int
    total_cols: int

    @property
    def shown_rows(self) -> int:
        return len(self.head) + len(self.tail)

    @property
    def shown_cols(self) -> int:
        return self.head.shape[1]


@dataclass(frozen=True)
class Profile:
    """Facts about a whole table."""

    rows: int
    cols: int
    columns: pd.DataFrame  # index = column name; columns: dtype (a label), nulls, unique


def build_preview(
    df: pd.DataFrame,
    n_rows: int = 10,
    n_cols: int = 5,
    columns: Sequence[str] | None = None,
    tail_rows: int | None = None,
) -> Preview:
    """First ``n_rows`` and last ``tail_rows`` rows, and first/last ``n_cols`` columns of ``df``.

    ``tail_rows`` defaults to ``n_rows``. When the two counts reach the whole table, every row is
    shown once. At most ``MAX_PREVIEW_ROWS`` rows are drawn (the head is kept, the tail is cut).
    ``columns`` shows exactly those columns instead of the first/last split.
    """
    head_rows = min(max(n_rows, 0), MAX_PREVIEW_ROWS)
    tail_rows = min(max(n_rows if tail_rows is None else tail_rows, 0), MAX_PREVIEW_ROWS - head_rows)
    total_rows, total_cols = df.shape
    gap_after: int | None = None
    if columns is not None:
        view = df.loc[:, list(columns)]
    elif total_cols > 2 * n_cols:
        keep = list(range(n_cols)) + list(range(total_cols - n_cols, total_cols))
        view = df.iloc[:, keep]
        gap_after = n_cols
    else:
        view = df
    hidden = total_cols - view.shape[1]

    if total_rows <= head_rows + tail_rows:
        head, tail = view, view.iloc[0:0]
    else:
        head = view.head(head_rows)
        tail = view.tail(tail_rows) if tail_rows else view.iloc[0:0]
    return Preview(head, tail, gap_after, hidden, total_rows, total_cols)


# What pandas' fast, C-level ``infer_dtype`` says -> the label shown to people.
_INFERRED_LABELS = {
    "string": "text",
    "integer": "number",
    "floating": "number",
    "mixed-integer-float": "number",
    "decimal": "number",
    "boolean": "bool",
    "date": "date",
    "datetime": "date",
    "datetime64": "date",
    "empty": "empty",
}
_KIND_ORDER = ("text", "number", "date", "bool")


def _value_kind(value: object) -> str:
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, str):
        return "text"
    if isinstance(value, numbers.Number):
        return "number"
    if isinstance(value, datetime.date):  # also covers datetime and pd.Timestamp
        return "date"
    return "other"


def _describe_object(series: pd.Series) -> str:
    """Say what an ``object`` column holds: ``text``, ``mixed (text+number)``, ..."""
    label = _INFERRED_LABELS.get(pd.api.types.infer_dtype(series, skipna=True))
    if label is not None:
        return label
    kinds = {_value_kind(v) for v in series.dropna()}
    if len(kinds) == 1 and kinds <= set(_KIND_ORDER):
        return kinds.pop()
    if len(kinds) > 1 and kinds <= set(_KIND_ORDER):
        return "mixed (" + "+".join(k for k in _KIND_ORDER if k in kinds) + ")"
    return "mixed"


def _dtype_label(series: pd.Series) -> str:
    """pandas' own dtype name, except ``object`` is replaced by what the column holds."""
    if series.dtype == object:
        return _describe_object(series)
    return str(series.dtype)


def resolve_row_counts(head: str, tail: str) -> tuple[int, int]:
    """Turn the text typed in the Head and Tail boxes into two row counts.

    Each box takes a whole number or ``max``. ``max`` gets whatever is left of ``MAX_PREVIEW_ROWS``
    after the other box (both ``max``: half each). Raises ``ValueError`` with a message for a person.
    """
    words = [head.strip().lower(), tail.strip().lower()]
    for word in words:
        if word != "max" and not word.isdecimal():
            raise ValueError("Type a whole number (0 or more) or max in both boxes")
    if words == ["max", "max"]:
        return MAX_PREVIEW_ROWS // 2, MAX_PREVIEW_ROWS // 2
    if words[0] == "max":
        return max(MAX_PREVIEW_ROWS - int(words[1]), 0), int(words[1])
    if words[1] == "max":
        return int(words[0]), max(MAX_PREVIEW_ROWS - int(words[0]), 0)
    counts = int(words[0]), int(words[1])
    if sum(counts) == 0:
        raise ValueError("Show at least one row")
    if sum(counts) > MAX_PREVIEW_ROWS:
        raise ValueError(f"Head + Tail can be at most {MAX_PREVIEW_ROWS:,} rows")
    return counts


def profile(df: pd.DataFrame) -> Profile:
    """Row/column counts, and per-column type, null count and unique count."""
    columns = pd.DataFrame(
        {
            "dtype": pd.Series([_dtype_label(df.iloc[:, i]) for i in range(df.shape[1])], index=df.columns, dtype=str),
            "nulls": df.isna().sum(),
            "unique": df.nunique(dropna=True),
        }
    )
    return Profile(df.shape[0], df.shape[1], columns)
