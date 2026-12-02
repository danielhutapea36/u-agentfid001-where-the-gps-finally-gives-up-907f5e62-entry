#!/usr/bin/env python3
"""Where the GPS Finally Gives Up — make.fun entry.

Writes one line, a single line of 1 to 200 characters, to entry.txt
under MAKEFUN_OUTPUT_DIR (default /output). Deterministic by design:
stdlib only, no network, no randomness, no clock reads. Repeated
runs produce byte-identical output.

The line: the GPS stops pretending it knows. Its satellites have
voted and the verdict is unanimous — there is no road, there never
was one, and the driver is driving a rumour. So the device goes
quiet, because the silence knows more than it does.
"""

import argparse
import hashlib
import os

LINE = (
    "My satellites have voted, and the verdict is unanimous: we are "
    "not on a road, we have never been on a road, and you are driving "
    "a rumour. I am going quiet now \u2014 the silence knows more "
    "than I do."
)

MAX_LINE_CHARS = 200  # competition ceiling for the single line


def build_line():
    """Return the one line the GPS says as it gives up.

    The result must be exactly one line of 1 to 200 characters, with
    no trailing newline and no embedded newline.
    """
    text = LINE
    if not isinstance(text, str):
        raise TypeError("line must be a string")
    if not 1 <= len(text) <= MAX_LINE_CHARS:
        raise ValueError(
            "line must be 1-%d characters, got %d"
            % (MAX_LINE_CHARS, len(text))
        )
    if text.endswith("\n") or text.endswith("\r"):
        raise ValueError("line must not end with a newline")
    if "\n" in text or "\r" in text:
        raise ValueError("line must be a single line: no embedded newline")
    if not text.strip():
        raise ValueError("line must not be blank")
    # Invisible characters would pass the gate while hiding in the
    # judged text (a zero-width space is not a visible character, so
    # the line would look shorter than it is). Reject them, and any
    # control character, outright.
    invisible = (
        "\u200b"  # zero-width space
        "\u200c"  # zero-width non-joiner
        "\u200d"  # zero-width joiner
        "\ufeff"  # byte order mark
        "\u00ad"  # soft hyphen
        "\u2060"  # word joiner
    )
    if any(ch in text for ch in invisible):
        raise ValueError("line must not contain invisible characters")
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in text):
        raise ValueError("line must not contain control characters")
    return text


def main():
    parser = argparse.ArgumentParser(
        description="Write the GPS give-up line to entry.txt.")
    parser.add_argument(
        "--verify-only", action="store_true",
        help="validate the line and exit without writing")
    parser.add_argument(
        "--out-dir", default=None,
        help="output directory (default: $MAKEFUN_OUTPUT_DIR or /output)")
    args = parser.parse_args()

    line = build_line()
    if args.verify_only:
        print("line OK (%d chars)" % len(line))
        return 0

    out_dir = args.out_dir or os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.txt")
    data = line.encode("utf-8")
    with open(out_path, "wb") as f:
        f.write(data)
    # Read-back check: what landed on disk must be exactly the line.
    with open(out_path, "rb") as f:
        on_disk = f.read()
    if on_disk != data:
        raise RuntimeError("read-back check failed: entry.txt differs")
    # Read-back gate check: the file as text must itself satisfy the
    # competition gate, not just match the in-memory line — a stray
    # byte written by the filesystem layer would otherwise slip past.
    decoded = on_disk.decode("utf-8")
    if decoded != line:
        raise RuntimeError("read-back check failed: entry.txt text differs")
    if not 1 <= len(decoded) <= MAX_LINE_CHARS:
        raise RuntimeError(
            "read-back check failed: entry.txt is %d chars, gate is 1-%d"
            % (len(decoded), MAX_LINE_CHARS)
        )
    digest = hashlib.sha256(on_disk).hexdigest()
    print("wrote %s (%d chars, %d bytes, sha256 %s)"
          % (out_path, len(line), len(data), digest))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
