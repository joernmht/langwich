"""The release: tag, version and changelog agree, and the workflow is the one PyPI trusts.

PyPI's trusted publisher names this repository, the workflow file ``release.yml``
and no environment. The upload is refused when one of them differs, and a version
that reached PyPI can never be replaced, so these tests hold the workflow to it.
"""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
import yaml

import langwich

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = REPO_ROOT / ".github" / "workflows"
RELEASE = WORKFLOWS / "release.yml"


def _script(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / "scripts" / f"{name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


release_check = _script("release_check")
pypi_readme = _script("pypi_readme")


def _workflow(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    # YAML 1.1 reads the key `on` as the boolean true
    data["on"] = data.pop(True, data.get("on"))
    return data


# ---------------------------------------------------------------------------
# release_check.py
# ---------------------------------------------------------------------------

CHANGELOG = """# Changelog

## 3.1.0

- large print

## 3.0.0 (first release)

- everything

## 2.9.0
"""


def test_the_tag_must_be_v_plus_the_version():
    assert release_check.check("v3.1.0", "3.1.0", CHANGELOG) == "- large print\n"
    for tag in ("3.1.0", "v3.1", "v3.1.0rc1", "V3.1.0", "v3.0.0"):
        with pytest.raises(release_check.ReleaseError, match="expected the tag 'v3.1.0'"):
            release_check.check(tag, "3.1.0", CHANGELOG)


def test_the_notes_are_the_section_of_that_version():
    assert release_check.release_notes("3.0.0", CHANGELOG) == "- everything\n"
    with pytest.raises(release_check.ReleaseError, match="no section '## 3.2.0'"):
        release_check.release_notes("3.2.0", CHANGELOG)
    with pytest.raises(release_check.ReleaseError, match="is empty"):
        release_check.release_notes("2.9.0", CHANGELOG)


def test_the_version_is_read_from_the_source():
    assert release_check.source_version() == langwich.__version__


def test_the_changelog_covers_the_current_version(capsys: pytest.CaptureFixture[str]):
    assert release_check.main([f"v{langwich.__version__}"]) == 0
    assert "OK" in capsys.readouterr().out
    assert release_check.main([f"v{langwich.__version__}.post1"]) == 1
    assert "release check failed" in capsys.readouterr().err


def test_the_notes_can_be_written_to_a_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    out = tmp_path / "notes.md"
    assert release_check.main(["-o", str(out)]) == 0
    capsys.readouterr()
    notes = out.read_text(encoding="utf-8")
    assert notes.strip() and not notes.startswith("#")


# ---------------------------------------------------------------------------
# pypi_readme.py
# ---------------------------------------------------------------------------


def test_links_into_the_repository_become_full_urls():
    text = ('[rubric](docs/quality.md) and [`examples/`](./examples/) and '
            '<img src="docs/assets/a.png" alt="x"> <a href="LICENSE">licence</a>')
    result = pypi_readme.absolute_links(text, "v9.9.9")
    blob = "https://github.com/joernmht/langwich/blob/v9.9.9/"
    assert f"[rubric]({blob}docs/quality.md)" in result
    assert f"[`examples/`]({blob}examples/)" in result
    assert 'src="https://raw.githubusercontent.com/joernmht/langwich/v9.9.9/docs/assets/a.png"' \
        in result
    assert f'href="{blob}LICENSE"' in result


def test_markdown_images_point_to_the_file_itself():
    # GitHub's /blob/ page is HTML: an image there shows as broken on PyPI
    text = "![page](docs/assets/p.png) [![badge](./docs/b.svg)](docs/quality.md) [a](b.md)"
    result = pypi_readme.absolute_links(text, "v9.9.9")
    raw = "https://raw.githubusercontent.com/joernmht/langwich/v9.9.9/"
    blob = "https://github.com/joernmht/langwich/blob/v9.9.9/"
    assert result == (f"![page]({raw}docs/assets/p.png) "
                      f"[![badge]({raw}docs/b.svg)]({blob}docs/quality.md) [a]({blob}b.md)")
    assert pypi_readme.absolute_links("![x](https://example.org/x.png)", "v1") \
        == "![x](https://example.org/x.png)"


def test_other_links_stay_as_they_are():
    text = ('[site](https://joernmht.github.io/langwich/) [top](#quick-start) '
            '[mail](mailto:a@example.org) <img src="https://example.org/a.png">')
    assert pypi_readme.absolute_links(text, "v1") == text


def test_the_readme_has_no_relative_link_left():
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    result = pypi_readme.absolute_links(readme, "v9.9.9")
    targets = re.findall(r"\]\(([^)\s]+)", result) + re.findall(r'\b(?:src|href)="([^"]+)', result)
    relative = [t for t in targets if not re.match(r"(?:https?:|mailto:|#)", t)]
    assert targets and not relative, relative
    # and every rewritten link names a file or folder that exists
    for target in targets:
        match = re.match(r"https://(?:github\.com/joernmht/langwich/blob|"
                         r"raw\.githubusercontent\.com/joernmht/langwich)/v9\.9\.9/([^#]+)", target)
        if match:
            assert (REPO_ROOT / match.group(1)).exists(), target


# ---------------------------------------------------------------------------
# release.yml
# ---------------------------------------------------------------------------


def test_the_workflow_file_is_the_one_pypi_trusts():
    # pypi.org → langwich → Publishing: workflow "release.yml", environment: none
    assert RELEASE.is_file()
    workflow = _workflow(RELEASE)
    publish = workflow["jobs"]["publish"]
    assert "environment" not in publish, "PyPI's trusted publisher names no environment"
    assert publish["permissions"] == {"id-token": "write"}
    uploads = [step["uses"] for step in publish["steps"] if "uses" in step]
    # by commit, not by a branch or tag that can move: this step holds the right to publish
    assert any(re.fullmatch(r"pypa/gh-action-pypi-publish@[0-9a-f]{40}", u) for u in uploads), \
        uploads
    text = RELEASE.read_text(encoding="utf-8")
    assert "PYPI_TOKEN" not in text and "password:" not in text, "no stored token"


def test_only_a_version_tag_publishes():
    workflow = _workflow(RELEASE)
    assert workflow["on"]["push"] == {"tags": ["v*"]}
    assert set(workflow["on"]) == {"push", "workflow_dispatch"}
    for name in ("publish", "github-release"):
        assert workflow["jobs"][name]["if"] == "github.ref_type == 'tag'", name


def test_nothing_is_published_before_the_checks_passed():
    jobs = _workflow(RELEASE)["jobs"]
    assert jobs["ci"]["uses"] == "./.github/workflows/ci.yml"
    assert "workflow_call" in _workflow(WORKFLOWS / "ci.yml")["on"]
    assert set(jobs["publish"]["needs"]) == {"ci", "try"}
    assert jobs["try"]["needs"] == "build" and jobs["build"]["needs"] == "check"
    assert jobs["ci"]["needs"] == "check"
    assert jobs["github-release"]["needs"] == "publish"
    check = "\n".join(step.get("run", "") for step in jobs["check"]["steps"])
    assert 'scripts/release_check.py "$GITHUB_REF_NAME"' in check
    assert "merge-base --is-ancestor" in check, "the tag must be on main"


def test_a_release_tag_runs_ci_once():
    # release.yml calls ci.yml for the tag; ci.yml's own push trigger must not run it again,
    # and must still run for every branch (a tags filter alone would switch branches off)
    push = _workflow(WORKFLOWS / "ci.yml")["on"]["push"]
    assert push == {"branches": ["**"], "tags-ignore": ["v*"]}


def test_the_wheel_is_tried_alone_on_linux_and_macos():
    job = _workflow(RELEASE)["jobs"]["try"]
    assert set(job["strategy"]["matrix"]["os"]) == {"ubuntu-latest", "macos-latest"}
    assert not any("checkout" in step.get("uses", "") for step in job["steps"]), \
        "a checkout beside the wheel would hide files the wheel lacks"
    run = "\n".join(step.get("run", "") for step in job["steps"])
    assert "install dist/*.whl" in run and "langwich render" in run and ".pdf" in run


def test_permissions_are_as_small_as_they_can_be():
    workflow = _workflow(RELEASE)
    assert workflow["permissions"] == {"contents": "read"}
    writers = {name for name, job in workflow["jobs"].items()
               if "write" in (job.get("permissions") or {}).values()}
    assert writers == {"publish", "github-release"}
    assert workflow["jobs"]["github-release"]["permissions"] == {"contents": "write"}


def test_the_release_ships_the_skill_and_the_notes():
    jobs = _workflow(RELEASE)["jobs"]
    build = "\n".join(step.get("run", "") for step in jobs["build"]["steps"])
    assert "scripts/build_skill.py" in build and "scripts/release_check.py -o" in build
    # the skill packs README.md: it is built before the README is rewritten for PyPI
    assert build.index("build_skill.py") < build.index("pypi_readme.py") < build.index("-m build")
    release = "\n".join(step.get("run", "") for step in jobs["github-release"]["steps"])
    assert "langwich-skill.zip" in release and "--notes-file" in release and "dist/*" in release


def test_the_sdist_ships_the_changelog():
    manifest = (REPO_ROOT / "MANIFEST.in").read_text(encoding="utf-8")
    assert re.search(r"^include .*\bCHANGELOG\.md\b", manifest, re.MULTILINE)
