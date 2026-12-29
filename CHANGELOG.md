# Changelog

All notable changes to qtdv are listed here.
Format: https://keepachangelog.com/en/1.0.0/

## [Unreleased]

### Changed

- The README has step-by-step Windows, Linux and WSL2 instructions, and explains how to check a download, update
  and remove qtdv.

### Removed

- Backup copies (`working_version_tested.*`) and internal planning notes are no longer in the repository or the
  Python package.

## [0.1.0] - 2026-12-29

First public release.

### Removed

- The `describe()` table and `Profile.describe`. The Profile panel keeps the row
  and column counts and the per-column type, null count and unique count.

### Added

- `b` opens a folder navigator: a tree of the folders and the table files in them. Choose another folder or file
  without leaving qtdv, go up a level, change drive, or type a path.
- A folder without table files now says `No supported files in this folder` and what to do next. When the filters
  hide every file, the message says that instead.
- Portable builds that need no installation: a Windows ZIP, a Linux `.tar.gz` and a Linux AppImage, made with
  BeeWare Briefcase. See `packaging/README.md`.
- `qtdv --version`, and `python -m qtdv`.
- `docs/pseudocode.html`: how qtdv works, in plain steps.
- The `c` menu is now Columns / Rows. Under the column list are Head and Tail boxes (they start with
  the current numbers). Each takes a whole number or `max` (as many rows as the 1,000-row limit
  allows). Head + Tail can be at most 1,000. A wrong entry keeps the menu open with a red message.
  If Head + Tail reach the whole table, every row is shown once, with no divider.
- The Preview summary line says how many rows and columns are on screen: `48 rows × 8 columns ·
  showing 20 rows × 8 columns`, or `showing all`. It replaces the old `N not shown` text.
- The row numbers go back to 10 + 10 when another file or sheet is opened, like the column choice.

### Changed

- The title always shows the full folder path. It used to show only `.` when qtdv started without a folder.
- CSV columns with a plus sign (`+15551234`) or codes such as `12E4` stay text. They used to become `15551234`
  and `120000`.
- `textual-dev` is now a development dependency, and pandas is limited to versions before 4.
- The Profile panel no longer shows a bare `object` type. A column that pandas stores as `object`
  now says what it holds: `text`, `number`, `date`, `bool`, `empty`, `mixed (text+number)`,
  `mixed (text+date)`, or plain `mixed`. Typed columns (`int64`, `float64`, `str`, ...) are unchanged.
- A CSV or TSV row with too many fields now gets its own yellow warning above the Preview, with
  its line number (`line 10: 4 fields instead of 3, extra values cut`). The first 10 are listed,
  then one line says `10+ rows had extra fields` with the total. The status line shows a short
  summary instead of the first line number.
- `tests/data/us_states_and_abbreviations.csv` now has a `Notes` column and a stray comma on every
  row, as an example of many bad rows (43 warnings: 10 listed, then `10+`).
- The Files panel shows `Enter: preview file` in its bottom border, and the footer calls the `p` key
  `Preview / File` (it previews one file).
- The header title is left-aligned and the location follows it on the same line: the folder
  being browsed, or the path of the open (active) file once one is opened. It no longer
  depends on the cursor row.
- The Profile now hides when the window is narrow (under 100 columns), not when it is short.
  Files use the freed width. Sheets / Tables stays on screen while a workbook is open. The new
  `i` key shows the Profile full screen and toggles back; `Esc` leaves it.
- The Preview now hides when the window is short (under 28 rows), not when it is narrow, because
  it lies along the bottom. `p` shows it full screen, and picking a file jumps to it, in a
  short window only. A narrow but tall window keeps the Preview.
- `o` now opens the active file (the one marked `●`) instead of the file under the
  cursor. With no file open it still opens the file under the cursor. The Preview's top
  line shows the hint `o: open in default program` next to the row and column count.
- `Esc` now steps back one layer at a time: it leaves the narrow-screen Preview, then
  returns to the file list, then closes the open file (Preview, Profile, Sheets and
  the `●` mark are cleared). A pop-up still closes on `Esc`.
- The Preview keeps its natural width and scrolls sideways when the table is wider
  than the panel (for example when many columns are chosen in the picker).
