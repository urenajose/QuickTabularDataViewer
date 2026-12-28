# Portable builds with BeeWare Briefcase

**Created:** 2026-12-28 11:20 AM -05:00
**Status:** Done 2026-12-28.
**Goal:** A person downloads one file for Windows or Linux and runs qtdv. No Python and no installer.

## What gets shipped

| System | File | How it is used |
|--------|------|----------------|
| Windows x64 | `qtdv-<version>-windows-x64.zip` | Extract, run `qtdv.exe` |
| Linux x86_64 | `qtdv-<version>-x86_64.AppImage` | `chmod +x`, run (needs FUSE) |
| Linux x86_64 | `qtdv-<version>-linux-x86_64.tar.gz` | Extract, run `./qtdv` (no FUSE needed) |

Briefcase cannot make a single-file Windows `.exe`; its portable format is a ZIP with the `.exe` and its
libraries. `SHA256SUMS-windows.txt` and `SHA256SUMS-linux.txt` list the checksums. Nothing is signed.

## Facts proved by a trial build (Briefcase 0.4.8, Python 3.13)

1. `odfpy` has no wheel, and Briefcase accepts only wheels. Fix: `requirement_installer_args = ["--no-binary", "odfpy"]`.
2. The AppImage template in Briefcase 0.4.5 to 0.4.8 fails (`host_arch` is missing). Fix: `template_branch = "v0.4.4"`
   plus `support_revision = "3.13.18+20261110"` so the bundled Python stays current.
3. `appimagetool` needs the `file` command. Debian here lacks it and sudo needs a password. `apt-get download` plus
   `dpkg-deb -x` into a private folder and a small wrapper works without root.
4. Briefcase warns that AppImages cannot use binary wheels. For this app they do work: pandas and numpy loaded, and
   the interface ran from the bundle. The highest glibc needed is 2.27.
5. An AppImage does not start where FUSE is missing (this WSL Debian). Hence the `.tar.gz`, made from the same AppDir.
6. The stub reads `BRIEFCASE_MAIN_MODULE`, but a smoke test must not ship inside the product.
7. `sources` also copies the `working_version_tested.*` backups into the bundle. They must be removed (`cleanup_paths`).

## Added after a review of the plan

1. `.gitignore` does not list `build/`, `dist/` or `logs/`, so build output could be committed. Add them.
2. The Windows `qtdv.exe` ignores `PYTHONPATH`, so the smoke test cannot sit outside the bundle there. Copy the
   extracted ZIP to a temporary folder and add the test to that copy only. The shipped ZIP never contains it.
3. The build scripts must ask for Python 3.13 by name, because the Linux `support_revision` is for 3.13 only and this
   computer's default is 3.15.

## Bugs to fix

1. **Malformed CSV/TSV rows fail on pandas 3.1** (`loader.py`, `_read_csv_cutting_extra_fields`). pandas 3.0.6 cut
   extra fields; 3.1.2 raises `ParserError: Expected 4 fields in line 10, saw 6`. Fresh installs get 3.1.2.
   Pass `on_bad_lines=` a function that cuts the row to the header width. Same result on both versions.
2. **`o` on Linux leaks the bundle's environment** (`opener.py`). AppRun exports `PYTHONPATH`, so a program started
   through `xdg-open` (LibreOffice uses Python) would load qtdv's libraries. Pass a cleaned `env` to the child only
   when running from the bundle (`APPDIR` is set).
3. **`textual-dev` is a runtime dependency** (already in `TODO.md`). Move it to the `dev` group; it makes the bundle bigger.
4. **No `python -m qtdv`**. Briefcase needs `src/qtdv/__main__.py`.
5. **The version is written in two places.** Add `qtdv --version` and a test that both places agree.
6. **Found later by trying awkward files:** UTF-16 text, codes such as `12E4`, the totals row and the missing header
   row of Excel Tables, chart tabs, and very long values. See `CHANGELOG.md`.

## Steps

1. Back up each script or config file to `working_version_tested.<name>` beside it before the first edit.
2. For each bug: write a failing test, fix it, see it pass.
3. `pyproject.toml`: license metadata, `[tool.briefcase]`, app, and AppImage sections.
4. `packaging/build_portable.ps1` and `packaging/build_linux.sh`: check tools, build in a clean copy outside the repo,
   run the smoke test on the finished archive, copy to `dist/`, write checksums. Each has help and a readme section.
   Neither installs anything system-wide. The Linux script works on a computer that already has `file`, and
   explains the no-root route when it does not.
5. `packaging/smoke_test.py`: load every sample file, then drive the real interface without a screen. It runs with
   the bundled Python and bundled libraries: from outside the bundle on Linux, from a temporary copy on Windows.
6. Docs: README download section, CHANGELOG, TODO, `src/qtdv/README.md`, `docs/README.md`.

## Accepted when

- All tests pass on pandas 3.0.6 and 3.1.2, on Windows and Linux.
- The smoke test passes on the extracted ZIP, the `.tar.gz` and the AppImage contents.
- `--help` and `--version` return 0 and a bad folder returns 2, from the finished files.
- The interface opens in a real terminal on both systems.
- No backups or development tools are in the bundles. Existing uncommitted work is untouched. Nothing is committed.
