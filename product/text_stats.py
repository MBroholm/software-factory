"""Count lines, words, and characters in a UTF-8 file."""

import argparse
import json


def main(argv=None):
    """Print statistics for FILE."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", metavar="FILE", help="UTF-8 text file")
    args = parser.parse_args(argv)
    try:
        # Preserve original newlines for the character count.
        with open(args.file, encoding="utf-8", newline="") as source:
            text = source.read()
    except (OSError, UnicodeError) as error:
        parser.exit(2, f"error: cannot read {args.file!r}: {error}\n")
    print(json.dumps({
        "lines": len(text.splitlines()),
        "words": len(text.split()),
        "characters": len(text),
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
