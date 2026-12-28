---
name: pyuhdr
description: Convert SDR images to UltraHDR JPEGs (with gainmap) using the PyUHDR library in scripts/PyUHDR via scripts/enhance_image.py. Use when the user asks to create UltraHDR/uhdr images, generate gainmaps, enhance an image to HDR, or invoke enhance_image.py.
---

# pyuhdr

Convert a regular JPEG to an UltraHDR JPEG (SDR base image + gainmap) with
this repository's `scripts/PyUHDR` library. The supported entry point for
agents is the CLI in `scripts/enhance_image.py`; the full API reference is
`scripts/PyUHDR/README.md` — read it before changing library code.

No Docker is required when a local `ultrahdr_app` binary is installed:
`UHDRApp` auto-detects (local binary first, Docker only as fallback). Do
not start Docker, pull images, or pass docker flags to the CLI — there are
none; mode forcing (`docker=True/False`) exists only in the Python API.

## Preflight (read-only)

Run these first and report the result; do not install anything without
asking the user:

```bash
which ultrahdr_app ffmpeg
python3 -c "import sys; sys.path.insert(0, 'scripts'); from PyUHDR import UHDR; print('ok')"
docker info   # only informational: needed solely when ultrahdr_app is missing
```

- `ultrahdr_app` missing on macOS → remedy is `brew install libultrahdr`
  (ask first). On Linux, build libultrahdr from source — recipe in
  `scripts/PyUHDR/README.md`, “Running without Docker”.
- `ffmpeg` missing → the gainmap encoding will fail; remedy is the user's
  package manager (e.g. `brew install ffmpeg`).
- Python import error → the user needs the repo's `requirements.txt`
  (HDR section); note the `docker` package is _not_ needed for local mode.

## Invoke via the CLI

The input must be in or below the current working directory (temporary
files and the Docker fallback mount are anchored there; the CLI exits with
code 2 otherwise), so run from the image's directory using absolute paths
for the script:

```bash
# from the directory containing the input image
python3 /absolute/path/to/scripts/enhance_image.py \
  --input photo.jpg --output photo-hdr.jpg
```

Useful options (see `enhance_image.py --help` for the full list):

| Option                           | When                                                                                |
| -------------------------------- | ----------------------------------------------------------------------------------- |
| `-p grayscale denoise normalize` | override the default gainmap pipeline (`grayscale denoise white_balance normalize`) |
| `-q 95`                          | higher-quality SDR base JPEG (default 90)                                           |
| `-c 1.2` / `-b 0.1`              | ffmpeg eq contrast/brightness applied to the gainmap                                |
| `-j config.json`                 | JSON config with `pipeline`/`quality`/`brightness`/`contrast` keys                  |
| `--keep`                         | keep temp files and write `debug-gainmap.jpg` for inspection                        |

## Invoke via the Python API (only when the CLI is not enough)

```bash
python3 -c "
import sys; sys.path.insert(0, 'scripts')
from PyUHDR import UHDR
UHDR('photo.jpg', pipeline=['grayscale', 'denoise']).process('photo-hdr.jpg')
"
```

`UHDR(..., docker=True)` forces Docker, `docker=False` forces the local
binary; the default `docker=None` auto-detects. Keep agent runs on the
default unless the user explicitly asks for a specific mode. Never call
`show_write()` from `enhance_image.py` — it opens an `cv.imshow` GUI
window and will hang a headless agent.

## Validation

1. The command exits 0 and the log line shows the selected mode
   (`local mode, no Docker` or Docker mode).
2. The output file exists and is a JPEG; confirm the gainmap is embedded
   by decoding it back to SDR or inspecting the UltraHDR metadata
   (the output is larger than the input and readable by PIL as a JPEG).
3. With `--keep`, inspect `debug-gainmap.jpg` if the result looks wrong —
   it is the generated gainmap before encoding.

## Troubleshooting

| Symptom                                                                                | Cause / remedy                                                                                                                    |
| -------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| `FileNotFoundError: UltraHDR app binary ... not found ... and Docker is not available` | No local `ultrahdr_app` and no Docker daemon — install `libultrahdr` (see README) or start Docker; ask the user before installing |
| `RuntimeError: Docker was requested explicitly...`                                     | Only possible with `docker=True` in the API — drop it and let auto-detection pick the local binary                                |
| Exit code 2, “Input files must be in or below the current working directory”           | Run the CLI from the input image's directory                                                                                      |
| Exit code 1, “File ... doesn't exist!”                                                 | Wrong relative path — use a path valid from the CWD                                                                               |
| ffmpeg errors during gainmap creation                                                  | `ffmpeg` binary missing or broken — check `which ffmpeg`                                                                          |
| Odd-dimension warning / resize                                                         | Expected: images are centre-cropped to even dimensions for the gainmap                                                            |

## Reference

- Library docs: `scripts/PyUHDR/README.md` (installation incl. Docker-free
  setup, API, known limitations)
- Code: `scripts/PyUHDR/UHDR.py` (pipeline orchestration),
  `scripts/PyUHDR/UHDRApp.py` (mode auto-detection, CLI/Docker execution),
  `scripts/PyUHDR/Gainmap.py` (processors, p010 encoding),
  `scripts/enhance_image.py` (CLI)
