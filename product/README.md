# Text statistics

From the repository root, run:

```sh
python -m product.text_stats FILE
```

Reads a UTF-8 file and prints one JSON object with integer values, for example:

```json
{"lines": 2, "words": 3, "characters": 14}
```

This example describes `Hello world\n!\n`. Lines use `str.splitlines()`, words
use whitespace splitting (`str.split()`), and characters use `len()`, including
newline characters. A trailing newline does not add a line. CRLF counts as two
characters. Unicode is counted as Python string characters, not encoded bytes.
Empty files return zero for every count.

Missing files, directories, and invalid UTF-8 produce readable stderr errors
and exit status 2 without a traceback.

Run the standard-library tests:

```sh
python -B -m unittest discover -s product/tests -v
```
