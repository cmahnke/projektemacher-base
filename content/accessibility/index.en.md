---
title: "Accessibility statement"
metaPage: true
displayinlist: false
sitemap_exclude: true
robotsdisallow: true
sitemap:
  disable: true
---

As of 1 December 2026

The operator of this website strives to make the website accessible. As a purely private, non-commercial project, there is no legal obligation to publish an accessibility statement; this statement is provided voluntarily.

## Description of the website

This statement covers websites built with the Projektemacher Base theme (a Hugo theme for blogs and documentation sites) as well as the bundled example site.

## Conformance status

This website is **partially accessible**. This means that most content meets the requirements, but some areas still have barriers.

The assessment is based on the **Web Content Accessibility Guidelines (WCAG) 2.1, conformance level AA**, as specified by BITV 2.0 and EN 301 549.

## Implemented measures

- Skip link ("Skip to content") as the first element of every page
- Semantic landmark structure: header, main, footer (`role="contentinfo"`), labelled main and footer navigation, pagination and table of contents
- `lang` attribute for the document language; language switcher with `hreflang` and `lang`
- Keyboard-operable main menu as a real control with state indication (`aria-expanded`), Escape to close and focus return
- Visible focus rings (`:focus-visible`) in menu, cookie notice, iframe consent and code/shell blocks
- Reduced motion: transitions only under `prefers-reduced-motion: no-preference`
- Zoom-preserving viewport (no `user-scalable=no`)
- Image alternatives with fallback to caption or post title; decorative images use `alt=""`
- Opt-in consent overlay for external iframes, as a switch with checkbox fallback
- Labelled controls: search, cookie notice, audio player (`aria-pressed`), maps, charts and 3D canvases
- Multilingual interface (German and English) with full translation of all controls

## Known limitations

- Multiple `<h1>` elements per page are possible (site header plus post title); nested banner landmark in the header area
- No global `:focus-visible` system; the image comparison explicitly removes the focus outline
- No contrast guarantee for user-overridable colour palettes; only the skip link and cookie buttons are documented as contrast-checked
- Missing alt text is silently emitted as empty and is indistinguishable from intentional decoration
- No video support, captions, audio description or transcripts; the audio player has no transcript
- No in-content language-change markup (multilingual only at page level)
- Diagrams (Mermaid) without text alternatives, charts without data tables, maps without list alternatives, 3D models without text descriptions
- Cookie notice is not a dialog (no focus trap); search input has no `<label>`
- Third-party content is outside this website's control: IIIF viewers (Kasane, Tify), OpenLayers, PhotoSwipe, ECharts, Howler, PDF.js, Pagefind UI, and YouTube, Mastodon and Instagram embeds; the theme cannot guarantee their keyboard and screen-reader behaviour
- Older posts may contain non-accessible elements (e.g. language mixing, missing alternatives)

## Preparation of this statement

Created on 1 December 2026. Based on a self-assessment: manual review of page structures, keyboard navigation, and automated checks with axe and Lighthouse (reference tools, not a CI gate). No independent review by a conciliation body has taken place.

## Conciliation procedure

As this is a private offering with no market-law or administrative-law obligations, no enforcement or conciliation procedure under the German Disability Equality Act (BGG) applies.

<p class="small">Automatic translation</p>
