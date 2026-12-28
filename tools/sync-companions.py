#!/usr/bin/env python3
"""Refresh companion citations after relocating the encoding bindings.

The companion inputs are pinned to their pre-migration commits so this
operation is repeatable and does not append duplicate moved paragraphs.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
import re
import subprocess
from pathlib import Path

import yaml

BASELINES = {
    'proxy-server': '1e7396f9ae93',
    'delta-writes': 'e1df442f9111',
}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root', type=Path)
    ap.add_argument('--work-suffix', default='')
    args = ap.parse_args()
    spec = importlib.util.spec_from_file_location('split', Path(__file__).with_name('split-family.py'))
    split = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(split)
    release = json.loads(Path(__file__).with_name('family-versions.json').read_text())
    req = args.root / ('flexfiles-v2-requirements' + args.work_suffix)
    track = json.loads((req / 'ENCODING-TRACK-MAP.json').read_text())
    docs = {}
    for kind in (*split.KINDS, 'trusted-stateids', *BASELINES):
        name = split.repo(kind) if kind in split.KINDS else (
            'trusted-stateids' if kind == 'trusted-stateids' else 'flexfiles-v2-' + kind)
        directory = args.root / (name + args.work_suffix)
        path = directory / ('draft-haynes-nfsv4-' + name + '.md')
        text = path.read_text()
        record = []
        if kind in BASELINES:
            text = subprocess.check_output(['git', 'show', BASELINES[kind] + ':' + path.name], cwd=directory, text=True)
            record = json.loads(subprocess.check_output(
                ['git', 'show', BASELINES[kind] + ':CROSS-REFERENCES.json'], cwd=directory, text=True))['targets']
        front = yaml.safe_load(text.split('--- abstract', 1)[0][4:].replace('date: {DATE}', 'date: CURRENT'))
        tag = front['docname'].removesuffix('-latest').replace('draft-', 'I-D.', 1)
        docs[tag] = {'kind': kind, 'path': path, 'text': text, 'front': front, 'record': record,
                     'source_sha256': hashlib.sha256(text.encode()).hexdigest()}
    proxy_tag = 'I-D.haynes-nfsv4-flexfiles-v2-proxy-server'
    moved = track['external_moves']['proxy-server']
    proxy = docs[proxy_tag]
    if moved:
        marker = '# Security Considerations'
        if proxy['text'].count(marker) != 1:
            raise ValueError('Proxy security insertion marker is not unique')
        proxy['text'] = proxy['text'].replace(marker,
            '# Mixed-Encoding Layout Binding {#sec-mixed-encoding-binding}\n\n' + moved + '\n\n' + marker)
    implementation = json.loads(Path(__file__).with_name(
        'companion-implementation-clarifications.json').read_text())
    for doc in docs.values():
        for old, new in implementation.get(doc['kind'], []):
            if doc['text'].count(old) != 1:
                raise ValueError(('missing or ambiguous companion clarification',
                                  doc['kind'], old))
            doc['text'] = doc['text'].replace(old, new)
    owners = {}
    for tag, doc in docs.items():
        counts = [0] * 6
        mapping = {}
        for level, title, block in split.blocks(doc['text'].split('--- middle\n', 1)[1]):
            if not level or re.match(r'^#+[^\n]*\n\{:[^\n]*numbered="false"', block):
                continue
            counts[level - 1] += 1
            counts[level:] = [0] * (6 - level)
            number = '.'.join(map(str, counts[:level]))
            mapping['@' + title] = number
            for anchor in split.anchors(block):
                mapping[anchor] = number
                if anchor not in owners or tag == 'I-D.haynes-nfsv4-flexfiles-v2':
                    owners[anchor] = tag
        doc['anchors'] = mapping
    changes = {}
    for tag, doc in docs.items():
        if doc['kind'] not in BASELINES:
            continue
        original = doc['text']
        body = original.split('--- abstract', 1)[1]
        record = []
        replacements = []
        for old in doc['record']:
            target, anchor = old['document'], old['anchor']
            if anchor == 'sec-encoding-replicated':
                target, anchor = 'I-D.haynes-nfsv4-flexfiles-v2', 'sec-ffv2-replicated-binding'
            if anchor == 'sec-encoding-passthrough':
                target, anchor = 'I-D.haynes-nfsv4-flexfiles-v2', 'sec-ffv2-passthrough-binding'
            number = docs[target]['anchors'][anchor]
            before = '{{Section ' + old['section'] + ' of ' + old['document'] + '}}'
            after = '{{Section ' + number + ' of ' + target + '}}'
            if before not in body:
                raise ValueError(('companion citation missing', tag, old))
            replacements.append((before, after))
            record.append({'document': target, 'anchor': anchor, 'section': number})
        # Replace in one pass so a newly assigned section number cannot be
        # mistaken for an old citation with the same spelling.
        rewrite = dict(replacements)
        body = re.sub(r'\{\{Section [\d.]+ of I-D\.[\w.-]+\}\}', lambda m: rewrite.get(m[0], m[0]), body)

        def resolve(match):
            token = match[1].strip().lstrip('?!')
            if token in doc['anchors']:
                return match[0]
            if token not in owners:
                return match[0]
            target = owners[token]
            number = docs[target]['anchors'][token]
            record.append({'document': target, 'anchor': token, 'section': number})
            return '{{Section ' + number + ' of ' + target + '}}'

        body = re.sub(r'\{\{([^{}]+)\}\}', resolve, body)
        front = copy.deepcopy(doc['front'])
        oldrefs = {**(front.get('normative', {}) or {}), **(front.get('informative', {}) or {})}
        refs = set(re.findall(r'I-D\.[\w.-]+', body))
        for group in ('normative', 'informative'):
            front[group] = {key: value for key, value in (front.get(group, {}) or {}).items()
                            if not key.startswith('I-D.') or key in refs}
        for reference in sorted(refs):
            if reference == tag:
                raise ValueError(('companion self citation', tag))
            definition = copy.deepcopy(oldrefs.get(reference) or {})
            if reference in docs:
                definition['title'] = docs[reference]['front']['title']
                definition.setdefault('author', [{'ins': 'T. Haynes', 'name': 'Thomas Haynes'}])
                stem = reference.replace('I-D.', 'draft-', 1)
                version = stem + '-' + release['revisions'][stem]
                definition['seriesinfo'] = {'Internet-Draft': version}
                definition['date'] = release['date']
                definition['target'] = 'https://datatracker.ietf.org/doc/html/' + version
            group = 'informative' if reference in (doc['front'].get('informative', {}) or {}) else 'normative'
            front[group][reference] = definition
        for group in ('normative', 'informative'):
            front[group] = dict(sorted(front[group].items()))
        header = yaml.safe_dump(front, sort_keys=False, allow_unicode=False, width=75).replace('date: CURRENT', 'date: {DATE}')
        result = '---\n' + header + '\n--- abstract' + body
        doc['path'].write_text(result)
        unique = {(entry['document'], entry['anchor']): entry for entry in record}
        (doc['path'].parent / 'CROSS-REFERENCES.json').write_text(json.dumps(
            {'targets': sorted(unique.values(), key=lambda entry: (entry['document'], entry['anchor']))}, indent=2) + '\n')
        changes[doc['kind']] = {'source_commit': BASELINES[doc['kind']],
            'source_sha256': doc['source_sha256'],
            'citation_updates': replacements,
            'implementation_rewrites': implementation.get(doc['kind'], [])}
    (req / 'COMPANION-SOURCE-MAP.json').write_text(json.dumps(changes, indent=2) + '\n')
    print('Updated Proxy and Delta bindings and stable section citations')


if __name__ == '__main__':
    main()
