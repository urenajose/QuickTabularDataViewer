"""Check a finished portable build. The build scripts run this with the bundled Python.

Usage: smoke_test <folder with the sample files> <expected version>
It loads every sample file with the bundled libraries, then drives the real interface without a screen.
"""

from __future__ import annotations

import asyncio
import importlib.util
import platform
import sys
import warnings
from pathlib import Path

import pandas as pd

import qtdv
from qtdv.loader import LoaderError, list_sheets, load_table
from qtdv.profiler import profile
from qtdv.scanner import SUPPORTED_EXTENSIONS
from qtdv.ui.app import QtdvApp


def check_files(folder: Path) -> list[str]:
    """Load every sample. Only the password-protected one may fail, and it must fail politely."""
    problems = []
    seen = set()
    for path in sorted(folder.iterdir()):
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS or path.name.startswith("~$"):
            continue
        seen.add(path.suffix.lower())
        locked = "password" in path.name
        try:
            list_sheets(path)
            table = load_table(path)
            profile(table)
        except LoaderError as exc:
            if not locked or "password" not in str(exc):
                problems.append(f"{path.name}: {exc}")
            continue
        if locked or table.empty:
            problems.append(f"{path.name}: expected a different result, got {table.shape}")
    missing = {".csv", ".tsv", ".xls", ".xlsx", ".ods"} - seen
    if missing:
        problems.append(f"no sample file for: {', '.join(sorted(missing))}")
    return problems


async def check_interface(folder: Path) -> list[str]:
    """Open the first file the way a person does: press Enter and wait for the table."""
    app = QtdvApp(folder)
    async with app.run_test(size=(140, 45)) as pilot:
        await app.workers.wait_for_complete()
        await pilot.pause()
        await pilot.press("enter")
        for _ in range(100):  # up to 10 seconds
            await pilot.pause(0.1)
            if app.df is not None:
                return []
        return [f"the interface did not show a table: {app.status_message}"]


def check_bundle(expected_version: str) -> list[str]:
    problems = []
    package = Path(qtdv.__file__).parent
    if qtdv.__version__ != expected_version:
        problems.append(f"version is {qtdv.__version__}, expected {expected_version}")
    problems += [f"backup file in the bundle: {p.name}" for p in package.rglob("working_version_tested*")]
    problems += [f"development tool in the bundle: {m}" for m in ("pytest", "textual_dev") if importlib.util.find_spec(m)]
    if Path(pd.__file__).parents[1].name != "app_packages":
        problems.append(f"pandas was not loaded from the bundle: {pd.__file__}")
    return problems


def main() -> int:
    warnings.simplefilter("ignore")
    folder, version = Path(sys.argv[1]), sys.argv[2]
    print(f"Python {platform.python_version()}, pandas {pd.__version__}, {platform.platform()}")
    problems = check_bundle(version) + check_files(folder) + asyncio.run(check_interface(folder))
    for problem in problems:
        print(f"FAILED: {problem}")
    print("Smoke test: " + ("FAILED" if problems else "passed"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
