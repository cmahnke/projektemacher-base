`projektemacher-base` Theme
===========================

# Introduction

# Installation

```
git submodule add https://github.com/cmahnke/projektemacher-base.git themes/projektemacher-base
```

# AI skills

The theme ships agent skills under `skills/` — markdown instructions for AI
coding assistants (Claude Code, opencode and other tools reading the
`SKILL.md` format) that guide them through working with the theme's content
conventions.

Currently available:

* `add-wikidata` — adds `wikidata` front matter parameters to posts and tags,
  including searching and verifying Wikidata entities via the Wikidata API
* `hugo-upgrade` — guides Hugo version upgrades using the per-version
  deprecation and fix notes from
  [bep/myhugofixer](https://github.com/bep/myhugofixer), covering deprecated
  config keys, page/site methods and template functions
* `pyuhdr` — converts SDR images to UltraHDR JPEGs (gainmap) via
  `scripts/PyUHDR`/`scripts/enhance_image.py`, with Docker-free
  auto-detection of a local `ultrahdr_app` binary

Agent tools only discover skills at a project's root, not inside the theme
directory, so link or copy them into the site (paths relative to the site
root):

```bash
# Claude Code
mkdir -p .claude/skills
ln -s ../../themes/projektemacher-base/skills/add-wikidata .claude/skills/add-wikidata
ln -s ../../themes/projektemacher-base/skills/pyuhdr .claude/skills/pyuhdr

# opencode
mkdir -p .opencode/skill
ln -s ../../themes/projektemacher-base/skills/add-wikidata .opencode/skill/add-wikidata
ln -s ../../themes/projektemacher-base/skills/pyuhdr .opencode/skill/pyuhdr
```

Instead of the symlinks, the `skills/` directory can also be copied into
`.claude/skills/` or `.opencode/skill/` — keep in mind that copies need to be
updated when the theme changes.

# Site configuration

## CSS deduplication (PostCSS)

On production builds the theme runs the concatenated stylesheet through
PostCSS (`postcss-discard-duplicates`) to remove rules duplicated across
the individually compiled SCSS resources and the plain CSS resources. The
PostCSS configuration ships with the theme
(`assets/_jsconfig/postcss.config.js`) and is picked up automatically by
Hugo — no PostCSS setup is needed in the site. The required npm packages
(`postcss`, `postcss-cli`, `postcss-discard-duplicates`) are part of the
theme's `package.json` and installed with the site's dependencies by
`scripts/init/package.json.sh`.

Notes:

* The step is skipped for `hugo server` (development) builds.
* It can be turned off with:

```toml
[params.css]
  dedupe = false
```

* Without a working Node.js/npm setup the production build fails with
  Hugo's "You need to install PostCSS" error — run the npm install (see
  above) or disable the feature. A missing `postcss-discard-duplicates`
  package alone is not fatal; the CSS then passes through unprocessed.
* Sites providing their own PostCSS configuration should place it in
  `assets/_jsconfig/postcss.config.js` of the site — it takes precedence
  over the theme's file.

## Font preloading

The stylesheet partial (`layouts/partials/html/head/style.html`) extracts the
`@font-face` source URLs from the compiled page CSS and emits
`<link rel="preload" as="font" type="font/woff2" crossorigin>` tags for them
before the stylesheet link — theme fonts and Fontsource npm fonts alike, no
manual font list needed. Every font the page's SCSS/CSS actually references is
discovered dynamically. Only woff2 files are preloaded (the woff/otf fallbacks
are only fetched by pre-2024 browsers), and the `crossorigin` attribute is
required even for same-origin fonts — without it the browser discards the
preloaded response and fetches the font again.

Because Fontsource emits one `@font-face` per subset (`lato-latin-400-normal.woff2`,
`lato-cyrillic-400-normal.woff2`, …), every subset referenced by the page's
SCSS would be preloaded. Restrict the preloads with a regular expression:

```toml
[params.css]
  fontPreload = true            # default, set to false to disable
  fontPreloadPattern = "latin"  # optional include filter (Go regexp)
  fontURLRewrite = true         # default, set to false to disable
```

