# Publication and submission plan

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
| draft-haynes-nfsv4-trusted-stateids | 00 | 36 |
| draft-haynes-nfsv4-flexfiles-v2 | 10 | 97 |
| draft-haynes-nfsv4-flexfiles-v2-requirements | 00 | 24 |
| draft-haynes-nfsv4-flexfiles-v2-chunks | 00 | 192 |
| draft-haynes-nfsv4-flexfiles-v2-encoding-registry | 00 | 8 |
| draft-haynes-nfsv4-flexfiles-v2-rs-vandermonde | 00 | 10 |
| draft-haynes-nfsv4-flexfiles-v2-mojette | 00 | 10 |
| draft-haynes-nfsv4-flexfiles-v2-passthrough | 00 | 4 |
| draft-haynes-nfsv4-flexfiles-v2-replicated | 00 | 4 |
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
