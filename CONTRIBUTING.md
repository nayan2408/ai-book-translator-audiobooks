# Contributing

Thank you for helping.

## Your first contribution

Pick one of the [good first issues](https://github.com/rohitdavas/ai-book-translator-audiobooks/contribute).
Say in a comment that you are taking it, and start; there is no need to wait for an answer.

- **No coding:** try the reader on your phone, judge a translated page, or run the Windows setup.
  A comment or a filled-in form is the whole job.
- **A little Python:** the narrator says some things wrongly, such as "Lt. Smith". Each of these is
  a few lines and a test. You need no graphics card and no models, only Python 3.10 to 3.13 and ffmpeg:

```bash
# Fork the project on GitHub first, then, in your copy:
python3.13 -m venv .venv      # or 3.10, 3.11, 3.12; not newer
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m kit.tests
.venv/bin/python -c "from kit.narrate import speakable; print(speakable('Dr. Lee paid £3.'))"
```

(On Windows, `py -3.13 -m venv .venv`, then `.venv\Scripts\python` in place of `.venv/bin/python`.)

The last line shows what the narrator will be given to say. For these text fixes you can
skip the short book asked for below; say so in the pull request. Stuck? Ask in the issue.

## Most useful right now

- Try `setup.bat` on Windows and say how it went. Linux other than Ubuntu 22.04 helps too.
- Run a full-length book from start to finish.
- Try the 30B model.
- Audition an [open source voice](docs/whiteboards/models.md) on a page of a book and
  [say how it sounded](https://github.com/rohitdavas/ai-book-translator-audiobooks/issues/new?template=voice-audition.yml).
- Read another language? [Show us a passage](https://github.com/rohitdavas/ai-book-translator-audiobooks/issues/new?template=translation.yml)
  that was translated badly.
- Report a book that comes out wrong.

[ROADMAP.md](ROADMAP.md) says what comes next.

## Questions and ideas

Ask in [Discussions](https://github.com/rohitdavas/ai-book-translator-audiobooks/discussions).
Issues are for faults, test results and jobs to be done.

## Reporting a problem

[Open an issue](https://github.com/rohitdavas/ai-book-translator-audiobooks/issues/new/choose)
and pick the form that fits. Please **do not attach
books that are under copyright**; a few lines that show the problem, or a link to a
public-domain book, are enough. What a command prints can contain your user name in
folder paths: look before you paste.

## Changing the code

```bash
./setup.sh
.venv/bin/python -m kit.tests    # seconds; downloads and loads no models
```

- Run the tests, then make one short book from start to finish.
- For a bug, add a case to `kit/tests.py` that fails without your fix.
- Keep it to two main scripts, `translate.py` and `audiobook.py`. The rest is internal.
- It must keep working on Mac, Windows and Linux: use `pathlib`, and pass
  `encoding="utf-8"` when reading or writing text.
- Everything the kit downloads or makes stays inside its own folder.
- A new dependency goes into `requirements.txt` and `THIRD_PARTY.md`, and its licence
  must be compatible with GPL-3.0. A new download needs a SHA-256 checksum.
- Help with getting round DRM is not accepted.

[docs/EXTENDING.md](docs/EXTENDING.md) has recipes for the usual additions.
[AGENTS.md](AGENTS.md) explains the code and the traps already hit; it is written for AI
agents, but reads well for people too.

## Using an AI agent

Welcome, and expected: this project is AI first. The same standard holds for all code:

- You have read the change and can explain it. You are its author, not the agent.
- You ran the tests and made a short book yourself, and listened to it.
- Say in the pull request that an agent helped, and what you did not test.
- One change per pull request. Large unasked-for rewrites will be turned down.

By contributing you agree that your work is under the [MIT licence](LICENSE).
