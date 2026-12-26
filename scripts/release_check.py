"""Check that a release tag fits the sources, and print its release notes.

The release workflow (``.github/workflows/release.yml``) runs this before it
builds anything::

    python3 scripts/release_check.py v3.0.0                 # check only
    python3 scripts/release_check.py v3.0.0 -o notes.md     # and write the notes
    python3 scripts/release_check.py -o notes.md            # the notes of the current version

It fails (exit status 1) unless

* the tag, when one is given, is ``v`` + ``__version__`` from
  ``src/langwich/__init__.py``, and
* ``CHANGELOG.md`` has a section ``## <version>`` with text in it.

The notes are that section, without its heading. A package on PyPI cannot be
replaced, so a tag that does not fit must stop the release before the upload.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
INIT = REPO_ROOT / "src" / "langwich" / "__init__.py"
CHANGELOG = REPO_ROOT / "CHANGELOG.md"

_VERSION_RE = re.compile(r'^__version__\s*=\s*"([^"]+)"', re.MULTILINE)
_HEADING_RE = re.compile(r"^## +(\S+).*$", re.MULTILINE)


class ReleaseError(Exception):
    """The tag, the version and the changelog do not fit together."""


def source_version(init: Path = INIT) -> str:
    """``__version__``, read from the file (langwich need not be installed)."""
    match = _VERSION_RE.search(init.read_text(encoding="utf-8"))
    if not match:
        raise ReleaseError(f"{init.name} has no __version__")
    return match.group(1)


def release_notes(version: str, changelog_text: str) -> str:
    """The text of the changelog's ``## <version>`` section."""
    headings = list(_HEADING_RE.finditer(changelog_text))
    for i, heading in enumerate(headings):
        if heading.group(1) != version:
            continue
        end = headings[i + 1].start() if i + 1 < len(headings) else len(changelog_text)
        notes = changelog_text[heading.end():end].strip()
        if not notes:
            raise ReleaseError(f"CHANGELOG.md: the section for {version} is empty")
        return notes + "\n"
    raise ReleaseError(f"CHANGELOG.md has no section '## {version}'")


def check(tag: str, version: str, changelog_text: str) -> str:
    """The release notes for ``tag``; :class:`ReleaseError` when it does not fit."""
    if tag != f"v{version}":
        raise ReleaseError(
            f"the tag is {tag!r}, but __version__ is {version!r}: expected the tag 'v{version}'"
        )
    return release_notes(version, changelog_text)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("tag", nargs="?",
                        help="the release tag, e.g. v3.0.0 (default: v + the current version)")
    parser.add_argument("-o", "--output", type=Path, help="write the release notes to this file")
    args = parser.parse_args(argv)
    try:
        version = source_version()
        tag = args.tag or f"v{version}"
        notes = check(tag, version, CHANGELOG.read_text(encoding="utf-8"))
    except (ReleaseError, OSError) as exc:
        print(f"release check failed: {exc}", file=sys.stderr)
        return 1
    if args.output:
        args.output.write_text(notes, encoding="utf-8")
    print(f"OK: {tag} matches __version__, and CHANGELOG.md has its notes "
          f"({len(notes.splitlines())} lines).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
