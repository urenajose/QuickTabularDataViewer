#!/usr/bin/env bash
# Builds the portable Linux files (AppImage and tar.gz) with BeeWare Briefcase and tests them.
# Run with --help for details.
set -euo pipefail

BRIEFCASE_VERSION="0.4.8"
PYTHON_VERSION="3.13" # must match support_revision in pyproject.toml

say() { printf '\033[36m%s\033[0m\n' "$*"; }
fail() { printf '\033[31mERROR: %s\033[0m\n' "$*" >&2; exit 1; }

show_help() {
    cat <<'HELP'
Usage: packaging/build_linux.sh [OUTPUT_FOLDER]

Builds two files for 64-bit Intel/AMD Linux and tests both:
  qtdv-<version>-x86_64.AppImage         one file, needs FUSE
  qtdv-<version>-linux-x86_64.tar.gz     a folder, needs nothing

  OUTPUT_FOLDER   where the files go (default: dist/ in the project)
  -h, --help      show this help

Needs: bash, tar, and either uv or Python 3.13 with the venv module.
Nothing is installed system-wide. Tools are kept in ~/.cache/qtdv-build.
HELP
}

find_briefcase() { # sets the BRIEFCASE command
    if command -v uvx >/dev/null; then
        BRIEFCASE=(uvx --python "$PYTHON_VERSION" "briefcase==$BRIEFCASE_VERSION")
        return
    fi
    local python="python$PYTHON_VERSION" env="$CACHE/briefcase-$BRIEFCASE_VERSION"
    command -v "$python" >/dev/null || fail "Install uv, or Python $PYTHON_VERSION with its venv module."
    if [ ! -x "$env/bin/briefcase" ]; then
        say "Preparing Briefcase $BRIEFCASE_VERSION..."
        "$python" -m venv "$env"
        "$env/bin/pip" -q install "briefcase==$BRIEFCASE_VERSION"
    fi
    BRIEFCASE=("$env/bin/briefcase")
}

