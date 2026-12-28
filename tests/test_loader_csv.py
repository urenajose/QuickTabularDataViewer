import pandas as pd
import pytest

from qtdv.loader import LARGE_FILE_BYTES, LoaderError, is_large, list_sheets, load_table


def write(path, text, encoding="utf-8"):
    path.write_bytes(text.encode(encoding))
    return path


def test_basic_csv_infers_numbers(tmp_path):
    df = load_table(write(tmp_path / "a.csv", "id,name,score\n1,Ann,9.5\n2,Bo,7\n"))
    assert df.shape == (2, 3)
    assert pd.api.types.is_numeric_dtype(df["id"])
    assert pd.api.types.is_numeric_dtype(df["score"])
    assert df["name"].tolist() == ["Ann", "Bo"]


def test_leading_zero_ids_stay_text(tmp_path):  # Review Focus 1
    df = load_table(write(tmp_path / "z.csv", "zip,qty\n00123,1\n01234,2\n"))
    assert df["zip"].tolist() == ["00123", "01234"]
    assert pd.api.types.is_numeric_dtype(df["qty"])


def test_plain_zero_is_still_numeric(tmp_path):
    df = load_table(write(tmp_path / "z.csv", "n\n0\n5\n"))
    assert pd.api.types.is_numeric_dtype(df["n"])


def test_utf8_bom_is_stripped_from_first_header(tmp_path):
    df = load_table(write(tmp_path / "b.csv", "id,name\n1,Ann\n", encoding="utf-8-sig"))
    assert list(df.columns) == ["id", "name"]


def test_cp1252_file_is_readable(tmp_path):
    df = load_table(write(tmp_path / "c.csv", "name\nJosé\n", encoding="cp1252"))
    assert df["name"].tolist() == ["José"]


def test_odd_headers_are_cleaned(tmp_path):  # Review Focus 2
    df = load_table(write(tmp_path / "h.csv", "a,a,,3\n1,2,3,4\n"))
    assert len(set(df.columns)) == 4
    assert all(isinstance(c, str) for c in df.columns)
    assert df.shape == (1, 4)


def test_empty_file_gives_empty_frame(tmp_path):  # Review Focus 4
    df = load_table(write(tmp_path / "e.csv", ""))
    assert df.shape == (0, 0)


def test_header_only_file_has_zero_rows(tmp_path):  # Review Focus 4
    df = load_table(write(tmp_path / "h.csv", "a,b\n"))
    assert df.shape == (0, 2)


def test_csv_has_no_sheets(tmp_path):
    assert list_sheets(write(tmp_path / "a.csv", "a\n1\n")) == []


def test_unsupported_extension_raises(tmp_path):
    with pytest.raises(LoaderError):
        load_table(write(tmp_path / "a.txt", "x"))


def test_is_large_boundary():
    assert not is_large(LARGE_FILE_BYTES)
    assert is_large(LARGE_FILE_BYTES + 1)


def test_long_digit_ids_with_blanks_stay_text(tmp_path):  # review #2
    df = load_table(write(tmp_path / "id.csv", "id,x\n1234567890123456,1\n,2\n"))
    assert df["id"].iloc[0] == "1234567890123456"


def test_ragged_row_is_not_shifted(tmp_path):  # review #9
    df = load_table(write(tmp_path / "r.csv", "a,b\n1,2,3,4\n"))
    assert df.iloc[0].tolist() == [1, 2]


def test_extra_field_on_a_later_row_is_cut_and_reported(tmp_path):  # the us_states file
    df = load_table(write(tmp_path / "late.csv", "a,b\n1,2\n3,4,5\n6,7\n"))
    assert df.shape == (3, 2)
    assert df.values.tolist() == [[1, 2], [3, 4], [6, 7]]
    assert df.attrs["notes"] == ["line 3: 3 fields instead of 2, extra values cut"]
    assert df.attrs["summary"] == ["1 row had extra fields and the extra values were cut"]


def test_each_bad_row_gets_its_own_note_with_its_line_number(tmp_path):
    df = load_table(write(tmp_path / "late.csv", "a,b\n1,2\n3,4,5\n6,7\n8,9,10,11\n"))
    assert df.shape == (4, 2)
    assert df.attrs["notes"] == [
        "line 3: 3 fields instead of 2, extra values cut",
        "line 5: 4 fields instead of 2, extra values cut",
    ]
    assert df.attrs["summary"] == ["2 rows had extra fields and the extra values were cut"]


