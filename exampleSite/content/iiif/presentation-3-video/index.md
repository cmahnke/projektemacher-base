---
title: Presentation 3 video
params:
  displayinlist: false
  metaPage: true
outputs: [html, iiif-manifest]
resources:
  - name: demo-video
    src: demo.mp4
    params:
      hint: non-paged
      annotations:
        - label: {en: ["Demo annotation"]}
          body:
            value: "Whole canvas annotation on a video resource."
---

# Presentation API 3 video

This page generates a [Presentation API 3](https://iiif.io/api/presentation/3.0/) manifest from a video resource, see [Page metadata](../page-metadata/). The manifest is available as [`manifest.json`](manifest.json).

The video is painted as a `Video` content resource on its canvas (like audio resources, which are emitted as `Sound` bodies). The matching poster image `demo.mp4.jpg` provides the canvas thumbnail and dimensions; without a poster the canvas carries no dimensions or thumbnail. The canvas label falls back to the source file name without extension unless a resource `name` or `label` is set.

Annotations (whole canvas, no `xywh` fragments — only image canvases have pixel dimensions from the video poster) can be attached via the resource's `params.annotations`, see [Annotations](../annotations/).
