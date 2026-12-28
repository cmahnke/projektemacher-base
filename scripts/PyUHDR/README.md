# PyUHDR

Python library to turn a regular (SDR) JPEG into an UltraHDR JPEG: a
gainmap is derived from the image itself (`scripts/PyUHDR/Gainmap.py`,
OpenCV processors → p010 YUV via ffmpeg), and the final encode is done by
Google's `ultrahdr_app` (`scripts/PyUHDR/UHDRApp.py`). The CLI entry point
is `scripts/enhance_image.py`.

```text
input image ──► gainmap pipeline ──► .yuv (p010, temp file)
            └─► temp JPEG (EXIF copied) ──► ultrahdr_app -m 0 ──► UltraHDR JPEG
```

## Installation

The library lives in `scripts/PyUHDR` and is used in place — add the
repository's `scripts/` directory to `sys.path` and import it:

```python
import sys, os
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "scripts"))
from PyUHDR import UHDR, UHDRApp, GainmapPreprocessing
```

Python dependencies (`numpy`, `Pillow`, `pyvips`, `pyexiv2`, `ffmpeg-python`,
`opencv-contrib-python-headless`, and `docker` for Docker mode only) are part
of the repository's `requirements.txt` (HDR section).

System prerequisites, in both modes:

- `ffmpeg` binary — used by `ffmpeg-python` to write the p010 gainmap
  (`Gainmap.py`, `save_yuv`)
- `ultrahdr_app` binary **or** a running Docker daemon (see below)

## Running without Docker (auto-detection)

`UHDRApp` selects the execution mode automatically (`docker=None`, the
default): a local `ultrahdr_app` binary — `/usr/local/bin/ultrahdr_app` if
executable, otherwise whatever `PATH` provides — is used directly, with no
Docker daemon and no `docker` python package required (the import is lazy).
Only when no local binary is found does it fall back to Docker. Forcing is
possible via the Python API: `docker=False` (local only) or `docker=True`
(Docker only, raises `RuntimeError` if no client can be initialized); passing
a `docker_client` selects Docker with that client.

| Local `ultrahdr_app` | Docker daemon | Result                                   |
| -------------------- | ------------- | ---------------------------------------- |
| found                | any           | local CLI mode (no Docker contacted)     |
| missing              | reachable     | Docker mode, image pulled if needed      |
| missing              | unreachable   | `FileNotFoundError` naming both remedies |

### Installing `ultrahdr_app` locally

macOS (Homebrew `libultrahdr` ships `ultrahdr_app`):

```bash
brew install libultrahdr
ffmpeg --version   # also required, e.g. brew install ffmpeg
```

Linux: build libultrahdr from source — this is the recipe the project's
graphics image uses (`docker/graphics/Dockerfile`, `LIBULTRAHDR_GIT_TAG`),
with the install prefix pointed at `/usr/local` so the binary lands at the
default path checked by `UHDRApp`:

```bash
git clone --depth 1 --branch v2.0.1 https://github.com/google/libultrahdr.git
cmake -S libultrahdr -B libultrahdr/build -DUHDR_BUILD_EXAMPLES=1 \
  -DUHDR_ENABLE_INSTALL=1 -DUHDR_BUILD_TESTS=0 -DUHDR_WRITE_XMP=on \
  -DUHDR_MAX_DIMENSION=32768 -DCMAKE_INSTALL_PREFIX=/usr/local
cmake --build libultrahdr/build -j
sudo cmake --install libultrahdr/build   # provides /usr/local/bin/ultrahdr_app
```

Docker mode runs the hard-coded image
`ghcr.io/cmahnke/hdr-tools:imagemagick-7.1.1-36-uhdr-main-ffmpeg`
(`UHDRApp.py`, `docker_image`), pulling it on first use, with the current
working directory mounted into the container — input and temporary files
must therefore be in or below the current working directory in **both**
modes (`enhance_image.py` enforces this and exits with code 2 otherwise).

## CLI: `enhance_image.py`

```bash
# run from the directory containing the input image
python3 scripts/enhance_image.py --input photo.jpg --output photo-hdr.jpg
python3 scripts/enhance_image.py -i photo.jpg -p grayscale denoise -q 95 --keep
```

