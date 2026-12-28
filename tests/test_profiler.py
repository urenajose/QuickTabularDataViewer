import numpy as np
import pandas as pd
import pytest

from qtdv.profiler import MAX_PREVIEW_ROWS, build_preview, profile, resolve_row_counts


def frame(rows, cols):
    return pd.DataFrame({f"c{i}": range(rows) for i in range(cols)})


def test_small_table_shows_everything_once():
    p = build_preview(frame(15, 4))
    assert len(p.head) == 15 and p.tail.empty
    assert p.gap_after is None and p.hidden_cols == 0


def test_exactly_twenty_rows_has_no_duplicates():
    p = build_preview(frame(20, 2))
    assert len(p.head) == 20 and p.tail.empty


def test_large_table_gets_head_and_tail():
    p = build_preview(frame(100, 2))
    assert p.head["c0"].tolist() == list(range(10))
    assert p.tail["c0"].tolist() == list(range(90, 100))
    assert p.total_rows == 100


def test_wide_table_keeps_first_and_last_columns():
    p = build_preview(frame(3, 20))
    assert list(p.head.columns) == ["c0", "c1", "c2", "c3", "c4", "c15", "c16", "c17", "c18", "c19"]
    assert p.gap_after == 5 and p.hidden_cols == 10 and p.total_cols == 20


def test_column_count_adapts():
    p = build_preview(frame(3, 20), n_cols=2)
    assert list(p.head.columns) == ["c0", "c1", "c18", "c19"]
    assert p.gap_after == 2


def test_chosen_columns_override_the_split():
    p = build_preview(frame(3, 20), columns=["c7", "c3"])
    assert list(p.head.columns) == ["c7", "c3"]
    assert p.gap_after is None and p.hidden_cols == 18


def test_empty_frames_do_not_crash():  # Review Focus 4
    for df in (pd.DataFrame(), pd.DataFrame({"a": [], "b": []})):
        p = build_preview(df)
        assert p.total_rows == 0
        prof = profile(df)
        assert prof.rows == 0


def test_profile_numbers():
    df = pd.DataFrame({"n": [1.0, 2.0, np.nan, 2.0], "s": ["a", "b", "b", None]})
    prof = profile(df)
    assert (prof.rows, prof.cols) == (4, 2)
    assert prof.columns.loc["n", "nulls"] == 1
    assert prof.columns.loc["n", "unique"] == 2
    assert prof.columns.loc["s", "nulls"] == 1
    assert prof.columns.loc["s", "unique"] == 2
    assert not hasattr(prof, "describe")  # describe() was removed on request


def test_profile_handles_mixed_and_cleaned_headers():  # Review Focus 2
    df = pd.DataFrame({"Unnamed: 0": [1, 2], "a": ["x", 3], "a.1": [None, None]})
    prof = profile(df)
    assert list(prof.columns.index) == ["Unnamed: 0", "a", "a.1"]
    assert prof.columns.loc["a.1", "nulls"] == 2


def dtype_of(values):
    return profile(pd.DataFrame({"c": pd.Series(values, dtype=object)})).columns.loc["c", "dtype"]


def test_dtype_names_typed_columns_as_pandas_does():
    df = pd.DataFrame({"i": [1, 2], "f": [1.5, 2.5], "s": ["a", "b"]})
    assert profile(df).columns["dtype"].to_dict() == {"i": "int64", "f": "float64", "s": "str"}


def test_object_column_with_text_and_numbers_is_mixed():
    assert dtype_of(["Total", 100, 228.5, None]) == "mixed (text+number)"
    assert dtype_of(["Total", 100.5]) == "mixed (text+number)"  # text + float only


def test_object_column_dtype_is_described_by_content():
    assert dtype_of(["a", "b"]) == "text"
    assert dtype_of([1, 2.5, None]) == "number"
    assert dtype_of([True, False]) == "bool"
    assert dtype_of([pd.Timestamp("2020-01-01"), None]) == "date"
    assert dtype_of([None, None]) == "empty"


def test_object_column_with_dates_and_text_is_mixed():
    assert dtype_of([pd.Timestamp("2020-01-01"), "n/a"]) == "mixed (text+date)"


def test_object_column_with_unknown_objects_is_plain_mixed():
    assert dtype_of(["a", (1, 2)]) == "mixed"
    assert dtype_of([(1, 2), (3, 4)]) == "mixed"


# ---- Head / Tail row counts ------------------------------------------------------------------------


def test_head_and_tail_counts_are_set_separately():
    p = build_preview(frame(100, 2), n_rows=3, tail_rows=7)
    assert p.head["c0"].tolist() == [0, 1, 2]
    assert p.tail["c0"].tolist() == list(range(93, 100))
    assert p.shown_rows == 10


def test_tail_defaults_to_the_head_count():
    p = build_preview(frame(100, 2), n_rows=4)
    assert len(p.head) == 4 and len(p.tail) == 4


def test_head_and_tail_that_cover_the_table_show_each_row_once():
    p = build_preview(frame(48, 2), n_rows=30, tail_rows=30)
    assert len(p.head) == 48 and p.tail.empty
    assert p.shown_rows == 48


def test_head_and_tail_equal_to_total_show_everything():
    p = build_preview(frame(48, 2), n_rows=24, tail_rows=24)
    assert len(p.head) == 48 and p.tail.empty


def test_zero_tail_shows_only_the_head():
    p = build_preview(frame(100, 2), n_rows=5, tail_rows=0)
    assert len(p.head) == 5 and p.tail.empty


def test_zero_head_shows_only_the_tail():
    p = build_preview(frame(100, 2), n_rows=0, tail_rows=5)
    assert p.head.empty and p.tail["c0"].tolist() == list(range(95, 100))


def test_shown_columns_are_counted():
    assert build_preview(frame(3, 20)).shown_cols == 10
    assert build_preview(frame(3, 4)).shown_cols == 4


def test_preview_never_draws_more_than_the_row_limit():
    p = build_preview(frame(5000, 2), n_rows=900, tail_rows=900)
    assert p.shown_rows == MAX_PREVIEW_ROWS
    assert p.head["c0"].tolist() == list(range(900))  # the head is kept whole, the tail is cut


def test_row_counts_numbers():
    assert resolve_row_counts("5", "7") == (5, 7)
    assert resolve_row_counts(" 12 ", "0") == (12, 0)


def test_row_counts_max_takes_the_rest_of_the_limit():
    assert resolve_row_counts("max", "10") == (MAX_PREVIEW_ROWS - 10, 10)
    assert resolve_row_counts("10", "MAX") == (10, MAX_PREVIEW_ROWS - 10)
    assert resolve_row_counts("max", "max") == (MAX_PREVIEW_ROWS // 2, MAX_PREVIEW_ROWS // 2)


def test_row_counts_reject_bad_input():
    for head, tail in [("", "5"), ("5", ""), ("abc", "5"), ("-1", "5"), ("1.5", "5"), ("0", "0"), ("600", "600")]:
        with pytest.raises(ValueError):
            resolve_row_counts(head, tail)
