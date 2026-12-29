# qtdv - Quick Tabular Data Viewer

**Created:** 2026-10-07 01:50 PM -04:00
**Status:** Version 0.1.0 (Phase 1: view only)

`qtdv` is a terminal app, similar to Glow, but for table data. Run it in a
folder, pick a spreadsheet-like file from the list, and see a preview of the
data and a statistical profile of it. It never changes your files.

## Supported files

| Type | Extensions | Sheets | Named Excel Tables |
|------|-----------|--------|--------------------|
| CSV | `.csv` | no | no |
| Tab-separated | `.tsv` | no | no |
| Excel | `.xlsx`, `.xlsm` | yes | yes |
| Old Excel | `.xls` | yes | no |
| LibreOffice Calc | `.ods` | yes (names only) | no |

## Run it without installing anything

You do not need Python or an installer: download one file, extract it and run it. Get it from the
[Releases page](https://github.com/urenajose/QuickTabularDataViewer/releases) in your browser, or use the
commands below. They are for version 0.1.0; change the number for a newer version.
To build the files yourself, see [packaging/README.md](packaging/README.md).

### Windows (64-bit)

1. Open PowerShell in the folder where you want qtdv, then download and extract it:

   ```powershell
   Invoke-WebRequest https://github.com/urenajose/QuickTabularDataViewer/releases/download/v0.1.0/qtdv-0.1.0-windows-x64.zip -OutFile qtdv-0.1.0-windows-x64.zip
   Expand-Archive qtdv-0.1.0-windows-x64.zip -DestinationPath .
   ```

2. Run it on a folder that has your files:

   ```powershell
   .\qtdv-0.1.0\qtdv.exe C:\some\folder
   ```

You can also double-click `qtdv.exe` and press `b` to browse to a folder, or drag a folder onto `qtdv.exe`.

- Keep all the extracted files together. `qtdv.exe` does not work without them.
- Windows may warn that the publisher is unknown, because the program is not signed. If you trust the download,
  choose **More info**, then **Run anyway**.

### Linux (64-bit)

1. Download and extract it:

   ```bash
   curl -LO https://github.com/urenajose/QuickTabularDataViewer/releases/download/v0.1.0/qtdv-0.1.0-linux-x86_64.tar.gz
   tar xzf qtdv-0.1.0-linux-x86_64.tar.gz
   ```

2. Run it on a folder that has your files:

   ```bash
   ./qtdv-0.1.0-linux-x86_64/qtdv /some/folder
   ```

**As one file (AppImage):** this one needs FUSE, which many Linux systems already have.

```bash
curl -LO https://github.com/urenajose/QuickTabularDataViewer/releases/download/v0.1.0/qtdv-0.1.0-x86_64.AppImage
chmod +x qtdv-0.1.0-x86_64.AppImage
./qtdv-0.1.0-x86_64.AppImage /some/folder
```

If it complains about FUSE, use the `.tar.gz`, or add `--appimage-extract-and-run` before the folder.

### Linux inside Windows (WSL2)

Follow the Linux steps in your WSL terminal. The `.tar.gz` is the easiest choice, because WSL often has no FUSE.

- Your Windows drives are under `/mnt`: `C:\Users` is `/mnt/c/Users`.
- WSL does not mount USB drives by itself. To mount drive `E:` until WSL restarts:

  ```bash
  sudo mkdir -p /mnt/e
  sudo mount -t drvfs E: /mnt/e
  ```

- `o` (open in another program) needs a Linux program for that type of file.

### Check a download (optional)

Each release has `SHA256SUMS` files with the checksum of every download. If the checksums match, the file is
complete and unchanged.

- **Windows:** run this, and compare the result with the line in `SHA256SUMS-windows.txt` (capital letters do not
  matter):

  ```powershell
  Get-FileHash qtdv-0.1.0-windows-x64.zip
  ```

- **Linux:** download `SHA256SUMS-linux.txt` to the same folder, then run this. It should say `OK`:

  ```bash
  sha256sum -c --ignore-missing SHA256SUMS-linux.txt
  ```

### Update or remove it

- **Update:** download the new version, then delete the old folder. `qtdv --version` shows the version you have.
- **Remove:** delete the extracted folder (or the AppImage) and the downloaded file. qtdv keeps no settings anywhere
  else.

## Install and run from the source

From this folder:

```powershell
uv sync                  # install the libraries
uv run qtdv               # scan the current folder
uv run qtdv C:\some\folder          # scan a different folder
uv run qtdv . -r 2        # also scan 2 levels of subfolders
uv run qtdv . -ra         # scan every level of subfolders
```

### How `-r` works

`-r` is the number of **subfolder levels** to scan below the folder. The
default is `0`, which means only the files directly in the folder.

| Command | Scans |
|---------|-------|
| `qtdv` or `qtdv . -r 0` | the folder only |
| `qtdv . -r 1` | the folder and its subfolders |
| `qtdv . -r 3` | the folder and 3 levels of subfolders |
| `qtdv . -ra` (also `-r a` or `-r all`) | the folder and **every** level of subfolders; the status line says `depth all` |

A folder link (a symbolic link or Windows junction) that points back up the tree is
followed only once, so `-ra` cannot loop forever. Scanning a very large tree such as your
whole home folder can take a while.

The file that is open shows a `●` in the first column and a light green row.
The cursor row keeps its normal highlight, so you can tell the two apart.

The `Lvl` column in the file list shows where each file lives: `0` is the
folder you started in, `1` is a subfolder, `2` is a subfolder inside that, and
so on. The selected file's full path and level also show in the header.

## The screen

```
+ Search / Type / From / To ---------------------------------------+
+- Files ---------------------------+- Profile ------------------+
| Lvl Name  Modified  Size  Folder  | rows, columns, nulls ...   |
| 0   a.csv                         +- Sheets / Tables ----------+
| 1   b.xlsx                        | Sales (4 x 2)              |
+- Preview -------------------------+----------------------------+
| first 10 / last 10 rows, first 5 / last 5 columns              |
+----------------------------------------------------------------+
```

- **Files** - every table file found, with level, name, modified date, size and folder (last).
  Names longer than 24 characters wrap onto a second line.
- **Sheets/Tables** - only shown for Excel and LibreOffice files. Named Excel
  Tables show under their sheet (`.xlsx` only). Sheet sizes show the used range.
- **Preview** - the first 10 and last 10 rows, with a `⋮` row between them. When
  a table has many columns, the first 5 and last 5 show, with a `…` column
  between them. Fewer columns show on a narrow terminal.
- **Profile** - number of rows and columns; for each column its type, null count
  and unique count. Column names longer than 12 characters are cut with `…`.

## Keys

| Key | What it does |
|-----|--------------|
| `Enter` | Preview the highlighted file, or load the highlighted sheet / Table in the sheet list. The Files panel reminds you in its bottom border. |
| `b` | Browse folders: a tree of the folders and the table files in them. `Enter` opens the folder or file, `Space` shows what is inside, `Backspace` goes up one level, `d` goes to the next drive (Windows), `Esc` cancels. You can also type or paste a path in the box at the top (`Shift+Tab` goes there). |
| `/` | Go to the search box (name contains the text, any case) |
| `t` | Cycle the file type filter: all, csv, tsv, xlsx, xls, ods |
| `d` | Go to the date boxes (`From` and `To`, as `YYYY-MM-DD`) |
| `c` | Columns / Rows menu: choose the columns to show (Space = toggle) and how many Head and Tail rows (a number, or `max` = up to 1,000). Tab moves between the boxes, Enter applies. Rows go back to 10 + 10 when another file or sheet is opened |
| `p` | (Footer: `Preview / File`) In a short window (under 28 rows) the Preview is hidden; `p` switches between the Preview (full screen) and the other panels. Picking a file in a short window opens the Preview by itself. A tall window shows the Preview all the time, however narrow it is. |
| `i` | In a narrow window (under 100 columns) the Profile is hidden and Files use the room; `i` shows the Profile full screen and toggles back. Sheets / Tables stays on screen while a workbook is open. A wide window shows the Profile all the time, however short it is. |
| `g` / `G` | Jump to the next / previous panel: Files, Profile, Sheets / Tables, Preview. The panel with focus shows a `▸` in its title. Sheets / Tables is skipped when it is hidden. |
| `j` `k` `h` `l` | Move like Vim inside the panel that has focus: `j`/`k` move down/up (in Files, the row cursor), `h`/`l` scroll left/right. Arrow keys, PageUp/PageDown, Home and End work too. |
| `o` | Open the active file (the one marked `●`; the file under the cursor when none is open) in the program your system uses for it (Excel or LibreOffice for workbooks, your spreadsheet or text editor for CSV and TSV). Works on Windows, macOS and Linux (Linux needs `xdg-open`). |
| `F5` | Scan the disk again to pick up new or changed files |
| `Esc` | Step back: leave the full-screen Preview or Profile, then return to the file list, then close the open file (clears Preview, Profile and the `●` mark) |
| `q` | Quit |

The date filter uses each file's **modified date**. Either box can be left
empty, and both dates are included. A bad date turns the box red and is ignored.

Searching and filtering use the list that is already loaded, so they are
instant. Press `F5` to see files that were added or changed after `qtdv` started.

## Large files

Files over **50 MB** ask first: `Large file (X MB). Load anyway?` Press `y` to
load or `n` to cancel. The whole file is read so the last rows and the full
statistics are correct.

## Messages you may see

| Message | What it means |
|---------|---------------|
| File in use, try again | The file is open or locked (common with Excel and OneDrive) |
| Workbook is password-protected and cannot be read | Remove the password first |
| Cannot read ... | The file is damaged or not really that type |
| No supported files in this folder | The folder has no table files. Press `b` to browse to another one, or start with `-r 1` to include subfolders |
| No files match the filters | The search box, the dates or the type hide every file |

## Good to know

- CSV columns that look like codes stay as text, so nothing is lost: leading zeros (`00123`),
  a plus sign (`+15551234`) and codes such as `12E4`.
- The totals row of an Excel Table is not shown when you pick the Table, because it is not data.
  Pick the sheet to see it.
- Columns with a blank or repeated header get a name such as `Unnamed: 2` or
  `name.1`.
- Excel formulas show their last saved value.
- A CSV or TSV row with **more fields than the header** (usually an unquoted comma inside a
  value) is still shown: the extra values are cut, and a yellow warning above the Preview names
  each such row (`line 10: 4 fields instead of 3, extra values cut`). Only the first 10 are
  listed; after that one line says `10+ rows had extra fields` and gives the total. The status
  line shows a short summary. A comma inside quotes is part of the value and gives no warning.

## Project layout

See [src/qtdv/README.md](src/qtdv/README.md) for what each module does,
[tests/README.md](tests/README.md) for how to run the tests, and
[docs/README.md](docs/README.md) for the design and plan.

## Built with

Designed and directed by Jose Urena, with help from an AI assistant:

- **Claude** (Anthropic): code, tests and documentation.

The portable builds are made with [BeeWare Briefcase](https://briefcase.beeware.org/). The screen uses
[Textual](https://textual.textualize.io/), and [pandas](https://pandas.pydata.org/) reads the files.

## Roadmap

1. **Phase 1 (this version):** view only.
2. **Phase 2:** edit cell values in `.csv` and `.tsv` files and save to the file or as a copy.
3. **Phase 3:** add and delete rows and columns, and rename columns, in `.csv` and `.tsv` files.

Excel and LibreOffice files (`.xlsx`, `.xlsm`, `.xls`, `.ods`) stay view-only on purpose:
saving them with pandas can lose formatting and formulas. Press `o` to open them in
their own program instead.
4. **Maybe later:** DuckDB for very large CSV files (needs approval first), and a
   filter by level.
