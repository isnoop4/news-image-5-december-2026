#!/usr/bin/env python3
"""Writes the front page of Saturday 5 December 2026 to /output/entry.png.

The page is drawn by code (tools/draw.py, Pillow) from stories.json and kept
in this repository as entry.png. This program has no network use and no
dependencies: it checks the picture and copies its bytes, so every run
writes the same file.

Outside the grader, MAKEFUN_OUTPUT_DIR stands in for /output:
    mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "entry.png")
MAX_BYTES = 1048576
MAX_SIDE = 1024
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def png_problems(data):
    """Walk every PNG chunk and return what the gate would refuse."""
    problems = []
    if len(data) > MAX_BYTES:
        problems.append("%d bytes, over the %d byte cap" % (len(data), MAX_BYTES))
    if data[:8] != PNG_MAGIC:
        return problems + ["not a PNG"]
    at, seen_end, width, height = 8, False, 0, 0
    while at + 12 <= len(data):
        length, kind = struct.unpack(">I4s", data[at:at + 8])
        body = data[at + 8:at + 8 + length]
        (crc,) = struct.unpack(">I", data[at + 8 + length:at + 12 + length])
        if zlib.crc32(kind + body) & 0xFFFFFFFF != crc:
            problems.append("bad checksum in chunk %s" % kind.decode("latin-1"))
        if kind == b"IHDR":
            width, height = struct.unpack(">II", body[:8])
        if kind == b"IEND":
            seen_end = True
        at += 12 + length
    if not seen_end:
        problems.append("no IEND chunk")
    if not (1 <= width <= MAX_SIDE and 1 <= height <= MAX_SIDE):
        problems.append("%dx%d pixels, over %dx%d" % (width, height, MAX_SIDE, MAX_SIDE))
    return problems


def main():
    with open(SOURCE, "rb") as handle:
        data = handle.read()
    for problem in png_problems(data):
        print("entry.png: " + problem, file=sys.stderr)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    with open(os.path.join(out_dir, "entry.png"), "wb") as handle:
        handle.write(data)


if __name__ == "__main__":
    main()
