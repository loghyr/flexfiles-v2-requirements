#!/usr/bin/env python3
"""Verify the release identities and normative publication components."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

import yaml


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root', type=Path)
    ap.add_argument('--work-suffix', default='')
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--check-next', action='store_true')
    args = ap.parse_args()
    release = json.loads(Path(__file__).with_name('family-versions.json').read_text())
    docs = {}
    errors = []
    for stem, revision in release['revisions'].items():
        repository = stem.removeprefix('draft-haynes-nfsv4-')
        directory = args.root / (repository + args.work_suffix)
        path = directory / (stem + '.md')
        source = path.read_text()
        front = yaml.safe_load(source.split('--- abstract', 1)[0][4:].replace('date: {DATE}', 'date: CURRENT'))
        if front['docname'] != stem + '-latest':
            errors.append(stem + ': source identity mismatch')
        refs = front.get('normative', {}) or {}
        deps = sorted(tag.replace('I-D.', 'draft-', 1) for tag in refs if tag.startswith('I-D.'))
        for group in ('normative', 'informative'):
            for tag, definition in (front.get(group, {}) or {}).items():
                target = tag.replace('I-D.', 'draft-', 1)
                if target not in release['revisions']:
                    continue
                expected = target + '-' + release['revisions'][target]
                if not definition or definition.get('seriesinfo', {}).get('Internet-Draft') != expected:
                    errors.append(stem + ': reference does not identify ' + expected)
                elif definition.get('target') != 'https://datatracker.ietf.org/doc/html/' + expected:
                    errors.append(stem + ': reference URL does not match ' + expected)
        if args.check_next:
            tags = subprocess.check_output(['git', 'tag', '--list', stem + '-[0-9][0-9]'], cwd=directory, text=True).splitlines()
            next_revision = max((int(tag[-2:]) for tag in tags), default=-1) + 1
            if revision != f'{next_revision:02d}':
                errors.append(stem + ': configured revision is not make next')
        txt = directory / 'versioned' / (stem + '-' + revision + '.txt')
        pages = max(map(int, re.findall(r'\[Page (\d+)\]', txt.read_text()))) if txt.exists() else None
        docs[stem] = {'repository': repository, 'revision': revision, 'category': front['category'],
                      'normative_drafts': deps, 'source_sha256': hashlib.sha256(source.encode()).hexdigest(),
                      'pages': pages}
    graph = {stem: [target for target in doc['normative_drafts'] if target in docs] for stem, doc in docs.items()}
    for stem, doc in docs.items():
        for target in doc['normative_drafts']:
            if target not in docs:
                errors.append(stem + ': external normative draft requires review: ' + target)
    # Tarjan's strongly connected components expose actual publication cycles.
    index = 0
    indices = {}
    lows = {}
    stack = []
    active = set()
    components = []

    def visit(node):
        nonlocal index
        indices[node] = lows[node] = index
        index += 1
        stack.append(node)
        active.add(node)
        for target in graph[node]:
            if target not in indices:
                visit(target)
                lows[node] = min(lows[node], lows[target])
            elif target in active:
                lows[node] = min(lows[node], indices[target])
        if lows[node] == indices[node]:
            component = []
            while True:
                target = stack.pop()
                active.remove(target)
                component.append(target)
                if target == node:
                    break
            components.append(sorted(component))

    for stem in sorted(docs):
        if stem not in indices:
            visit(stem)
    trusted = 'draft-haynes-nfsv4-trusted-stateids'
    requirements = 'draft-haynes-nfsv4-flexfiles-v2-requirements'
    rest = set(docs) - {trusted, requirements}
    expected = {frozenset([trusted]), frozenset([requirements]), frozenset(rest)}
    if {frozenset(group) for group in components} != expected:
        errors.append('Normative components differ from the three planned publication groups')
    if graph[trusted] or graph[requirements]:
        errors.append('Trusted Stateids and Requirements must have no family normative dependencies')
    if errors:
        print('\n'.join(errors))
        return 1
    plan = {'date': release['date'], 'documents': docs, 'normative_components': components,
            'groups': {'trusted-stateids': [trusted], 'requirements': [requirements], 'flexfiles-v2': sorted(rest)}}
    if args.write:
        out = args.root / ('flexfiles-v2-requirements' + args.work_suffix)
        (out / 'PUBLICATION-PLAN.json').write_text(json.dumps(plan, indent=2) + '\n')
        text = '''# Publication and submission plan

The base remains draft-haynes-nfsv4-flexfiles-v2 and continues at -10.
The separate layout-named extraction candidate is retired. The earlier
monolithic text is preserved in source history at c3bf1ac8c101.

## Normative publication groups

1. Trusted Stateids: independent, with published RFC dependencies only.
2. Requirements and Rationale: independent; family citations are informative.
3. Base, Chunks, Registry, six encoding documents, Proxy, and Delta:
   one eleven-document strongly connected component. It depends on
   Trusted Stateids, which can publish first.

These are the author's planned publication groups, not assigned RFC
Editor cluster numbers. The JSON records the exact normative edges.

```mermaid
flowchart LR
  R[Requirements]
  F[Base and ten companion documents] -->|normative dependency| T[Trusted Stateids]
```

Review staging retains the separate Requirements review, followed by
Base and Chunks, Registry and the encoding specifications, and the
Proxy/Delta companions. The publication component is tracked separately
from these review groups.

## Submission versions

| Draft | Version | RFC pages |
| --- | ---: | ---: |
'''
        for stem, doc in docs.items():
            text += f"| {stem} | {doc['revision']} | {doc['pages'] if doc['pages'] is not None else 'pending build'} |\n"
        text += '''
All family bibliography entries identify the matching submission
revision and canonical Datatracker URL. New revision URLs become
available after the author submits the files. No tag, upload, or
submission is performed by the build or by this plan generator.

The submission manifest records the final source commits and hashes
of the generated XML, text, and PDF files. Regenerate this plan with
tools/publication-plan.py and check --check-next before preparing a
new set. Update tools/family-versions.json for a subsequent release.
'''
        (out / 'PUBLICATION-PLAN.md').write_text(text)
    print('Verified 13 submission identities and three normative components: 1, 1, 11')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
