"""Check repository Markdown links and GitHub-style heading fragments offline."""
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r'\]\(<?([^\s)>]+)>?(?:\s+"[^"]*")?\)')
DOCS = re.compile(r'https://github.com/naxus-lang/naxus-docs/(?:blob|tree)/main/(.*)')


def markdown(text):
    fence = None
    for number, line in enumerate(text.splitlines(), 1):
        mark = re.match(r'^ {0,3}(`{3,}|~{3,})', line)
        if fence:
            if mark and mark[1].startswith(fence):
                fence = None
        elif mark:
            fence = mark[1]
        else:
            yield number, line


def headings(text):
    seen = set()
    for _, line in markdown(text):
        match = re.match(r'^#{1,6}\s+(.+)', line)
        if match:
            title = re.sub(r'\[([^]]+)\]\([^)]+\)', r'\1', match[1])
            slug = re.sub(r'[^\w -]', '', title.lower().strip()).replace(' ', '-')
            base, suffix = slug, 0
            while slug in seen:
                suffix += 1
                slug = f"{base}-{suffix}"
            seen.add(slug)
            yield slug
        yield from re.findall(r'<a (?:id|name)="([^"]+)">', line)


def check(root, siblings=()):
    files = {p.resolve(): p.read_text() for p in root.rglob('*.md')
             if not {'.git', '.work'}.intersection(p.relative_to(root).parts)}
    anchors = {p: set(headings(s)) for p, s in files.items()}
    errors = []
    count = 0
    for p in siblings:
        files[p.resolve()] = p.read_text()
    for p, text in files.items():
        for n, line in markdown(text):
            for link in LINK.findall(re.sub(r"`[^`]*`", "code", line)):
                shared = DOCS.fullmatch(link)
                if shared:
                    url, base = urlsplit(shared[1]), root
                elif p in anchors:
                    url, base = urlsplit(link), p.parent
                    if url.scheme or url.netloc:
                        continue
                else:
                    continue
                target = (base / unquote(url.path)).resolve() if url.path else p
                count += 1
                if (not (target == root or root in target.parents)
                        or '.work' in target.relative_to(root).parts
                        or not target.exists()):
                    errors.append(f'{p}:{n} missing {link}')
                elif url.fragment and unquote(url.fragment) not in anchors.get(target, set()):
                    errors.append(f'{p}:{n} unknown heading {link}')
    return count, errors


if __name__ == '__main__':
    count, errors = check(ROOT, map(Path, sys.argv[1:]))
    if (ROOT / 'issues').is_dir():
        from runpy import run_path
        try:
            run_path(str(ROOT / 'scripts/issues.py'))['register'](ROOT / 'issues')
        except (ValueError, OSError) as error:
            errors.append(str(error))
    for error in errors:
        print(error)
    print(f'{count} links, {len(errors)} errors')
    sys.exit(bool(errors))
