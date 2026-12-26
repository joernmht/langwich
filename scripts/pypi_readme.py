"""Make README.md readable on PyPI: turn links into the repository into full URLs.

PyPI shows the README as the project page, but resolves ``docs/quality.md`` or
``<img src="docs/assets/…">`` against pypi.org, where they lead nowhere. The
release workflow therefore rewrites the README of its own checkout before it
builds the packages, with every link pinned to the release tag::

    python3 scripts/pypi_readme.py v3.0.0              # rewrite README.md in place
    python3 scripts/pypi_readme.py v3.0.0 -o out.md    # write a copy instead

Pictures (``<img src>`` and ``![alt](…)``) point to the file itself, everything
else to its page on GitHub. Links that already have a scheme (``https:``, ``mailto:``) and links into the
page itself (``#quick-start``) stay as they are. The README in git keeps its
relative links, which GitHub resolves for every branch and tag.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
README = REPO_ROOT / "README.md"
REPOSITORY = "joernmht/langwich"

# ![alt](target): an image, which needs the file itself, not GitHub's page about it
_MD_IMAGE_RE = re.compile(r"(!\[[^\]]*\]\()([^)\s]+)")
# [text](target) and [text](target "title"); the target has no spaces
_MD_LINK_RE = re.compile(r"(\]\()([^)\s]+)")
_HTML_ATTR_RE = re.compile(r"""(\b(?:src|href)=["'])([^"']+)""")
_ABSOLUTE_RE = re.compile(r"^(?:[a-zA-Z][a-zA-Z0-9+.-]*:|#|//)")


def absolute_links(text: str, ref: str, repository: str = REPOSITORY) -> str:
    """``text`` with every link into the repository as a full URL at ``ref``."""
    pages = f"https://github.com/{repository}/blob/{ref}/"
    raw = f"https://raw.githubusercontent.com/{repository}/{ref}/"

    def rewrite(base: str, match: re.Match[str]) -> str:
        target = match.group(2)
        if _ABSOLUTE_RE.match(target):
            return match.group(0)
        return match.group(1) + base + target.removeprefix("./")

    def attribute(match: re.Match[str]) -> str:
        return rewrite(raw if match.group(1).startswith("src") else pages, match)

    # images first: the link pass then finds them absolute and leaves them alone
    text = _MD_IMAGE_RE.sub(lambda m: rewrite(raw, m), text)
    text = _MD_LINK_RE.sub(lambda m: rewrite(pages, m), text)
    return _HTML_ATTR_RE.sub(attribute, text)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("ref", help="the tag or branch the links point to, e.g. v3.0.0")
    parser.add_argument("-o", "--output", type=Path, default=README,
                        help="where to write the result (default: README.md itself)")
    args = parser.parse_args(argv)
    text = README.read_text(encoding="utf-8")
    result = absolute_links(text, args.ref)
    args.output.write_text(result, encoding="utf-8")
    changed = sum(a != b for a, b in zip(text.splitlines(), result.splitlines()))
    print(f"Wrote {args.output}: links on {changed} lines now point to {REPOSITORY} at {args.ref}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
