# Publication and submission plan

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
| draft-haynes-nfsv4-trusted-stateids | 00 | 36 |
| draft-haynes-nfsv4-flexfiles-v2 | 10 | 90 |
| draft-haynes-nfsv4-flexfiles-v2-requirements | 00 | 24 |
| draft-haynes-nfsv4-flexfiles-v2-chunks | 00 | 190 |
| draft-haynes-nfsv4-flexfiles-v2-encoding-registry | 00 | 12 |
| draft-haynes-nfsv4-flexfiles-v2-rs-vandermonde | 00 | 10 |
| draft-haynes-nfsv4-flexfiles-v2-mojette | 00 | 10 |
| draft-haynes-nfsv4-flexfiles-v2-passthrough | 00 | 5 |
| draft-haynes-nfsv4-flexfiles-v2-replicated | 00 | 6 |
| draft-haynes-nfsv4-flexfiles-v2-xor-parity | 00 | 7 |
| draft-haynes-nfsv4-flexfiles-v2-linux-md-raid | 00 | 7 |
| draft-haynes-nfsv4-flexfiles-v2-proxy-server | 05 | 76 |
| draft-haynes-nfsv4-flexfiles-v2-delta-writes | 01 | 33 |

All family bibliography entries identify the matching submission
revision and canonical Datatracker URL. New revision URLs become
available after the author submits the files. No tag, upload, or
submission is performed by the build or by this plan generator.

The submission manifest records the final source commits and hashes
of the generated XML, text, and PDF files. Regenerate this plan with
tools/publication-plan.py and check --check-next before preparing a
new set. Update tools/family-versions.json for a subsequent release.
