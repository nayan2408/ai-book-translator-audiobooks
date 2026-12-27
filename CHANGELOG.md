# Changelog

## Unreleased

- A reader with the original and the translation side by side. The sentence being read
  aloud lights up in both, and pages turn with the voice or by swiping. It opens from the
  kit's page and works on the website with your own files. Tried in one browser (Chromium),
  on a chapter of four minutes.
- You choose the translation model. The page shows the size, source and folder of each, offers
  only those your computer can run, and downloads nothing before you say so. Setup no longer
  downloads one by itself.
- One look for every page: the website, the reader, the kit's page and the voice list
  (`website/theme.css`).
- Both scripts now also write `BOOK.reader.json`, which the reader needs.
- Setup works on Linux older than Ubuntu 24.04, such as 22.04: it compiles the translation
  program there. Tried on Ubuntu 22.04 with an NVIDIA RTX 4090 and CUDA 12.4.

## 0.1.0 (2026-12-26)

First public version.

- `translate.py`: ebooks in 102 languages to English (or another language), as EPUB,
  Word or Markdown.
- `audiobook.py`: English ebooks to `.m4b` with chapters and cover, in 54 voices.
- One browser page for both.
- Interrupted work carries on where it stopped.
- Instructions for AI agents (`AGENTS.md`) and a guide to extending the kit.
- Setup for Mac, Windows and Linux. Windows and Linux are not yet tested on real
  machines.