- Long column names in the Profile are cut at 12 characters with `…`.
- The Preview rows alternate in shade, like the Files rows.
- The Files rows alternate in shade, so a row is easier to follow across the screen.
- Files columns are now Lvl, Name, Modified, Size and Folder, so Folder is last.
- Long file names in the Files panel wrap at 24 characters, so the Folder,
  Modified and Size columns fit on screen. The row grows taller and the tint
  covers every line.
- New layout: Files on the left with Profile above Sheets / Tables to its right,
  and the Preview across the full width at the bottom. Every panel scrolls
  when its content does not fit. On a narrow terminal the `p` key now
  switches between the Preview and the other panels.
- The Files and Sheets / Tables panels now have a border and a title, like
  Preview and Profile. The Preview and Profile titles no longer show the file name.
- The project is renamed from `qxc` (Quick Excel/CSV) to `qtdv` (Quick Tabular
  Data Viewer). The command is now `qtdv`, the Python package is `qtdv`, and the
  old `qxc` command is removed.

### Fixed

- CSV and TSV files with extra fields in a row did not open with pandas 3.1 or later.
- UTF-16 text files (Excel's "Unicode Text") were shown as garbage.
- Leading zeros were lost after a minus sign or a space (`-0123`).
- The totals row of an Excel Table was counted as data.
- An Excel Table without a header row lost its first row.
- A workbook whose first tab is a chart did not open on its first sheet of data.
- A CSV with a value over 131,072 characters and a row with extra fields did not open.
- `o` in the portable Linux build no longer passes qtdv's own libraries to the program it opens.
- A CSV whose first data row (or every row) had more fields than the header lost the extra values
  without any warning. It now gets the same warning as any other bad row.
- After shrinking the window, the Preview and Profile stayed hidden when the window was made big
  again. The panel rules read the window size one resize too late; they now use the size in the
  resize event.
- A CSV with a row that has more fields than the header (for example an unquoted
  comma inside a note) failed with "Cannot parse CSV". It now opens, the extra
  values are cut, and a yellow warning with the first line number shows above the
  Preview and in the status line.
- The opened-file tint now fills the whole row. Before, only the text was tinted,
  so it looked like patches of green over the cursor colour.
- While the cursor is on the opened file, the cursor colour is shown on its own
  (the `●` stays). The tint comes back when the cursor moves away.
- The app class was still called `QxcApp`; it is now `QtdvApp`.

### Added

- `qtdv -ra` (also `-r a` or `-r all`) scans every level of subfolders. The scanner remembers
  the real folders it has walked, so a link that points back up the tree cannot loop forever.
- `o` opens the file under the cursor in the default program of the operating system
  (Windows, macOS and Linux), so Excel and Calc files can be edited where they belong.
  The new `opener.py` module does this with the standard library only.
- `.tsv` (tab-separated) files are listed and opened like CSV files, with their own
  `tsv` choice in the Type filter (`t`). Rows with extra fields are cut and reported
  the same way as in CSV files.
- On a narrow terminal, picking a file now jumps straight to the Preview
  (use `p` or `Esc` to go back to the file list).
- Vim keys `h` `j` `k` `l` move the cursor or scroll inside the panel that has focus.
- `g` and `Shift+G` jump between the panels. The panel with focus has a brighter
  border and a `▸` in its title.
- The `.xls` test now runs against `tests/data/file_example_XLS_50.xls`.
- The opened file is marked with a `●` in the first column and a light green
  row tint, so it is clear which file is open and which row the cursor is on.
- The Preview and Profile panel titles show the opened file's name.

## First working version - 2026-10-07 (not published)

### Added

- `qxc [folder] [-r DEPTH]` command with a three-column terminal layout.
- File index with level, folder, modified date and size.
- Search by name, filter by file type, and filter by modified-date range.
- Support for CSV, XLSX/XLSM, XLS and ODS files, with a sheet list and named
  Excel Tables (XLSX only).
- Preview of the first and last 10 rows and the first and last 5 columns, with
  an optional column picker.
- Profile with rows, columns, null counts, unique counts and `describe()`.
- Warning before loading files over 50 MB.
- A `p` key to switch between Preview and Profile on narrow terminals.

### Changed

- `requires-python` lowered from `>=3.15` to `>=3.12`.