| Option               | Default                                     | Meaning                                                                                                                   |
| -------------------- | ------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| `--input`, `-i`      | required                                    | input image; must exist and be in/below the CWD (exit 1/2 otherwise)                                                      |
| `--output`, `-o`     | `<input>-out.jpg`                           | output UltraHDR JPEG                                                                                                      |
| `--json`, `-j`       | –                                           | JSON config file; keys `pipeline`, `quality`, `brightness`, `contrast` override the command line (see `UHDR.load_config`) |
| `--contrast`, `-c`   | `None`                                      | ffmpeg `eq` contrast, 0–2                                                                                                 |
| `--brightness`, `-b` | `None`                                      | ffmpeg `eq` brightness, −1–1                                                                                              |
| `--pipeline`, `-p`   | `grayscale denoise white_balance normalize` | gainmap processors, space-separated; empty `-p` alone disables processing                                                 |
| `--quality`, `-q`    | `90`                                        | JPEG quality of the SDR base image                                                                                        |
| `--keep`, `-k`       | off                                         | keep temporary files; also writes `debug-gainmap.jpg`                                                                     |

## API

### `UHDR`

```python
from PyUHDR import UHDR

uhdr = UHDR("photo.jpg", pipeline=["grayscale", "denoise"], quality=95)
uhdr.process("photo-hdr.jpg")                 # generates the gainmap
uhdr.process("photo-hdr.jpg", gainmap="precomputed.yuv")  # reuse one

uhdr.image        # the loaded PIL image (cropped to even dimensions)
uhdr.image_cv     # same, as OpenCV BGR array
uhdr.metadata     # EXIF dict applied to the temp JPEG
uhdr.uhdrapp      # the UHDRApp instance (mode selection, binary path)
```

`UHDR(image, docker_client=None, brightness=None, contrast=None,
pipeline=None, debug=False, quality=100, metadata=None, scale=True,
config=None, docker=None)` — `image` is a path, a PIL image, or a
`pyvips`-decodable file path (JXL via the `loadPILImage` fallback); NumPy
arrays are rejected here (`ValueError`). Odd width/height is centre-cropped
to even dimensions (the gainmap format requires it) unless `scale=False`,
which raises `UHDRResizeError`. `docker` is passed through to `UHDRApp`
(see auto-detection above).

### `UHDRApp`

```python
from PyUHDR import UHDRApp, init_docker

app = UHDRApp()                    # auto-detect local binary, else Docker
app = UHDRApp(docker=False)        # local ultrahdr_app only
app = UHDRApp(docker_client=init_docker())
app.uhdr_process("sdr.jpg", "gainmap.yuv", out_file="uhdr.jpg")
```

`uhdr_process_cli` runs the binary as
`ultrahdr_app -m 0 -p <gainmap> -i <input> -w <w> -h <h> -a 0 -z <output>`;
`uhdr_process_docker` runs the same arguments inside `docker_image`.
Passing a PIL image or NumPy array saves it to a temporary JPEG first and
logs a warning that metadata may be lost.

### `GainmapPreprocessing`

Processors are plain functions on OpenCV images, applied in order:

| Name            | Effect                                         |
| --------------- | ---------------------------------------------- |
| `grayscale`     | BGR → gray                                     |
| `denoise`       | `fastNlMeansDenoising`                         |
| `white_balance` | `xphoto` simple (or `grayworld`) white balance |
| `normalize`     | min–max normalize to 0–255                     |
| `smoothen`      | bilateral filter                               |
| `invert`        | bitwise NOT                                    |

```python
from PyUHDR import GainmapPreprocessing, get_processors, process, save_yuv

processors = get_processors()                    # {name: function}
img = process(pil_image, ["grayscale", "normalize"])
save_yuv(img, "gainmap.yuv", brightness=0.1, contrast=1.2)
```

### Errors

`UHDRError` is the base exception; `UHDRResizeError` covers the
odd-dimension/`scale=False` cases. A missing `ultrahdr_app` binary with no
Docker fallback raises `FileNotFoundError`; explicitly requesting Docker
(`docker=True`) without a reachable daemon raises `RuntimeError`.

## Behaviour notes

- Temporary files (SDR JPEG, `.yuv` gainmap) are created in the current
  working directory and deleted at exit unless `debug=True`/`--keep`.
- EXIF is read with `pyexiv2` and written onto the temp JPEG, so file inputs
  keep their metadata; JXL inputs skip EXIF (`UHDR.py`); PIL/NumPy inputs to
  `UHDRApp` lose it (logged warning).
- `show_write()` in `enhance_image.py` is leftover GUI code (`cv.imshow`)
  and is not used by the CLI — nothing in the documented paths needs a
  display.

## Known limitations

- Docker mode uses the hard-coded `ghcr.io/cmahnke/hdr-tools:...` image,
  which is not built by this repository (its workflow builds
  `ghcr.io/cmahnke/projektemacher-base/graphics` instead — that image also
  contains `ultrahdr_app`, see `docker/graphics/Dockerfile`).
- Local install instructions are verified for macOS (Homebrew) and Linux
  (source build); Windows is not covered.
- There is no test suite for `PyUHDR`; verify changes with a CLI smoke run
  on a sample JPEG (ideally from a directory, with `--keep` to inspect
  `debug-gainmap.jpg`).
