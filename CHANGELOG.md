# Changelog

What changed for people who use langwich, newest first. Each release has a section
`## <version>`; the release workflow publishes that section as the release notes
(`scripts/release_check.py`).

## 3.0.0

The first release on PyPI: `pipx install langwich`.

langwich 3 is a new program. An AI model of your choice writes a short story in scenes, with
true facts woven in, plus every task and its answer, as one `langwich/3` JSON file. langwich
checks the file, puts the tasks in lesson order and typesets a black-and-white PDF for paper or
an e-reader.

- **The contract, `langwich/3`:** a story in scenes with characters, facts, vocabulary and
  grammar notes, optionally one episode of a series; 13 task kinds on an 8-stage lesson arc
  (before you read → scene by scene → your turn → take it further).
- **Any AI:** `langwich prompt` prints a complete brief for the model. `--image` builds the story
  around a photo, `--continue` writes the next episode, `--from-text` starts from your own text,
  `--compact` is for small local models.
- **Checked before it is printed:** `langwich validate` reports every problem with its place and
  a fix, and `--prompt` turns the report into a repair request for the model. `--quality` adds
  the design rubric, 50 deterministic rules for story, lesson and items.
- **Made for paper:** bundled fonts, glosses beside each scene,
  A4 or `--page epaper`, solutions at the end, in a second file or left out. The same file and
  seed always give the same PDF.
- **Offline:** langwich calls no AI service and stores no key; the renderer loads nothing but the
  picture a worksheet names.
- **Without a terminal:** `langwich-skill.zip`, attached to this release, makes worksheets in a
  chat in the Claude apps.
- **Ten example worksheets** for German, French, Spanish, Portuguese, Dutch, Polish, Czech,
  Danish and Italian, in `examples/`.

Gone since langwich 2: the heuristic generator, the exercise graph and the ReportLab engine.
A langwich 2 file is upgraded with `langwich prompt --from-json OLD.json`. The licence is now
Apache-2.0 (was MIT).
