# Requirements and Rationale for the Flexible File Version 2 Layout Type

Working source for the individual Internet-Draft `draft-haynes-nfsv4-flexfiles-v2-requirements`.
This is an author repository; it is not a working-group adoption or
a Datatracker submission.

This document records the requirements, motivation, use cases, and design rationale for the Flexible File Version 2 Layout Type family.

## Build

```sh
make                  # paginated text and HTML
make pdf              # PDF using the same RFC pagination
make check-source     # draft structure and reference checks
make xdr              # extract this document's XDR declarations
```

The build uses [i-d-template](https://github.com/martinthomson/i-d-template).
See its [setup instructions](https://github.com/martinthomson/i-d-template/blob/main/doc/SETUP.md)
for dependencies. CI checks the source and saves rendered artifacts.
It does not submit a draft or publish a website.

## Family and review sequence

Requirements and Rationale goes first. Base and Chunks form one
coordinated review group; Registry and the six encoding specifications
form another. Trusted Stateids, Requirements, the encoding track,
core, Proxy Server, and Delta Writes are six planned tracks. Normative
references determine publication holds; the core can publish before
the optional Proxy and Delta extensions.

- [Requirements and Rationale for the Flexible File Version 2 Layout Type](https://github.com/loghyr/flexfiles-v2-requirements)
- [The Flexible File Version 2 Layout Type](https://github.com/ietf-wg-nfsv4/flexfiles-v2)
- [Chunk Substrate and Operations for the Flexible File Version 2 Layout Type](https://github.com/loghyr/flexfiles-v2-chunks)
- [Encoding Framework and Registry](https://github.com/loghyr/flexfiles-v2-encoding-registry)
- [Reed-Solomon Vandermonde Encoding](https://github.com/loghyr/flexfiles-v2-rs-vandermonde)
- [Mojette Transform Encodings](https://github.com/loghyr/flexfiles-v2-mojette)
- [PASSTHROUGH Encoding](https://github.com/loghyr/flexfiles-v2-passthrough)
- [REPLICATED Encoding](https://github.com/loghyr/flexfiles-v2-replicated)
- [XOR Parity Encoding](https://github.com/loghyr/flexfiles-v2-xor-parity)
- [Linux md RAID Encoding](https://github.com/loghyr/flexfiles-v2-linux-md-raid)
- [pNFS Trusted Stateid Control Protocol](https://github.com/loghyr/trusted-stateids)

The existing [proxy](https://github.com/ietf-wg-nfsv4/flexfiles-v2-proxy-server)
and [delta-write](https://github.com/ietf-wg-nfsv4/flexfiles-v2-delta-writes)
companions remain separate. Their source citations now identify the
owning split specifications. Submission and publication are separate
steps.

## Provenance

Extracted from the flexible file v2 layout source at commit
`c3bf1ac8c101` on 2026-12-23. `SOURCE-MAP.json` records source
section ownership and hashes. The historical split supplied the
boundaries; the extracted protocol text comes from the current source.
Operation numbers, error values, flags, and wire declarations are
preserved. See [STYLE.md](STYLE.md) and [CONTRIBUTING.md](CONTRIBUTING.md).

## Extraction validation

With the ten split repositories and Proxy Server checked out as
siblings, compare them
with the recorded parent source:

```sh
python3 tools/check-family.py .. \
  --source ../flexfiles-v2/draft-haynes-nfsv4-flexfiles-v2.md \
  --source-revision c3bf1ac8c101
```

This checks source paragraph coverage, unchanged XDR, independent
requirements references, and matching text/PDF page counts.
Four IANA paragraphs or tables are reshaped to distribute registrations.
The archived concern notes in DESIGN-NOTES.md retain author discussion
material outside the proposed drafts.

`tools/split-family.py SOURCE.md DESTINATION_ROOT
--source-revision c3bf1ac8c101` reproduces the
extraction into ten sibling directories. It requires PyYAML and
replaces the generated draft and source-map files; it is not a build
step. Then run `python3 tools/sync-companions.py ..` to move the Proxy
binding and refresh stable companion section citations. Both commands
accept `--work-suffix` for isolated worktrees. The companion input
commits are pinned in that tool so regeneration is repeatable.

The source revision pins the original extraction baseline even after
the parent working document changes. Publication-wording rules are
recorded in each source map and in tools/publication-wording.json.

Normative protocol corrections are recorded separately from extraction
wording in `tools/loose-chunks-rewrites.json` and the source maps'
`protocol_rewrites` entries. Regeneration and coverage checks apply
those changes after the recorded editorial rewrites. Corrections to
relocated encoding bindings are recorded in
`tools/encoding-binding-corrections.json` and the source maps'
`binding_protocol_rewrites`, applied after the ownership migration.
Implementation-experience clarifications are recorded in
`tools/implementation-clarifications.json` and replayed as
`implementation_rewrites` in the affected document's source map.

Check cross-document citations, companion owner-anchor records, and
rendered section targets across the split family and companions:

```sh
python3 tools/check-family-links.py .. --rendered
```

This check requires PyYAML and sibling Trusted Stateids, Proxy Server,
and Delta Writes repositories in addition to the ten split documents.


## Submission and publication identity

The base remains draft-haynes-nfsv4-flexfiles-v2 and continues its
revision history; the separate layout-named candidate is retired.
The six planned tracks are Trusted Stateids; Requirements; Registry
and six encoding specifications; Base and Chunks; Proxy Server; and
Delta Writes. The encoding track is independent of the consuming
protocols. Proxy and Delta depend on the core, without a dependency
from core to either extension. Base and Chunks form the only
multi-document normative cycle. Exact edges and submission versions
are recorded in the Requirements repository's PUBLICATION-PLAN.md
and PUBLICATION-PLAN.json.


## Numbered submission set

The base keeps its historical name and revision sequence. The frozen
versions and graph are in PUBLICATION-PLAN.md and PUBLICATION-PLAN.json.
Before running make next across the active repositories, update and
check tools/family-versions.json:

```sh
python3 tools/publication-plan.py .. --check-next --write
```

The monolithic extraction baseline remains c3bf1ac8c101. The generator
and coverage checker default to that revision because the current base
source now contains only the continuing layout core.
