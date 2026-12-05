#!/usr/bin/env python3
"""Regenerate (or --check) the Go apps' stroke, alphabet and kanji files
from the pinned squirrel-lang-data submodule.

This repo is mounted at SquirrelGo-Apps/shared in each app. Only files that
already exist in that checkout are written or checked, so a Kana-only repo
is not failed for missing Kanji files.

    tools/gen-app-data.py            # write existing files
    tools/gen-app-data.py --check    # exit 1 if any existing file is stale
    tools/gen-app-data.py --self-check  # generators run against the pin (CI)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

SHARED = Path(__file__).resolve().parent.parent
DATA = SHARED / "data"
TOOLS = DATA / "tools"


def apps_root() -> Path:
    """SquirrelGo-Apps/ when this repo is a submodule there; otherwise none."""
    parent = SHARED.parent
    if parent.name == "SquirrelGo-Apps":
        return parent
    return parent


def load_tools():
    if not (TOOLS / "gen_strokes.py").is_file():
        sys.exit(
            f"{DATA} is missing the data tools; run: git submodule update --init data"
        )
    sys.path.insert(0, str(TOOLS))
    import gen_alphabets  # noqa: WPS433
    import gen_characters  # noqa: WPS433
    import gen_strokes  # noqa: WPS433
    import lib  # noqa: WPS433

    return gen_strokes, gen_alphabets, gen_characters, lib


def built_files(gen_strokes, gen_alphabets, gen_characters, lib, apps: Path):
    """{absolute path: text} for every file the three generators would write."""
    command = "python3 SquirrelGo-Apps/shared/tools/gen-app-data.py"
    files = {}
    for path, text in gen_strokes.build(DATA, apps, command).items():
        files[Path(path)] = text
    for rel, text in gen_alphabets.build(DATA, command).items():
        files[apps / rel] = text
    kanji = apps / "squirrelgo-characters/squirrelgo-kanji/www/data/kanji.js"
    _, readings, table = gen_characters.load(DATA)
    files[kanji] = gen_characters.kanji_app_file(
        readings, table, lib.data_commit(DATA),
        "python3 data/tools/gen_characters.py --kanji-app www/data/kanji.js",
    )
    return files


def existing(files: dict[Path, str]) -> dict[Path, str]:
    return {path: text for path, text in files.items() if path.is_file()}


def write_or_check(files: dict[Path, str], check: bool, lib, command: str) -> int:
    """lib.write_outputs wants {relative path: text} plus an out_dir."""
    if not files:
        print("no generated app files in this checkout")
        return 0
    # Group by parent so each dest is written under its own directory.
    # write_outputs joins out_dir / rel, so use each file's parent as out_dir
    # and the name as rel — but several files can share a parent.
    stale = 0
    by_parent: dict[Path, dict[str, str]] = {}
    for path, text in files.items():
        by_parent.setdefault(path.parent, {})[path.name] = text
    for parent, group in by_parent.items():
        stale |= lib.write_outputs(group, parent, check, command)
    return stale


def self_check(gen_strokes, gen_alphabets, gen_characters, lib) -> int:
    """Run the generators against the pin. No app tree is required."""
    dummy = Path("/tmp/sg-apps-dummy")
    files = built_files(gen_strokes, gen_alphabets, gen_characters, lib, dummy)
    if len(files) < 10:
        print(f"--self-check: expected many generated files, got {len(files)}")
        return 1
    names = {p.as_posix() for p in files}
    needed = [
        "hiragana.js",
        "katakana.js",
        "kana-strokes.js",
        "kana.js",
        "kanji.js",
        "latin.js",
        "klingon.js",
    ]
    missing = [n for n in needed if not any(p.endswith("/" + n) or p.endswith(n) for p in names)]
    if missing:
        print("--self-check: missing outputs:", ", ".join(missing))
        return 1
    print(f"--self-check: {len(files)} files from squirrel-lang-data {lib.data_commit(DATA)}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--apps", type=Path, help="SquirrelGo-Apps/ (default: this repo's parent when mounted there)")
    ap.add_argument("--check", action="store_true", help="write nothing; exit 1 if any existing file is stale")
    ap.add_argument("--self-check", action="store_true", help="run the generators against the pin; no app files needed")
    args = ap.parse_args(argv)
    gen_strokes, gen_alphabets, gen_characters, lib = load_tools()
    if args.self_check:
        return self_check(gen_strokes, gen_alphabets, gen_characters, lib)
    apps = (args.apps or apps_root()).resolve()
    if not apps.is_dir():
        sys.exit(f"SquirrelGo-Apps/ not found at {apps}")
    command = "python3 SquirrelGo-Apps/shared/tools/gen-app-data.py"
    files = existing(built_files(gen_strokes, gen_alphabets, gen_characters, lib, apps))
    return write_or_check(files, args.check, lib, command)


if __name__ == "__main__":
    sys.exit(main())
