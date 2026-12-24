#!/usr/bin/env python3
"""Check family citations, owner anchors, and rendered section targets.

Requires sibling author repositories and PyYAML. Use --work-suffix for
isolated worktrees and --rendered to require the corresponding HTML.
"""
import argparse
import importlib.util
import json
import re
from pathlib import Path

import yaml


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root', type=Path)
    ap.add_argument('--work-suffix', default='')
    ap.add_argument('--rendered', action='store_true')
    args = ap.parse_args()
    spec = importlib.util.spec_from_file_location(
        'split_family', Path(__file__).with_name('split-family.py'))
    split = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(split)
    kinds = (*split.KINDS, 'trusted-stateids', 'proxy-server', 'delta-writes')
    docs = {}
    errors = []
    for kind in kinds:
        name = split.repo(kind) if kind in split.KINDS else (
            'trusted-stateids' if kind == 'trusted-stateids' else 'flexfiles-v2-' + kind)
        directory = args.root / (name + args.work_suffix)
        if kind == 'trusted-stateids' and not directory.exists():
            directory = args.root / name
        path = directory / ('draft-haynes-nfsv4-' + name + '.md')
        text = path.read_text()
        front = yaml.safe_load(text.split('--- abstract', 1)[0][4:].replace(
            'date: {DATE}', 'date: CURRENT'))
        tag = front['docname'].removesuffix('-latest').replace('draft-', 'I-D.', 1)
        counts = [0] * 6
        anchors = {}
        numbers = set()
        for level, title, block in split.blocks(text.split('--- middle\n', 1)[1]):
            if not level or re.match(r'^#+[^\n]*\n\{:[^\n]*numbered="false"', block):
                continue
            counts[level - 1] += 1
            counts[level:] = [0] * (6 - level)
            number = '.'.join(map(str, counts[:level]))
            numbers.add(number)
            anchors['@' + title] = number
            for anchor in split.anchors(block):
                anchors[anchor] = number
        html = path.with_suffix('.html')
        rendered = set(re.findall(r'<section id="section-([^"]+)"', html.read_text())) if html.exists() else None
        if args.rendered and rendered is None:
            errors.append(name + ': rendered HTML missing')
        docs[tag] = (path, text, front, anchors, numbers, rendered)
    checked = 0
    for tag, (path, text, front, anchors, numbers, rendered) in docs.items():
        refs = {**front.get('normative', {}), **front.get('informative', {})}
        body = text.split('--- abstract', 1)[1]
        for token in re.findall(r'\{\{([^{}]+)\}\}', body):
            token = ' '.join(token.split()).lstrip('?!')
            match = re.fullmatch(r'Section ([\d.]+) of (I-D\.[\w.-]+)', token)
            target = match[2] if match else token
            if target not in docs:
                continue
            checked += 1
            if target not in refs:
                errors.append(path.name + ': undeclared family reference ' + target)
            if match:
                destination = docs[target]
                if match[1] not in destination[4]:
                    errors.append(path.name + ': nonexistent target ' + token)
                if args.rendered and match[1] not in (destination[5] or set()):
                    errors.append(path.name + ': target absent from HTML ' + token)
        if re.search(r'\{\{I-D\.[^{}]+\}\},\s*sec-[\w-]+', body):
            errors.append(path.name + ': raw external source-anchor pseudo-citation')
        if 'I-D.haynes-nfsv4-flexfiles-v2-layout' in body:
            errors.append(path.name + ': citation still names the retired layout candidate')
        record = path.parent / 'CROSS-REFERENCES.json'
        if record.exists():
            for entry in json.loads(record.read_text())['targets']:
                destination = docs[entry['document']]
                actual = destination[3].get(entry['anchor'])
                if actual != entry['section']:
                    errors.append(path.name + ': owner anchor moved: ' + str(entry))
                citation = '{{Section ' + entry['section'] + ' of ' + entry['document'] + '}}'
                if citation not in body:
                    errors.append(path.name + ': recorded citation missing: ' + citation)
    if errors:
        print('\n'.join(errors))
        return 1
    print(f'{len(docs)} documents; {checked} family citations and recorded owner anchors checked')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
