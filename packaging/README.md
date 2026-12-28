# Portable builds

**Created:** 2026-12-28 11:45 AM -05:00

These scripts make versions of qtdv that run without installing anything, not even Python. They use
[BeeWare Briefcase](https://briefcase.beeware.org/).

## Build

```powershell
.\packaging\build_portable.ps1                    # Windows and Linux (Linux is built in WSL2)
.\packaging\build_portable.ps1 -Target Windows    # only one of them
.\packaging\build_portable.ps1 -Target Linux -Distribution Debian
```

On a Linux computer: `packaging/build_linux.sh`. Both scripts have `--help`.

The files are written to `dist/`, which git ignores. Each build takes about a minute.

| File | For |
|------|-----|
| `qtdv-<version>-windows-x64.zip` | Windows 10 or 11, 64-bit |
| `qtdv-<version>-linux-x86_64.tar.gz` | 64-bit Linux, nothing else needed |
| `qtdv-<version>-x86_64.AppImage` | 64-bit Linux with FUSE, one single file |
| `SHA256SUMS-*.txt` | checksums, to confirm a download is complete |

## What is needed

- **Windows:** `uv`. For the Linux files, also WSL2.
- **Linux:** `uv`, or Python 3.13 with its `venv` module.

Nothing is installed system-wide. Linux tools are kept in `~/.cache/qtdv-build`; you can delete that folder.

## What each file here does

| File | Job |
|------|-----|
| `build_portable.ps1` | Builds and tests the Windows ZIP, and starts the Linux build in WSL2. |
| `build_linux.sh` | Builds and tests the two Linux files. |
| `smoke_test.py` | Runs inside the finished build: loads every sample file and opens the real interface. |

A file reaches `dist/` only after its tests pass.

## Good to know

- **New version:** change it in `pyproject.toml` and in `src/qtdv/__init__.py`. A test checks that they match.
- **Not signed:** Windows SmartScreen may warn the first time. Signing needs a paid certificate.
- **No single `.exe`:** Briefcase does not make one. `qtdv.exe` must stay beside the files it came with.
- **Upgrading Briefcase or Python:** its version is in both build scripts. The Linux settings in `pyproject.toml`
  (`template_branch`, `support_revision`) work around a Briefcase bug and are for Python 3.13 only.
