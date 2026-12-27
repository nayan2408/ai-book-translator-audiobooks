"""The wrapping of an audiobook made in the web page, where there is no ffmpeg: everything
in an .m4b file that comes before the sound itself. The sound is already encoded."""

from __future__ import annotations

import struct
from collections.abc import Sequence

SOUND, TEXT = 1, 2  # The two tracks: the voice, and the chapter names.
EVERY = 32  # Sound frames per chunk, the steps in which a player can jump.


def _box(kind: str, *parts: bytes) -> bytes:
    body = b"".join(parts)
    return struct.pack(">I", 8 + len(body)) + kind.encode("latin-1") + body


def _full(kind: str, *parts: bytes, version: int = 0, flags: int = 0) -> bytes:
    return _box(kind, struct.pack(">I", version << 24 | flags), *parts)


def _numbers(*values: int) -> bytes:
    return struct.pack(f">{len(values)}I", *values)


def _codec(codec: str, config: bytes, rate: int) -> bytes:
    entry = struct.pack(">6xH8xHHHHI", 1, 1, 16, 0, 0, rate << 16)
    if codec == "opus":  # The configuration is an Ogg "OpusHead"; MP4 wants it the other way round.
        channels, skip, original, gain = struct.unpack_from("<BHIh", config, 9)
        return _box("Opus", entry, _box("dOps", struct.pack(">BBHIhB", 0, channels, skip, original, gain, 0)))

    def described(tag: int, body: bytes) -> bytes:
        return bytes([tag, 0x80, 0x80, 0x80, len(body)]) + body

    decoder = described(4, struct.pack(">BBxHII", 0x40, 0x15, 0, 0, 64000) + described(5, config))
    return _box("mp4a", entry, _full("esds", described(3, b"\0\0\0" + decoder + described(6, b"\2"))))


def _track(number: int, media: str, name: str, length: int, scale: int, seconds_1000: int, kind: bytes,
           lasts: list[tuple[int, int]], sizes: Sequence[int], chunks: list[tuple[int, int]],
           offsets: list[int], reference: bytes = b"", hidden: bool = False) -> bytes:
    unity = _numbers(0x10000, 0, 0, 0, 0x10000, 0, 0, 0, 0x40000000)
    header = _full("tkhd", _numbers(0, 0, number, 0, seconds_1000, 0, 0),
                   struct.pack(">hhhH", 0, 0, 0 if hidden else 0x100, 0), unity, _numbers(0, 0),
                   flags=2 if hidden else 7)
    base = (_box("gmhd", _full("gmin", struct.pack(">HHHHHH", 0x40, 0x8000, 0x8000, 0x8000, 0, 0)),
                 _box("text", struct.pack(">HHHHHHHHHHHHHHHHHH", 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x4000, 0)))
            if hidden else _full("smhd", bytes(4)))
    table = _box("stbl", _full("stsd", _numbers(1), kind),
                 _full("stts", _numbers(len(lasts)), *(_numbers(*pair) for pair in lasts)),
                 _full("stsc", _numbers(len(chunks)), *(_numbers(first, count, 1) for first, count in chunks)),
                 _full("stsz", _numbers(0, len(sizes)), struct.pack(f">{len(sizes)}I", *sizes)),
                 _full("stco", _numbers(len(offsets)), struct.pack(f">{len(offsets)}I", *offsets)))
    return _box("trak", header, reference, _box(
        "mdia", _full("mdhd", _numbers(0, 0, scale, length), struct.pack(">HH", 0x55C4, 0)),
        _full("hdlr", b"\0\0\0\0" + media.encode() + bytes(12) + name.encode() + b"\0"),
        _box("minf", base, _box("dinf", _full("dref", _numbers(1), _full("url ", flags=1))), table)))


def _about(title: str, author: str, cover: bytes | None) -> bytes:
    def item(kind: str, sort: int, value: bytes) -> bytes:
        return _box(kind, _box("data", _numbers(sort, 0), value)) if value else b""

    words = [item(kind, 1, value.encode()) for kind, value in (
        ("\xa9nam", title), ("\xa9alb", title), ("\xa9ART", author), ("aART", author), ("\xa9gen", "Audiobook"))]
    image = {b"\xff\xd8": 13, b"\x89P": 14}.get((cover or b"")[:2])
    return _full("meta", _full("hdlr", b"\0\0\0\0mdirappl" + bytes(9)),
                 _box("ilst", *words, _box("stik", _box("data", _numbers(21, 0), b"\2")),
                      item("covr", image, cover or b"") if image else b""))


def before_the_sound(codec: str, config: bytes, rate: int, frame: int, sizes: Sequence[int], title: str,
                     author: str, chapters: Sequence[tuple[str, float]], cover: bytes | None = None) -> bytes:
    """``sizes`` are the bytes of each encoded frame of ``frame`` samples, ``chapters`` (name, seconds).
    The file is this, followed by the frames."""
    length = len(sizes) * frame
    if sum(sizes) > 3.9e9:
        raise ValueError("this audiobook is too long for one file")
    names = [name.encode()[:250].decode(errors="ignore").encode() for name, _ in chapters]
    texts = [struct.pack(">H", len(name)) + name + _box("encd", _numbers(0x100)) for name in names]
    starts = [round(seconds * 1000) for _, seconds in chapters]
    whole = round(length / rate * 1000)
    lasts = [(1, max(1, b - a)) for a, b in zip(starts, [*starts[1:], whole])]
    full, rest = divmod(len(sizes), EVERY)
    chunks = ([(1, EVERY)] if full else []) + ([(full + 1, rest)] if rest else [])
    places, at = [], 0
    for number in range(0, len(sizes), EVERY):
        places.append(at)
        at += sum(sizes[number:number + EVERY])
    named, at = [], 0
    for text in texts:
        named.append(at)
        at += len(text)
    label = _box("text", struct.pack(">6xHII6x16xHHx2x6xB", 1, 1, 1, 0, 0, 0))
    # Players that know no chapter track read this older list, of at most 255.
    old = b"".join(struct.pack(">QB", start * 10_000, len(name)) + name for start, name in zip(starts, names[:255]))

    def index(data: int) -> bytes:
        return _box(
            "moov", _full("mvhd", _numbers(0, 0, 1000, whole, 0x10000), struct.pack(">H10x", 0x100),
                          _numbers(0x10000, 0, 0, 0, 0x10000, 0, 0, 0, 0x40000000), bytes(24), _numbers(3)),
            _track(SOUND, "soun", "Voice", length, rate, whole, _codec(codec, config, rate), [(len(sizes), frame)],
                   sizes, chunks, [data + sum(map(len, texts)) + p for p in places],
                   _box("tref", _box("chap", _numbers(TEXT)))),
            _track(TEXT, "text", "Chapters", whole, 1000, whole, label, lasts, [len(t) for t in texts], [(1, 1)],
                   [data + p for p in named], hidden=True),
            _box("udta", _full("chpl", bytes(4) + bytes([len(names[:255])]), old, version=1), _about(title, author, cover)))

    kind = _box("ftyp", b"M4B \0\0\2\0" + b"M4B M4A mp42isom")
    data = len(kind) + len(index(0)) + 8
    names_and_sound = sum(map(len, texts)) + sum(sizes)
    return kind + index(data) + struct.pack(">I", 8 + names_and_sound) + b"mdat" + b"".join(texts)
