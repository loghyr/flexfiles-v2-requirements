# Split status and provenance

The author requested this extraction on 2026-12-23. It uses the current
flexible file v2 layout source at commit c3bf1ac8c101, rather than the
older extracted draft files. SOURCE-MAP.json records source hashes,
section ownership, and editorial ownership rewrites. The parent remains
available for comparison.

## Document ownership

- Requirements: motivation, use cases, design rationale, implementation
  appendix, and full acknowledgments. Family references are informative
  so that this document can advance first.
- Layout: coupling and the trusted stateid v2 binding, addressing,
  layout XDR and lifecycle, striping, mirroring, PASSTHROUGH and
  REPLICATED, layout security, and layout-related registrations.
- Chunks: consistency model, chunk lifecycle, all 15 CHUNK and escrow
  operations, repair callback, errors, chunk data-file attribute,
  checksum and proof-profile registries, and their security rules.
- Encoding Framework: composition, registry policy and initial table,
  XOR parity, and Linux md RAID.
- Reed-Solomon and Mojette: their current encoding specifications.
- Trusted Stateids: the independently usable RFC 8435 extension, with
  operations 89, 90, and 91 unchanged.

The historical working-group concern appendices are retained in
DESIGN-NOTES.md outside the draft. They are author discussion notes,
not a claim of working-group consensus.

## Review and publication

Requirements goes first. Layout and Chunks are one coordinated review
group; Encoding Framework, Reed-Solomon, and Mojette are another.
Each document can use a different IESG telechat. Necessary normative
references currently connect all five Standards Track split drafts
into a single publication cluster. Separating that cluster requires
additional dependency work; references have not been demoted to hide it.

The proxy and delta-write companions still reference the parent draft.
Retargeting those references is follow-up work before submission of the
split family. The parent has not been retired or replaced on Datatracker.
Creating author GitHub repositories does not adopt or submit drafts.

## Validation

- All six drafts build as paginated text, HTML, and PDF.
- Each PDF has the same page count as its RFC text rendering.
- All 664 nonblank sentinel XDR lines are unchanged across the split.
- Source paragraph coverage is complete after recorded ownership
  rewrites, except four explicitly reshaped IANA paragraphs/tables.
- All 278 numbered rendered anchor locations agree with the section
  numbers used to construct cross-document references.
- Requirements has only published RFCs as normative references.
- Regenerating the extraction reproduces all six drafts and source maps.
- Independent migration review found no missing protocol prose. Its
  important findings about ownership, reference classification, and
  cross-draft XDR assembly were corrected and checked.

These checks validate extraction and document mechanics. They are not
an implementation interoperability result or a fresh full protocol review.

## Measured RFC pages

| Document | Pages |
| --- | ---: |
| Requirements and Rationale | 24 |
| Layout | 91 |
| Chunk Substrate and Operations | 188 |
| Encoding Framework and Registry | 17 |
| Reed-Solomon Vandermonde | 10 |
| Mojette Transform | 10 |
| Six extracted drafts | 340 |
| Trusted Stateids | 36 |
| Proxy Server | 76 |
| Delta Writes | 31 |
| Complete family | 483 |

These counts include front matter and references. Historical estimates
understated the current chunk and escrow material. The layout/chunk
review group is 279 pages; the encoding review group is 37 pages.

## Publication wording

The family uses "document", "specification", and "protocol" in place
of publication-facing references to a "draft". The original extraction
revision and hashes remain unchanged. The source maps record the
wording rules, and the family checker applies them when comparing
source paragraphs. Use --source-revision c3bf1ac8c101 to check the
recorded baseline after edits to the parent working document.

## Early consistency scope

Requirements, Layout, and Chunks state the RAID stripe consistency
goal and its distinction from POSIX application write ordering in
both the abstract and introduction. Motivation retains the longer
explanation of application coordination, locking, and shard agreement.
The retained parent source presents the same boundary early. These
changes move and summarize existing scope rather than change protocol
requirements. The extraction generator preserves this presentation.

## Removable implementation evidence

The benchmark observation in Motivation and its reference to
Implementation Status are contained in one editorial cref comment.
RFC production removes the complete comment, while removeInRFC
removes the appendix. The draft displays an explicit RFC Editor
instruction. The retained parent uses the same treatment. The
publication-cleanup check removes both the observation and reference
and retains the surrounding client-side encoding rationale.

## Local authority for v2 behavior

The Layout document defines the loose and tight coupling locking
models, including client OPEN/share enforcement, backend state
associations, and fencing of conflicting access. Its device
addressing and striping sections define the v2 behavior directly.
Chunks defines the PASSTHROUGH operation set and its NFSv3, NFSv4,
and NFSv4.2 distinctions without importing another layout model.

RFC 8435 references in v2 are informative background or v1
compatibility context. The standalone Trusted Stateids document
continues to cite RFC 8435 normatively for its independent v1 binding.
The base NFSv3 operation reference, RFC 1813, is explicit and
normative where PASSTHROUGH uses it. Formal document relationship
metadata is unchanged.

The independent reference-migration review found no important
remaining regression after client-state enforcement and older
PASSTHROUGH versions were made explicit. Wire declarations are
unchanged, source checks pass, and the extraction reproduces the
revised documents and their recorded rewrites.

## Dedicated control-purpose negotiation

Trusted Stateids defines EXCHGID4_FLAG_USE_PNFS_CONTROL at
0x00400000. V2 imports it for metadata-server control identities,
including escrow operations. Requests select the data-server role
and exclude metadata-server/non-pNFS role requests; dual-role
server replies remain permitted. Purpose and feature properties
are fixed for a confirmed clientid and all of its sessions, and
control and ordinary identities use distinct client owners/clientids.

Imported trusted-stateid operations also require their existing
feature bit. Escrow-only control does not thereby require trusted
client data grants or the trusted-stateid feature; escrow's own
issuer, scope, proof, epoch, and error-selection rules remain.
Missing control purpose produces PERM; escrow issuer/scope failures
retain ACCESS. No flag substitutes for authenticated issuer policy.

Only the new flag constant changes extracted XDR, in the control
protocol document. Existing values, structures, operation numbers,
errors, data grants, and their lifetime/withdrawal rules are unchanged.
The local allocation scan, complete RFC 7863 compilation, source
checks, family collision ledger, extraction reproduction, and scoped
independent review pass.
