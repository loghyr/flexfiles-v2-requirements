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
    base = 'draft-haynes-nfsv4-flexfiles-v2'
    chunks = base + '-chunks'
    proxy = base + '-proxy-server'
    delta = base + '-delta-writes'
    math = set(docs) - {trusted, requirements, base, chunks, proxy, delta}
    groups = {'trusted-stateids': [trusted], 'requirements': [requirements],
              'encodings': sorted(math), 'core': [base, chunks],
              'proxy-server': [proxy], 'delta-writes': [delta]}
    group_for = {stem: group for group, members in groups.items() for stem in members}
    for component in components:
        if len({group_for[stem] for stem in component}) != 1:
            errors.append('Normative cycle crosses planned tracks: ' + ', '.join(component))
    if frozenset([base, chunks]) not in {frozenset(group) for group in components}:
        errors.append('Base and Chunks must be the core normative component')
    if graph[trusted] or graph[requirements]:
        errors.append('Trusted Stateids and Requirements must have no family normative dependencies')
    for stem in math:
        if set(graph[stem]) - math:
            errors.append(stem + ': encoding specification depends on a consuming protocol')
    for stem in (base, chunks):
        if {proxy, delta} & set(graph[stem]):
            errors.append(stem + ': core depends on an optional extension')
    if errors:
        print('\n'.join(errors))
        return 1
    plan = {'date': release['date'], 'documents': docs, 'normative_components': components,
            'groups': groups}
    if args.write:
        out = args.root / ('flexfiles-v2-requirements' + args.work_suffix)
        (out / 'PUBLICATION-PLAN.json').write_text(json.dumps(plan, indent=2) + '\n')
        text = '''# Publication and submission plan

The base remains draft-haynes-nfsv4-flexfiles-v2 and continues at -10.
The separate layout-named extraction candidate is retired. The earlier
monolithic text is preserved in source history at c3bf1ac8c101.

## Planned publication tracks

1. Trusted Stateids: independent, with published RFC dependencies only.
2. Requirements and Rationale: independent; family citations are informative.
3. Encoding Framework and Registry plus six encoding documents:
   independent of the consuming protocols. Requirements is informative.
4. Base FFv2 and Chunks: one two-document normative component. It
   consumes Trusted Stateids and the encoding specifications.
5. Proxy Server: depends on core; core does not depend on Proxy Server.
6. Delta Writes: depends on core; core does not depend on Delta Writes.

These are six author-planned tracks, not assigned RFC Editor cluster
numbers or six required simultaneous publication sets. The JSON records
the actual normative edges and strongly connected components. Registry
and the algorithms do not acquire artificial normative cycles merely
to keep them in one track. Initial assignment-table citations are
informative; encoding specifications depend on Registry and on other
encoding definitions only where their construction requires them.

```mermaid
flowchart LR
  R[Requirements]
  C[Base and Chunks] --> T[Trusted Stateids]
  C --> E[Registry and encoding specifications]
  P[Proxy Server] --> C
  D[Delta Writes] --> C
  P --> T
  D --> T
  P --> E
  D --> E
```

Review staging retains the separate Requirements review, followed by
Base and Chunks, Registry and the encoding specifications, and the
Proxy/Delta companions. Base and Chunks can be considered on separate
IESG telechats; their circular references require coordinated RFC
publication, not approval on the same telechat. Their combined page
count is not a mandatory single-telechat review load.

One-way normative references can hold a dependent
document until its prerequisite publishes; they do not force the
prerequisite to wait for the dependent. Requirements may be reviewed
first without forcing an otherwise independent document to wait for it.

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
    print('Verified 13 submission identities, six planned tracks, and ' + str(len(components)) +
          ' normative components: ' + ', '.join(str(len(group)) for group in components))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