def test_more_than_ten_bad_rows_list_ten_and_say_there_are_more(tmp_path):
    text = "a,b\n" + "".join(f"{i},{i},x\n" for i in range(12))
    df = load_table(write(tmp_path / "many.csv", text))
    notes = df.attrs["notes"]
    assert len(notes) == 11 and notes[0].startswith("line 2:") and notes[9].startswith("line 11:")
    assert "10+" in notes[10] and "12" in notes[10]
    assert df.attrs["summary"] == ["12 rows had extra fields and the extra values were cut"]


def test_exactly_ten_bad_rows_need_no_more_line(tmp_path):
    text = "a,b\n" + "".join(f"{i},{i},x\n" for i in range(10))
    assert len(load_table(write(tmp_path / "ten.csv", text)).attrs["notes"]) == 10


def test_a_clean_file_has_no_notes(tmp_path):
    assert not load_table(write(tmp_path / "ok.csv", "a,b\n1,2\n")).attrs.get("notes")


def test_us_states_sample_file_loads():
    from pathlib import Path

    df = load_table(Path(__file__).parent / "data" / "us_states_and_abbreviations.csv")
    assert df.shape == (43, 3)
    # every data row ends with a stray comma (the header does not), so all 43 rows are reported:
    # the first 10 one by one, then a single "10+" line with the total
    notes = df.attrs["notes"]
    assert len(notes) == 11 and notes[0].startswith("line 2:") and notes[9].startswith("line 11:")
    assert "10+" in notes[10] and "43" in notes[10]
    assert df.attrs["summary"] == ["43 rows had extra fields and the extra values were cut"]
    # a comma inside quotes stays in the value ("" stands for one quote mark)
    assert df.loc[df["State"] == "Texas", "Notes"].tolist() == ['"Austin, South-Central"']


def test_tsv_is_split_on_tabs_and_keeps_commas_in_values(tmp_path):
    df = load_table(write(tmp_path / "a.tsv", "id\tname\n1\tSmith, Ann\n2\tBo\n"))
    assert df.columns.tolist() == ["id", "name"]
    assert df["name"].tolist() == ["Smith, Ann", "Bo"]
    assert pd.api.types.is_numeric_dtype(df["id"])


def test_tsv_keeps_leading_zeros_and_has_no_sheets(tmp_path):
    path = write(tmp_path / "a.tsv", "zip\tcity\n00501\tHoltsville\n")
    assert load_table(path)["zip"].tolist() == ["00501"]
    assert list_sheets(path) == []


def test_tsv_row_with_an_extra_field_is_cut_and_reported(tmp_path):
    df = load_table(write(tmp_path / "a.tsv", "a\tb\n1\t2\n3\t4\t5\n"))
    assert df.shape == (2, 2)
    assert df.attrs["notes"] == ["line 3: 3 fields instead of 2, extra values cut"]
    assert "1 row had extra fields" in df.attrs["summary"][0]


def test_long_row_after_a_quoted_line_break_loads(tmp_path):  # pandas 3.1 refused this file
    df = load_table(write(tmp_path / "q.csv", 'a,b\n"x\ny",2\n1,2,3\n'))
    assert df.values.tolist() == [["x\ny", 2], ["1", 2]]


@pytest.mark.parametrize("encoding", ["utf-16", "utf-16-le", "utf-16-be"])
def test_utf16_with_a_byte_order_mark_is_read(tmp_path, encoding):  # Excel's "Unicode Text"
    path = tmp_path / "u.tsv"
    mark = "" if encoding == "utf-16" else "\ufeff"  # "utf-16" writes the mark by itself
    path.write_bytes(f"{mark}name\tn\ncafé\t1\nBo\t2\t3\n".encode(encoding))
    df = load_table(path)
    assert df.columns.tolist() == ["name", "n"]
    assert df.values.tolist() == [["café", 1], ["Bo", 2]]


@pytest.mark.parametrize("code", ["12E4", "+15551234", "-0123", " 0123"])
def test_codes_that_a_number_would_change_stay_text(tmp_path, code):
    df = load_table(write(tmp_path / "c.csv", f"code,n\n{code},1\n{code},2\n"))
    assert df["code"].tolist() == [code, code]


def test_real_numbers_still_become_numbers(tmp_path):
    df = load_table(write(tmp_path / "n.csv", "a,b,c\n-1.5,1.5e3,0\n0.25,1E+05,-0.5\n"))
    assert df.values.tolist() == [[-1.5, 1500.0, 0.0], [0.25, 100000.0, -0.5]]


def test_a_very_long_value_does_not_stop_a_file_with_a_long_row(tmp_path):
    df = load_table(write(tmp_path / "big.csv", "a,b\n1,2\n" + "x" * 200_000 + ",2,3\n"))
    assert len(df.loc[1, "a"]) == 200_000
