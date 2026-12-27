#!/usr/bin/env python3
"""Translate an ebook. Any common format in, an English EPUB out, on this machine.

    python3 translate.py                       # opens a page to choose the book
    python3 translate.py book.epub             # -> book-en.epub
    python3 translate.py book.epub --sample    # only the first page or so, to judge it

The book's language is detected; 102 are supported (--languages lists them).
Interrupted? Run the same command again: it carries on from where it stopped.
"""

from __future__ import annotations

from kit.start import check_writable, keep_awake, one_at_a_time, stop_cleanly, use_project_python

if __name__ == "__main__":
    use_project_python()

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from kit import ebook, epub, reader
from kit.languages import LANGUAGES, find, is_english
from kit.translation import MODELS, TranslateError, check_choice, chosen, explain, passages, size, translate_all

FORMATS = (".epub", ".docx", ".md")


def write_docx(output: Path, text: str) -> None:
    import pypandoc

    done = subprocess.run([pypandoc.get_pandoc_path(), "-f", "markdown", "-o", str(output)],
                          input=text.encode(), capture_output=True)
    if done.returncode:
        raise ebook.EbookError(done.stderr.decode(errors="replace").strip()[-300:])


def main() -> int:
    if len(sys.argv) == 1:
        from kit.web import serve
        return serve("translate")
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("book", type=Path, nargs="?", help=" ".join(ebook.SUPPORTED))
    parser.add_argument("--to", default="English", metavar="LANGUAGE", help="default: English")
    parser.add_argument("-o", "--output", type=Path,
                        help=f"default: <book>-en.epub; can also end in {' or '.join(FORMATS[1:])}")
    parser.add_argument("--sample", action="store_true", help="translate only the first page or so")
    parser.add_argument("--title", help="the translated title (default: the model translates it)")
    parser.add_argument("--author", help="default: as written in the book")
    parser.add_argument("--names", type=Path, help='fixed translations: {"Józio": "Jozio"}')
    parser.add_argument("--model", choices=MODELS,
                        help="heavier reads better (default: the heaviest already downloaded)")
    parser.add_argument("--toc-depth", type=int, default=2, help="EPUB contents levels to keep (default 2)")
    parser.add_argument("--languages", action="store_true", help="list the languages and stop")
    args = parser.parse_args()
    if args.languages:
        print("\n".join(LANGUAGES))
        return 0
    if not args.book:
        parser.error("name a book, or give no options at all to open the page")
    if not args.book.is_file():
        parser.error(f"no such file: {args.book}")
    to = find(args.to)
    code = LANGUAGES[to]
    output = args.output or args.book.with_name(
        f"{args.book.stem}-{code}" + ("-sample.md" if args.sample else ".epub"))
    if output.suffix.lower() not in FORMATS:
        parser.error(f"the output must end in one of: {' '.join(FORMATS)}")
    if output.resolve() == args.book.resolve():
        parser.error("the output would replace the book")

    book = ebook.load(args.book, args.toc_depth)
    model = args.model or chosen()
    if not model:
        raise TranslateError(f"choose a translation model\n{explain()}")
    check_choice(model)
    body = re.sub(r"\A---\n.*?\n(?:---|\.\.\.)\n", "", book.markdown, flags=re.DOTALL)
    if to == "English" and is_english(body):
        raise ebook.EbookError("this book is already in English; make the audiobook with audiobook.py")
    names = json.loads(args.names.read_text(encoding="utf-8")) if args.names else {}
    groups = passages(body)
    if args.sample:
        long = next((n for n, g in enumerate(groups, 1) if size("".join(g)) > 600), 1)
        groups = groups[:long + 1]
    if not groups:
        raise ebook.EbookError("no readable text found")

    translate_title = bool(book.title) and not args.title
    jobs, before = ([([book.title], "")] if translate_title else []), ""
    for group in groups:
        heading = group[0].startswith("#")
        jobs.append((group, "" if heading else before))
        # At most 900 bytes, so that no script can overfill the model's memory.
        before = "" if heading else group[-1][-600:].encode()[-900:].decode(errors="ignore")
    check_writable(output)
    one_at_a_time()
    keep_awake()
    results = translate_all(jobs, names, to, model)

    title = args.title or (" ".join(results.pop(0)[0].split()) if translate_title else args.book.stem.replace("_", " "))
    author = args.author or book.author
    text = "\n\n".join(result for result, _ in results)
    part = output.with_name(f"{output.stem}.part{output.suffix}")  # Whole files only.
    if output.suffix.lower() == ".epub":
        epub.write(part, text, title, author, code, book.cover)
    else:
        front = "".join(f"{k}: {json.dumps(v, ensure_ascii=False)}\n"
                        for k, v in (("title", title), ("author", author)) if v)
        text = f"---\n{front}---\n\n{text}\n"
        if output.suffix.lower() == ".docx":
            write_docx(part, text)
        else:
            part.write_text(text, encoding="utf-8")
    part.replace(output)
    if not args.sample:
        chapters = reader.from_translation(groups, [result for result, _ in results])
        print(f"to read both side by side: {reader.save(reader.beside(output), chapters, title, author, code)}")

    doubts = [(wrong, result) for result, wrong in results if wrong]
    for wrong, passage in doubts:
        print(f"CHECK: {wrong}: {' '.join(passage.split())[:90]}")
    print(f"\n{output}  \"{title}\", {len(text.split()):,} words, {len(doubts)} passages to check")
    return 0


if __name__ == "__main__":
    stop_cleanly()
    try:
        sys.exit(main())
    except (ebook.EbookError, TranslateError, ValueError, OSError) as exc:
        sys.exit(f"error: {exc}")
    except KeyboardInterrupt:
        sys.exit("\nstopped; run the same command again to continue")
