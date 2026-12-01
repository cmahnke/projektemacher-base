---
title: "Barrierefreiheitserklärung"
metaPage: true
displayinlist: false
sitemap_exclude: true
robotsdisallow: true
sitemap:
  disable: true
---

Stand: 1. Dezember 2026

Der Betreiber dieser Website ist bemüht, die Website barrierefrei zugänglich zu machen. Als rein privates, nicht-kommerzielles Projekt besteht keine gesetzliche Pflicht zur Veröffentlichung einer Barrierefreiheitserklärung; diese Erklärung wird freiwillig bereitgestellt.

## Beschreibung der Website

Diese Erklärung bezieht sich auf Websites, die mit dem Projektemacher Base Theme erstellt werden (Hugo-Theme für Blogs und Dokumentationsseiten) sowie auf die mitgelieferte Beispielsite.

## Konformitätsstatus

Diese Website ist **teilweise barrierefrei**. Das bedeutet: Ein Großteil der Inhalte erfüllt die Anforderungen, einzelne Bereiche weisen noch Barrieren auf.

Die Bewertung orientiert sich an den **Web Content Accessibility Guidelines (WCAG) 2.1, Konformitätsstufe AA**, wie sie von der BITV 2.0 und der Norm EN 301 549 vorgegeben sind.

## Umgesetzte Maßnahmen

- Skip-Link („Zum Inhalt springen") als erstes Element jeder Seite
- Semantische Landmarkstruktur: `<header>`, `<main>`, `<footer role="contentinfo">`, gelabelte Haupt- und Fußzeilennavigation, Seiten- und Inhaltsverzeichnisse
- `lang`-Attribut für die Dokumentensprache; Sprachumschalter mit `hreflang` und `lang`
- Tastaturbedienbares Hauptmenü als echtes Bedienelement mit Zustandsanzeige (`aria-expanded`), Escape-Schließen und Fokusrücksprung
- Sichtbare Fokusring-Markierung (`:focus-visible`) in Menü, Cookie-Hinweis, Iframe-Einwilligung sowie Code- und Shell-Blöcken
- Bewegungsreduktion: Übergänge nur bei `prefers-reduced-motion: no-preference`
- Zoom-erhaltender Viewport ohne `user-scalable=no`
- Alternativtexte mit Fallback auf Bildunterschrift oder Beitragstitel; dekorative Bilder mit `alt=""`
- Einwilligungs-Overlay (Opt-in) für externe Iframes, als Schalter mit Checkbox-Fallback
- Gelabelte Bedienelemente: Suche, Cookie-Hinweis, Audio-Player (`aria-pressed`), Karten, Diagramme und 3D-Leinwände
- Mehrsprachige Oberfläche (Deutsch und Englisch) mit vollständiger Übersetzung aller Bedienelemente

## Bekannte Einschränkungen

- Mehrere `<h1>`-Elemente pro Seite möglich (Seitenkopf plus Beitragstitel); verschachtelter Banner-Landmark im Kopfbereich
- Kein globales `:focus-visible`-System; der Bildvergleich entfernt die Fokusmarkierung ausdrücklich
- Kein Kontrastversprechen für nutzerüberschreibbare Farbpaletten; nur Skip-Link und Cookie-Schaltflächen sind kontrastgeprüft dokumentiert
- Fehlende Alt-Texte werden still als leer ausgegeben und sind von gewollt dekorativen Bildern nicht unterscheidbar
- Keine Video-Unterstützung, keine Untertitel, Audiodeskription oder Transkripte; der Audio-Player hat kein Transkript
- Keine Auszeichnung von Sprachwechseln innerhalb von Beiträgen (Mehrsprachigkeit nur auf Seitenebene)
- Diagramme (Mermaid) ohne Textalternative, Charts ohne Datentabelle, Karten ohne Listen-Alternative, 3D-Modelle ohne Textbeschreibung
- Cookie-Hinweis nicht als Dialog (kein Fokus-Trap); Sucheingabe ohne `<label>`
- Inhalte Dritter liegen außerhalb des Einflusses der Website: IIIF-Viewer (Kasane, Tify), OpenLayers, PhotoSwipe, ECharts, Howler, PDF.js, Pagefind-Suchelemente sowie YouTube-, Mastodon- und Instagram-Einbettungen; deren Tastatur- und Screenreader-Verhalten kann das Theme nicht garantieren
- In älteren Beiträgen können nicht barrierefreie Elemente vorkommen (z. B. Sprachmischungen, fehlende Alternativen)

## Erstellung der Erklärung

Diese Erklärung wurde am 1. Dezember 2026 erstellt. Die Bewertung beruht auf einer eigenen Prüfung (Selbsteinschätzung): manuelle Durchsicht der Seitenstrukturen, Tastaturnavigation sowie automatisierte Prüfung mit axe und Lighthouse (Referenzwerkzeuge, kein CI-Gate). Eine Überprüfung durch eine unabhängige Schlichtungsstelle hat nicht stattgefunden.

## Schlichtungsverfahren

Da es sich um ein privates Angebot ohne markt- oder verwaltungsrechtliche Pflichten handelt, ist kein Durchsetzungs- oder Schlichtungsverfahren nach dem Behindertengleichstellungsgesetz (BGG) vorgesehen.

<p class="small">Nach dem Vorbild der <a href="https://nebeleule.de/barrierefreiheit/">Barrierefreiheitserklärung von Nebeleule</a></p>
