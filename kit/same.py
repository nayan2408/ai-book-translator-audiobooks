"""Does the Python in the web page give the same results as here? Books are made, cut up,
"translated", "read aloud" and saved with a stand-in for the models, once by this Python and
once by Pyodide under Node, from the finished website (``python -m kit.site`` first).

    .venv/bin/python -m kit.same
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np

from . import browser, epub, reader

POLISH = ("Deszcz padał od rana. Kupiec stał w drzwiach sklepu i patrzył na ulicę, po której powoli toczyły się wozy. "
          "„Czy pan długo czeka?” – zapytał stary subiekt. Nikt mu nie odpowiedział, więc wrócił do swoich rachunków. ")
ENGLISH = ("It had rained since morning. The merchant, Dr. Lee, stood at the door and paid £3.50 for a paper. "
           "“Have you waited long?” asked the old clerk. Nobody answered him, so he went back to his accounts. ")
FILES = {
    "tale.txt": "Rozdział 1\n\n" + (POLISH * 6 + "\n\n") * 4 + "Rozdział 2\n\n" + (POLISH * 3 + "\n\n") * 3,
    "page.html": f"<html><head><title>Page</title></head><body><h1>One</h1><p>{ENGLISH * 3}</p><h1>Two</h1>"
                 f"<ul><li>a <b>thing</b></li></ul><p>{ENGLISH}</p></body></html>",
    "notes.md": f"---\ntitle: Notes\n---\n\n# Chapter IV\n\n{ENGLISH * 8}\n\n## Part\n\n{ENGLISH}\n\n# Index\n\nLee, 3\n",
}


def ask(name: str, *arguments):
    said = json.loads(browser.call(name, json.dumps(arguments)))
    if "error" in said:
        raise ValueError(f"{name}: {said['error']}")
    return said["ok"]


def _reply(request: str, seed: int) -> str:
    """What a model might say: something else for every passage, now and then nothing."""
    number = int(hashlib.sha256(f"{request}{seed}".encode()).hexdigest(), 16)
    count = request.rsplit("\n\n", 1)[-1].count("Kupiec")
    return "" if number % 5 == 0 else ENGLISH * max(1, count)


def _sound(text: str) -> np.ndarray:
    """Noise with a pause after each full stop, about as long as the words take."""
    noise = np.random.RandomState(len(text)).uniform(-.3, .3, len(text) * 1500).astype(np.float32)
    for place, letter in enumerate(text):
        if letter in ".?!":
            noise[place * 1500:place * 1500 + 7000] = 0
    return noise


def _inside(file: Path) -> dict[str, str]:
    if file.suffix != ".epub":
        return {"": hashlib.sha256(file.read_bytes()).hexdigest()}
    with zipfile.ZipFile(file) as packed:
        return {name: hashlib.sha256(packed.read(name)).hexdigest() for name in packed.namelist()
                if not name.endswith(".opf")}  # That has the time in it.


def _translate(book: str, found: dict) -> str:
    plan = ask("plan_translation", {"book": book, "to": "English", "names": "Kupiec = Merchant", "format": "epub"})
    results = []
    for number in range(len(plan["passages"])):
        said = ask("passage", number)
        while "ask" in said:
            found.setdefault("requests", []).append(hashlib.sha256(json.dumps(said).encode()).hexdigest())
            said = ask("answer", _reply(said["ask"], said["seed"]), True)
        results.append([said["text"], said["doubt"]])
    made = ask("finish_translation", results)
    found[f"{book} translated"] = [plan, results, made, _inside(browser.BOOKS / made["output"]), _inside(browser.BOOKS / made["read"])]
    return made["output"]


def _narrate(book: str, found: dict) -> None:
    plan, parts = ask("plan_sound", {"book": book, "voice": "bf_emma", "speed": 1}), []
    for part in plan["parts"]:
        starts, at = [], 0.0
        for text, gap in part["items"]:
            samples = _sound(text)
            starts.append([round(at + s, 4) for s in browser.starts(text, samples)])
            at += len(samples) / plan["rate"] + gap
        parts.append({"sizes": [100 + n % 7 for n in range(int(at * 48000 / 1024))], "silence": False, "starts": starts})
    made = ask("finish_sound", "aac", [0x11, 0x88], 1024, 48000, 0, parts)
    found[f"{book} read aloud"] = [plan, [p["starts"] for p in parts], made, _inside(browser.BOOKS / made["output"]),
                                   _inside(reader.beside(browser.BOOKS / made["output"]))]


def results(folder: str) -> str:
    browser.BOOKS = Path(folder)
    for name, text in FILES.items():
        (browser.BOOKS / name).write_text(text, encoding="utf-8")
    epub.write(browser.BOOKS / "tale.epub", FILES["notes.md"].split("---\n")[-1], "Tale", "Ann Ray", "en")
    found = {"library": ask("library")}
    for name in (*FILES, "tale.epub"):
        found[name] = ask("details", name)
    translated = _translate("tale.txt", found)
    for name in (translated, "page.html", "notes.md", "tale.epub"):
        _narrate(name, found)
    return json.dumps(found, ensure_ascii=False, sort_keys=True)


PAGE = """
import fs from 'node:fs';
const lib = process.argv[1], { loadPyodide } = await import(lib + 'pyodide/pyodide.mjs'), at = new URL(lib).pathname;
const py = await loadPyodide({ indexURL: at + 'pyodide/' });
for (const name of ['packages.zip', 'kit.zip']) py.unpackArchive(new Uint8Array(fs.readFileSync(new URL(name, lib))), 'zip', { extractDir: '/app' });
py.FS.mkdirTree('/books');
console.log(await py.runPythonAsync(`
import sys, types
sys.path.insert(0, "/app"); sys.modules["soundfile"] = types.ModuleType("soundfile")
from kit.same import results
results("/books")`));
"""


def main() -> int:
    from .site import SITE

    lib = SITE / "lib"
    if not lib.exists():
        print("error: run python -m kit.site first")
        return 1
    with tempfile.TemporaryDirectory() as folder:
        here = json.loads(results(folder))
    ran = subprocess.run(["node", "--input-type=module", "-e", PAGE, lib.as_uri() + "/"], capture_output=True, encoding="utf-8")
    if ran.returncode:
        print(ran.stderr[-3000:] + "\nerror: the page's Python stopped")
        return 1
    there = json.loads(ran.stdout.strip().splitlines()[-1])
    different = [name for name in here if here[name] != there.get(name)]
    for name in here:
        print("DIFFERENT" if name in different else "same     ", name)
    return bool(different)


if __name__ == "__main__":
    sys.exit(main())
