#!/usr/bin/env python3
"""Tient à jour ce qui se répète d'une page à l'autre (site statique, sans build).

1. Blocs communs : le contenu de tools/blocs/<nom>.<langue>.html remplace, dans chaque
   page, ce qui se trouve entre <!-- BLOC:<nom> --> et <!-- /BLOC:<nom> -->.
2. FAQ : la FAQPage des données structurées est recopiée depuis la FAQ visible.

Usage, depuis la racine du dépôt :
  python3 tools/sync.py          met les pages à jour
  python3 tools/sync.py --check  ne modifie rien, code 1 si une page n'est pas à jour
"""
import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
BLOCK = re.compile(r'(<!-- BLOC:([a-z]+) -->\n).*?(<!-- /BLOC:\2 -->)', re.S)
FAQ = re.compile(r'<summary>(.*?)</summary>\s*<div class="answer"><p>(.*?)</p></div>', re.S)
JSONLD = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)


def text(fragment):
    return html.unescape(re.sub(r'<[^>]+>', '', fragment)).strip()


def sync(page):
    lang = re.search(r'<html lang="([a-z]{2})', page).group(1)
    page = BLOCK.sub(lambda m: m[1] + (ROOT / f'tools/blocs/{m[2]}.{lang}.html').read_text() + m[3], page)
    found = JSONLD.search(page)
    if found:
        data = json.loads(found[2])
        for node in data['@graph']:
            if node['@type'] == 'FAQPage':
                node['mainEntity'] = [
                    {'@type': 'Question', 'name': text(q),
                     'acceptedAnswer': {'@type': 'Answer', 'text': text(a)}}
                    for q, a in FAQ.findall(page)]
        dump = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
        page = page[:found.start(2)] + dump + page[found.end(2):]
    return page


def main():
    check = '--check' in sys.argv
    stale = []
    for path in sorted(ROOT.rglob('index.html')):
        before = path.read_text()
        after = sync(before)
        if after != before:
            stale.append(str(path.relative_to(ROOT)))
            if not check:
                path.write_text(after)
    print(('À mettre à jour : ' if check else 'Mis à jour : ') + (', '.join(stale) or 'rien'))
    return 1 if check and stale else 0


if __name__ == '__main__':
    sys.exit(main())