Absolute font URLs in the compiled CSS (`url(/fonts/…)`) are rewritten to
stylesheet-relative ones (`url(../fonts/…)`) before publishing. The
stylesheet lives one level below the site root (`css/<hash>.css`), so the
relative URLs resolve to `<baseURL>fonts/…` under both domain-root and
subpath (e.g. GitHub Pages project pages) deployments. Root-relative URLs
in CSS are not touched by Hugo's `canonifyURLs`, so they would 404 on
subpath deployments. The preload hrefs are derived from the rewritten URLs,
so the browser actually consumes the preloaded responses instead of
warning about unused preloads.

## Image output formats

The theme's image outputting shortcodes (`figure`, `gallery`,
`image-compare`, `post-image`) can emit images in a different format (e.g.
WebP). By default nothing changes — each shortcode keeps its historical
output (`gallery` generates WebP, the others keep the image's source
format). A format can be set per shortcode invocation (`format="webp"`),
globally or per shortcode:

```toml
[params.images]
  # format = 'webp' # global default for all image shortcodes

  [params.images.formats]
    gallery = 'webp'
    image-compare = 'webp'
    post-image = 'webp'
    figure = 'webp'
```

The global format can also be set as a string shorthand via
`[params] images = 'webp'`; the special value `original` (and an empty
value) keeps the source format. Resolution order: shortcode `format`
parameter → `images.formats.<shortcode name>` → `images.format` → the
shortcode's historical default. Accepted values are Hugo's output formats
(`webp`, `avif`, `bmp`, `gif`, `jpeg`, `png`, `tiff`, see
[image processing](https://gohugo.io/content-management/image-processing/)).

Images Hugo can't process (e.g. SVG, JXL or HEIC sources) are passed
through unchanged; `figure` can only convert page bundle resources —
external URLs and static files keep their original format.

The generated OpenGraph preview image has its own setting,
`preview.og.format` (`jpeg` by default, `webp` supported) — when
explicitly configured it is also applied to prerendered preview images and
`ogpreview` resources, the implicit default leaves those untouched.

## IIIF manifests

To generate IIIF JSON manifests you need to add the `JSON` output format to the site `config.toml`.

```
[outputs]
    page = ["HTML", "JSON"]
```

### Place information

Single page manifests carry place information derived from the page front
matter, all of it optional — entries are only added when the data exists:

* `Place`: names of all tags whose term page carries `params.itemType: place`
  (bilingual, taken from the term page translations)
* `Year`: the term page's `params.year`, one entry per matched place term
* `Address`: the page's `params.address`
* `Coordinates`: the page's `params.geojson.coordinates` (GeoJSON order,
  longitude first, `Point` geometries only)

All entry labels are read from the theme's `iiif*` i18n keys and built as
language maps covering every site language (Hugo >= 0.168.0, see
[hugo#7844](https://github.com/gohugoio/hugo/issues/7844)) — see the
[manifest labels documentation](exampleSite/content/iiif/page-metadata.md)
for the key list.

If the page has a `params.geojson` geometry, the manifest also gets the
[navPlace](https://iiif.io/api/extension/navplace/) extension property (a
GeoJSON-LD `FeatureCollection`), and the manifest `@context` is switched to
the array form with the navPlace context included first. The extension is
Presentation 3 only: version 4 manifests and section manifests never
receive it, and `params.geojson` without `coordinates` fails the build.

Collections aggregate the same way: a collection carries a `navPlace`
property with one feature per member manifest page that has geometry (the
spec allows `navPlace` on Collections), switching its `@context` the same
way. Collections without geo members are unchanged.

## Search (Pagefind)

The theme's `search` layout (see `exampleSite/content/search/`) is based
on [Pagefind](https://pagefind.com/) — `@pagefind/modular-ui` and the
`pagefind` CLI ship with the theme's `package.json` and are merged into
the site's dependencies by `scripts/init/package.json.sh`. Pagefind
indexes the **rendered** site, so the index must be (re)built after every
`hugo` run, using the theme's `pagefind-index.yaml` as configuration:

```
npx pagefind --config pagefind-index.yaml
```

Without an index the search page renders, but the search bundle finds
nothing — see "Run the JS runtime check against the example site" in
`Upgrade.md`.

When the site sets `[params.webMcpSearch] enabled = true`, the search is
additionally exposed to AI agents as a WebMCP tool on every page
(opt-in, see the [search page documentation](exampleSite/content/templates/search.md)
under "WebMCP / AI agents").

## Webmentions / Pingback

The theme ships a self-contained PHP collector for
[webmentions](https://www.w3.org/TR/webmention/) and classic pingbacks
(`services/webmentions/`, no database, no read API). Deployment and
data collection share a single connection to the web host
(`DEPLOY_SERVER`/`DEPLOY_USER`/`DEPLOY_PATH`/`DEPLOY_PASS`, defined
once in `scripts/webmention/host.sh`): `scripts/webmention/deploy.sh`
deploys the service, the same workflow harvests the flat files over
that connection and `scripts/webmention/lint.py` merges them, then the
merged `data/webmentions/mentions.json` is committed to the site
repository's `main` branch (`[skip ci]`) — Hugo reads it directly as
build data, no HTTP during the build.

```toml
[params.webmentions]
  endpoint = 'https://example.org/webmentions/endpoint.php'
  advertisePingback = true
```

The theme's default `hugo.toml` already sets
`endpoint = 'https://static.projektemacher.org/services/webmention.php'`;
site configs can override or unset it.

With `endpoint` set the document head advertises the endpoints
(`<link rel="webmention">` plus a `pingback` link by default -
`advertisePingback = false` disables just the pingback link) and
received mentions render below the page content
(`layouts/_partials/webmentions/list.html`, also available as the
`{{< webmentions >}}` shortcode). See
[services/webmentions/README.md](services/webmentions/README.md) for
the complete process, deployment and operations guide.

# Scripts

## Fonts

Fonts are provided by the Fontsource npm packages in `fonts/package.json` and
copied into `static/fonts/` together with generated CSS (`assets/css/fonts/`)
and SCSS (`assets/scss/npm-fonts/`) by:

```
./scripts/fonts.sh
```

Run it before building — sites consuming the theme as a submodule use
`scripts/init/get-fonts.sh` instead. See `Upgrade.md` ("Upgrading fonts to the
npm (Fontsource) based system") for the integration options and the SCSS
migration guide.

## UltraHDR images (PyUHDR)

`scripts/PyUHDR` turns SDR JPEGs into UltraHDR JPEGs (gainmap) using
`ultrahdr_app`; the CLI entry point is `scripts/enhance_image.py`, run from
the input image's directory:

```
python3 scripts/enhance_image.py --input photo.jpg --output photo-hdr.jpg
```

A local `ultrahdr_app` binary is used directly when present (macOS:
`brew install libultrahdr`); Docker is only a fallback. See
[scripts/PyUHDR/README.md](scripts/PyUHDR/README.md) for installation
(including the Docker-free setup), the Python API and the gainmap pipeline
options, and the `pyuhdr` agent skill above for invoking it via a coding
agent.

## i18n language files (IMPORTANT: run before building)

The `i18n/` directory contains source fragments named `<id>.<lang>.toml` (e.g. `iiif.en.toml`, `theme.de.toml`). The tag translations are split analogously and live in the `tags/` subdirectory: `tags/common.<lang>.toml` holds the shared/multi-site tags, and there is one fragment per blog (`christianmahnke`, `ric`, `vintagereality`, `yaapb`, `never-built`, `kinderbuecher`, `labs`, `vorsatzpapier`, `schriftmuster`). The merged files `i18n/en.toml` and `i18n/de.toml` are **generated** (gitignored) and are what Hugo actually loads.

```
./scripts/init/i18n.sh i18n
```

This merges all fragments into `i18n/<lang>.toml` and **deletes the fragments from the worktree** in the process. CI always runs this before any Hugo build (see `.github/workflows/test.yml` and `.github/workflows/deploy.yaml`). The merging itself lives in `scripts/merge-i18n.py` (invoked by the `i18n.sh` wrapper, `--keep` keeps the fragments; stdlib-only, no `toml` package or other pip dependencies — it replaces the deleted `merge-toml.py`, sites that copied that script should switch); a key defined in two fragments of the same language is a hard error instead of silently producing invalid TOML.

**Gotcha:** if the fragment files are present at build time (e.g. after `git checkout` / `git restore` of `i18n/`), multilingual site builds (exampleSite) fail with a cryptic error like:

```
ERROR error building site: "art-x-3d.de": language: tag is not well-formed
```

That's Hugo's i18n loader parsing the fragment filename `3d.de.toml` as a BCP47 language tag (Go maps the unknown base `3d` to the private-use tag `art-x-3d`). Fix: make sure the fragments are deleted before building — re-running the merge script removes them (an already existing merged `<lang>.toml` is regenerated with a warning instead of being kept).

**Translation completeness:** CI runs `python ./scripts/check_i18n.py i18n` (the `test_i18n` job) which fails when any language is missing keys that another language defines, when a fragment defines different keys per language, or when a key is defined in more than one fragment of a language. The job also runs `python ./scripts/test-merge-i18n.py`, a smoke test that merges copies of the fragments and asserts the output (including rejection of duplicate keys). Both checks work on merged files and unmerged fragments alike, so they can also be run locally:

```
python ./scripts/check_i18n.py i18n
```

To enable the merging of node dependencies including the `script` section you may want to add the following snippet to your setup

```
#NPM dependencies
echo "Calling theme scripts"
for SCRIPT in $PWD/themes/projektemacher-base/scripts/init/*.sh ; do
    echo "Running $SCRIPT"
    bash "$SCRIPT"
done
```

# Shortcode dependencies

Some shortcodes shipped with the theme require additional NPM packages and module mounts in the **site**:

| Shortcode | NPM package | Required mount |
|-----------|-------------|----------------|
| `gallery` | `photoswipe` | `source = "node_modules/photoswipe/dist"`, `target = "assets/css/photoswipe"` |
| `model` / `hdr-model` | `three` | – |
| `hdr-model`, `hdr-canvas`, `hdr-check`, `hdr-canvas-check` | `@projektemacher/hdr-canvas` | – |
| `chart` / `csv-chart` | `echarts` | – |
| `iiif/kasane`, `iiif/collection` | `iiif-kasane` | – (the theme ships the dependency and publishes the package stylesheet as `ts/iiif/style.css` via its own module mounts) |

The shortcode asset pipeline (`partials/shortcodes/shortcode-helper.html`) only includes these on pages actually using the shortcode. Missing mounts produce a `warnf` message, the shortcode markup itself still renders.

# Development dependencies

## Dart SASS on Mac OS

Download the binary from https://github.com/sass/dart-sass-embedded/releases and install it to `/usr/local/bin/`.

To use Dart SASS on the command line also install it from brew

```
brew install sass/sass/sass
```

# Docker images

The `docker/` directory holds images used by the project's CI — see
`docker/graphics/README.md`. The images are built and pushed to
`ghcr.io` by the `Publish Docker images` workflow
(`.github/workflows/docker.yml`):

* `ghcr.io/cmahnke/projektemacher-base/graphics` — graphics processing
  (ImageMagick with JXL/UHDR support, libvips, Inkscape, Ghostscript,
  XSLT processor), so CI jobs don't have to install the system packages
  on the runner itself.

# Installation

Checking out as submodule

```
cd themes
git submodule add https://github.com/cmahnke/projektemacher-base.git
git commit
```

Don't forget to add `projektemacher-base` to `config.toml`


# Example site

The [example site](https://cmahnke.github.io/projektemacher-base/) is currently unfinished.

# TODO
* Finish example site
* Include nomalize.js by default
* Finish shortcode metadata

# Tools

* [IIIF validator](https://presentation-validator.iiif.io/)


# Python Modules

# JXL support

JXL images are handled by [pyvips](https://libvips.github.io/pyvips/) — the
Python bindings for libvips, which decodes JXL natively (via libjxl). This
needs a libvips installation with JXL support on the system, no Python
compile step is involved:

* macOS: `brew install vips`
* Debian/Ubuntu: `apt install libvips-tools` (libjxl support is included)
