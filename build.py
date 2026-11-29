#!/usr/bin/env python3
"""Builds the language versions of the site.

index.html (English) and i18n.js (all texts) are the sources. After changing
either, run `python3 build.py` in this folder. It writes de/index.html,
fr/index.html, ... and updates the hreflang links in index.html and sitemap.xml.
"""
import datetime
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = 'https://www.cliffface.gr/'
LANGS = ['en', 'de', 'fr', 'es', 'el', 'bg', 'ru', 'zh']
HTML_LANG = {'zh': 'zh-CN'}
OG_LOCALE = {'en': 'en_GB', 'de': 'de_DE', 'fr': 'fr_FR', 'es': 'es_ES', 'el': 'el_GR', 'bg': 'bg_BG', 'ru': 'ru_RU', 'zh': 'zh_CN'}
EXTRA_SITEMAP = ['floor-plan.pdf']


def url_for(lang):
    return SITE if lang == 'en' else f'{SITE}{lang}/'


def load_texts():
    raw = open(os.path.join(ROOT, 'i18n.js'), encoding='utf-8').read()
    body = raw.split('window.I18N = ', 1)[1].rstrip().rstrip(';')
    return json.loads(body)


def hreflang_block():
    lines = [f'  <link rel="alternate" hreflang="{HTML_LANG.get(l, l)}" href="{url_for(l)}">' for l in LANGS]
    lines.append(f'  <link rel="alternate" hreflang="x-default" href="{SITE}">')
    return '  <!-- hreflang:start -->\n' + '\n'.join(lines) + '\n  <!-- hreflang:end -->\n'


def set_hreflang(s):
    return re.sub(r'  <!-- hreflang:start -->\n.*?  <!-- hreflang:end -->\n', lambda m: hreflang_block(), s, flags=re.S)


def strip_tags(t):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', t))).strip()


def translate(src, lang, texts):
    t, en = texts[lang], texts['en']
    s = src
    missing = []
    for key, en_val in en.items():
        if key.startswith('meta.') or key not in t:
            continue
        pat = re.compile(r'(data-i18n="' + re.escape(key) + r'"[^>]*>)' + re.escape(en_val) + r'(?=<)')
        if pat.search(s) is None:
            if f'data-i18n="{key}"' in s:
                missing.append(key)
            continue
        s = pat.sub(lambda m: m.group(1) + t[key], s)
    if missing:
        raise SystemExit(f'[{lang}] English text in index.html differs from i18n.js for: {missing}')

    # captions -> alt text and lightbox captions
    def fix_figure(m):
        block = m.group(0)
        cap = re.search(r'<figcaption[^>]*>(.*?)</figcaption>', block, re.S)
        if not cap:
            return block
        text = html.escape(strip_tags(cap.group(1)), quote=True)
        block = re.sub(r'data-caption="[^"]*"', f'data-caption="{text}"', block)
        block = re.sub(r'(<img [^>]*?)alt="[^"]*"', lambda mm: mm.group(1) + f'alt="{text}"', block)
        return block
    s = re.sub(r'<figure class="gallery-item[^"]*">.*?</figure>', fix_figure, s, flags=re.S)

    # head
    title = html.escape(t['meta.title'], quote=True)
    desc = html.escape(t['meta.desc'], quote=True)
    s = s.replace('<html lang="en"', f'<html lang="{HTML_LANG.get(lang, lang)}" data-page-lang="{lang}"', 1)
    s = re.sub(r'<title>.*?</title>', f'<title>{title}</title>', s, count=1)
    s = re.sub(r'(<meta name="description" content=")[^"]*(")', lambda m: m.group(1) + desc + m.group(2), s, count=1)
    s = re.sub(r'(<meta property="og:title" content=")[^"]*(")', lambda m: m.group(1) + title + m.group(2), s, count=1)
    s = re.sub(r'(<meta property="og:description" content=")[^"]*(")', lambda m: m.group(1) + desc + m.group(2), s, count=1)
    s = s.replace(f'<meta property="og:url" content="{SITE}">', f'<meta property="og:url" content="{url_for(lang)}">', 1)
    s = s.replace(f'<link rel="canonical" href="{SITE}">', f'<link rel="canonical" href="{url_for(lang)}">', 1)
    s = s.replace('<meta property="og:locale" content="en_GB">', f'<meta property="og:locale" content="{OG_LOCALE[lang]}">', 1)

    # language selector: preselect this language
    s = s.replace(f'<option value="{lang}">', f'<option value="{lang}" selected>', 1)

    # relative file paths one folder up
    def up(m):
        attr, val = m.group(1), m.group(2)
        if not val or re.match(r'^(https?:|mailto:|tel:|#|/|data:|\.\./)', val):
            return m.group(0)
        return f'{attr}="../{val}"'
    s = re.sub(r'\b(src|href|poster|data-src)="([^"]*)"', up, s)
    return s


def sitemap():
    today = datetime.date.today().isoformat()
    alts = '\n'.join(f'    <xhtml:link rel="alternate" hreflang="{HTML_LANG.get(l, l)}" href="{url_for(l)}"/>' for l in LANGS)
    alts += f'\n    <xhtml:link rel="alternate" hreflang="x-default" href="{SITE}"/>'
    urls = [f'  <url>\n    <loc>{url_for(l)}</loc>\n    <lastmod>{today}</lastmod>\n{alts}\n  </url>' for l in LANGS]
    urls += [f'  <url>\n    <loc>{SITE}{p}</loc>\n    <lastmod>{today}</lastmod>\n  </url>' for p in EXTRA_SITEMAP]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
            + '\n'.join(urls) + '\n</urlset>\n')


def main():
    texts = load_texts()
    src_path = os.path.join(ROOT, 'index.html')
    src = set_hreflang(open(src_path, encoding='utf-8').read())
    if '<meta property="og:locale"' not in src:
        src = src.replace('  <meta property="og:site_name"', '  <meta property="og:locale" content="en_GB">\n  <meta property="og:site_name"', 1)
    open(src_path, 'w', encoding='utf-8').write(src)
    for lang in LANGS[1:]:
        os.makedirs(os.path.join(ROOT, lang), exist_ok=True)
        open(os.path.join(ROOT, lang, 'index.html'), 'w', encoding='utf-8').write(translate(src, lang, texts))
    open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8').write(sitemap())
    print('Built:', ', '.join(f'{l}/' for l in LANGS[1:]), '+ sitemap.xml')


if __name__ == '__main__':
    main()
