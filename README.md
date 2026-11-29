# Immobilien
Immobilien in Greece

## Languages

The English page `index.html` and the texts in `i18n.js` are the sources.
The folders `de/`, `fr/`, `es/`, `el/`, `bg/`, `ru/` and `zh/` are generated —
do not edit them by hand. After changing `index.html` or `i18n.js`, run:

```
python3 build.py
```

This rebuilds all language pages, the hreflang links and `sitemap.xml`.
