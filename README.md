# Static Site Generator

This project is under construction. Its specification is in
[`SPECIFICATION.md`](SPECIFICATION.md).

Phase 1 builds one static `index.html` from `.txt` posts with YAML front matter.

## Create the environment

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e .
```

## Build

```bash
.venv/bin/python generator.py build
```

The generated site is in `build/`.

## Test

```bash
.venv/bin/python -m unittest discover -s tests -v
```
