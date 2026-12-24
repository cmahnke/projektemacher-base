---
title: pdf-preview
params:
  displayinlist: false
  metaPage: true
---

# pdf-preview

Embeds an inline PDF preview through the shared `addPDFViewer()` wrapper (from [PDFObject](https://pdfobject.com/)) into a uniquely ID'd div, with a fallback notice (i18n `InlinePDFNotSupported`) and an optional download link (i18n `pdfDownload`). Desktop browsers render the file with their native PDF viewer; on mobile browsers — where PDFObject's UA sniff disables native embeds — the bundled pdf.js viewer takes over inline (via `PDFJS_URL`, only passed when the viewer build exists, see Assets), instead of degrading to a download link. The path is relative to the page permalink (translation-aware).

## Parameters

| Parameter | Type | Required | Default | Purpose |
| --- | --- | --- | --- | --- |
| `pdf` | string | yes | — | PDF path relative to the page (nothing rendered when empty) |
| `page` | int | no | `1` | Initial page |
| `class` | string | no | `pdf-preview` | Extra class(es) appended to the container's `pdf-preview` class |
| `download` | any | no | `false` | Show the download link |

## Example

```text
{{</* pdf-preview pdf="document.pdf" page="2" download="true" */>}}
```

## Assets

Via the shortcode helper: JS `ts/pdf-preview.ts` and `ts/pdf-viewer.ts` (the shared `addPDFViewer()` wrapper), SCSS `scss/pdf-preview.scss`. The pdf.js mobile fallback additionally requires the viewer build at `static/pdfjs/web/viewer.html` (`scripts/pdfjs.sh`); without it, mobile visitors get the download fallback link.

## Warnings

- `warnf "File <page path>/<pdf> doens't exist!"` when the file can't be found on disk (rendering continues)

## Live demo

Embeds the [demo.pdf](demo.pdf) page resource of this page:

{{< pdf-preview pdf="demo.pdf" download="true" >}}