find_file_command() { # the AppImage tool needs "file"; without it, unpack a private copy (no root needed)
    command -v file >/dev/null && return
    local root="$CACHE/file"
    if [ ! -x "$root/bin/file" ]; then
        { command -v apt-get && command -v dpkg-deb; } >/dev/null || fail "Install the 'file' command, then run this again."
        say "The 'file' command is missing. Unpacking a private copy..."
        rm -rf "$root"
        mkdir -p "$root/bin" "$root/debs"
        local magic_library=libmagic1
        apt-cache show libmagic1t64 >/dev/null 2>&1 && magic_library=libmagic1t64
        (cd "$root/debs" && apt-get -qq download file libmagic-mgc "$magic_library")
        for package in "$root"/debs/*.deb; do dpkg-deb -x "$package" "$root"; done
        local library magic
        library=$(dirname "$(find "$root/usr" -name 'libmagic.so.1' -print -quit)")
        magic=$(find "$root/usr" -name 'magic.mgc' -print -quit)
        printf '#!/bin/sh\nLD_LIBRARY_PATH="%s" MAGIC="%s" exec "%s/usr/bin/file" "$@"\n' "$library" "$magic" "$root" >"$root/bin/file"
        chmod +x "$root/bin/file"
    fi
    PATH="$root/bin:$PATH"
    file /bin/sh >/dev/null || fail "The private copy of 'file' does not run. Delete $root and try again."
}

check_program() { # check_program <command...>: the three command line answers every build must give
    local code=0
    [ "$("$@" --version)" = "qtdv $VERSION" ] || fail "$1: --version gave the wrong answer"
    "$@" --help >/dev/null || fail "$1: --help failed"
    "$@" /no/such/folder 2>/dev/null || code=$?
    [ "$code" -eq 2 ] || fail "$1: a missing folder returned $code instead of 2"
}

check_bundle() { # check_bundle <AppDir>: run the smoke test with the bundled Python
    PYTHONPATH="$1/usr/app:$1/usr/app_packages" PYTHONDONTWRITEBYTECODE=1 \
        "$1/usr/python/bin/python3" -s "$PROJECT/packaging/smoke_test.py" "$PROJECT/tests/data" "$VERSION"
}

case "${1:-}" in
    -h | --help) show_help; exit 0 ;;
    -*) fail "Unknown option: $1 (try --help)" ;;
esac

PROJECT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
OUTPUT=${1:-$PROJECT/dist}
CACHE=${XDG_CACHE_HOME:-$HOME/.cache}/qtdv-build
[ "$(uname -s)-$(uname -m)" = "Linux-x86_64" ] || fail "This script builds on 64-bit Intel/AMD Linux only."
VERSION=$(sed -n 's/^version = "\(.*\)"\r\{0,1\}$/\1/p' "$PROJECT/pyproject.toml" | head -n 1)
[ -n "$VERSION" ] || fail "No version found in pyproject.toml."
mkdir -p "$CACHE" "$OUTPUT"
OUTPUT=$(cd "$OUTPUT" && pwd)
WORK=$(mktemp -d "${TMPDIR:-/tmp}/qtdv-build.XXXXXX")
trap 'rm -rf "$WORK"' EXIT

find_briefcase
find_file_command

say "Building qtdv $VERSION..."
mkdir "$WORK/source"
cp -r "$PROJECT"/{src,pyproject.toml,README.md,CHANGELOG.md,LICENSE} "$WORK/source"
if ! (cd "$WORK/source" && "${BRIEFCASE[@]}" package linux appimage --no-docker --no-input) >"$WORK/build.log" 2>&1; then
    tail -n 40 "$WORK/build.log" >&2
    fail "Briefcase could not build the app."
fi

APPIMAGE="$WORK/qtdv-$VERSION-x86_64.AppImage"
cp "$WORK/source/dist/qtdv-$VERSION-x86_64.AppImage" "$APPIMAGE"
chmod +x "$APPIMAGE"

FOLDER="qtdv-$VERSION-linux-x86_64"
mkdir "$WORK/$FOLDER"
cp -a "$WORK/source/build/qtdv/linux/appimage/qtdv.AppDir" "$WORK/$FOLDER/app"
cp "$PROJECT/LICENSE" "$PROJECT/README.md" "$WORK/$FOLDER"
cat >"$WORK/$FOLDER/qtdv" <<'LAUNCHER'
#!/bin/sh
# Starts qtdv from this folder, also through a symbolic link.
here=$(dirname "$(readlink -f "$0")")
exec "$here/app/AppRun" "$@"
LAUNCHER
chmod +x "$WORK/$FOLDER/qtdv"
tar -C "$WORK" --owner=0 --group=0 -czf "$WORK/$FOLDER.tar.gz" "$FOLDER"

say "Testing the tar.gz..."
mkdir "$WORK/check 1" "$WORK/check 2" # the space is deliberate: people have such folders
tar -C "$WORK/check 1" -xzf "$WORK/$FOLDER.tar.gz"
ln -s "$WORK/check 1/$FOLDER/qtdv" "$WORK/check 1/link"
check_program "$WORK/check 1/$FOLDER/qtdv"
check_program "$WORK/check 1/link"
check_bundle "$WORK/check 1/$FOLDER/app"

say "Testing the AppImage..."
(cd "$WORK/check 2" && "$APPIMAGE" --appimage-extract >/dev/null)
APPIMAGE_EXTRACT_AND_RUN=1 check_program "$APPIMAGE" # works with or without FUSE
check_bundle "$WORK/check 2/squashfs-root"

cp "$APPIMAGE" "$WORK/$FOLDER.tar.gz" "$OUTPUT"
(cd "$OUTPUT" && sha256sum "$(basename "$APPIMAGE")" "$FOLDER.tar.gz" >"SHA256SUMS-linux.txt")
printf '\033[32mDone. Files are in %s\033[0m\n' "$OUTPUT"
