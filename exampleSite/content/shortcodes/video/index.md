---
title: video
params:
  displayinlist: false
  metaPage: true
---

# video

Embeds a video file (page bundle resource) as an HTML5 `<video>` element. All files whose name starts with the `src` parameter are collected, one `<source>` per supported format (WebM, OGV, MP4/M4V) is emitted, the first matching image resource serves as the poster. The fallback text (i18n `videoUnsupported`) links the file for download.

An optional `caption` (markdown allowed) wraps the player in a `<figure>`/`<figcaption>` pair styled like an image caption.

## Parameters

| Parameter | Type | Required | Default | Purpose |
| --- | --- | --- | --- | --- |
| `src` | string | yes | — | File name (without extension) of the video, matched against the page resources |
| `caption` | string | no | — | Caption (markdown), wraps the player in a figure |
| `controls` | any | no | `true` | Show the browser controls, set to `false` to disable |
| `width` | string | no | `100%` | Player width |
| `height` | string | no | — | Player height |
| `autoplay` | bool | no | `false` | Start playback automatically |
| `loop` | bool | no | `false` | Loop playback |
| `muted` | bool | no | `false` | Mute playback |

## Example

```text
{{</* video src="demo" caption="A short test clip" */>}}
```

## Assets

SCSS `scss/shortcodes/video.scss` via the shortcode metadata (responsive player styles).

## Live demo

Embeds the [demo.mp4](demo.mp4) page resource of this page, with [demo.mp4.jpg](demo.mp4.jpg) as poster:

{{< video src="demo" caption="A short generated test clip" >}}
