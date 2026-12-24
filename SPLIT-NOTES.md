# Split status and provenance

The author requested this extraction on 2026-12-23. It uses the current
flexible file v2 layout source at commit c3bf1ac8c101, rather than the
older extracted draft files. SOURCE-MAP.json records source hashes,
section ownership, and editorial ownership rewrites. The original monolithic text remains available in Git history.
The working base retains its original document identity.

## Document ownership

- Requirements: motivation, use cases, design rationale, implementation
  appendix, and full acknowledgments. Family references are informative
  so that this document can advance first.
- Base (draft-haynes-nfsv4-flexfiles-v2): coupling and the trusted stateid v2 binding, addressing,
  layout XDR and lifecycle, striping, mirroring, layout security,
  and layout-related registrations.
- Chunks: consistency model, chunk lifecycle, all 15 CHUNK and escrow
  operations, repair callback, errors, chunk data-file attribute,
  checksum and proof-profile registries, and their security rules.
- Encoding Framework: generic encoding contracts, encoding comparison,
  registry policy, and the initial assignment table. Mixing encodings
  and the FFv2-specific profiles belong to Base; chunk segmentation
  belongs to Chunks.
- Reed-Solomon and Mojette: their current encoding specifications.
- PASSTHROUGH, REPLICATED, XOR Parity, and Linux md RAID: one
  encoding specification per document. The existing Mojette document
  continues to specify its paired systematic and non-systematic forms.
- Trusted Stateids: the independently usable RFC 8435 extension, with
  operations 89, 90, and 91 unchanged.

The historical working-group concern appendices are retained in
DESIGN-NOTES.md outside the draft. They are author discussion notes,
not a claim of working-group consensus.

## Review and publication

Requirements goes first. Base and Chunks are one coordinated review
group; Registry and the six encoding specifications are another.
The six planned tracks are Trusted Stateids, Requirements, encodings,
core, Proxy Server, and Delta Writes. Base and Chunks are the only
multi-document normative cycle. They may be considered on separate
IESG telechats and wait for coordinated RFC publication; their combined
page count does not imply a single telechat. No encoding specification depends on
a consuming protocol; core has no normative Proxy or Delta dependency.

The proxy and delta-write companion sources cite the owning split
specifications. The family link checker validates their recorded
owner anchors and section citations. The continuing base keeps its original name and revision history;
the monolithic text remains in source history. No replacement draft
identity is submitted for the base.
Creating author GitHub repositories does not adopt or submit drafts.

## Validation

- All ten drafts build as paginated text, HTML, and PDF.
- Each PDF has the same page count as its RFC text rendering.
- All 664 nonblank sentinel XDR lines are unchanged across the split.
- Source paragraph coverage is complete after recorded ownership
  rewrites, except four explicitly reshaped IANA paragraphs/tables.
- All 278 numbered rendered anchor locations agree with the section
  numbers used to construct cross-document references.
- Requirements has only published RFCs as normative references.
- Regenerating the extraction reproduces all ten drafts and source maps.
- Independent migration review found no missing protocol prose. Its
  important findings about ownership, reference classification, and
  cross-draft XDR assembly were corrected and checked.

These checks validate extraction and document mechanics. They are not
an implementation interoperability result or a fresh full protocol review.

## Measured RFC pages

| Document | Pages |
| --- | ---: |
| Requirements and Rationale | 24 |
| Continuing base | 90 |
| Chunk Substrate and Operations | 190 |
| Encoding Framework and Registry | 12 |
| Reed-Solomon Vandermonde | 10 |
| Mojette Transform | 10 |
| PASSTHROUGH | 5 |
| REPLICATED | 6 |
| XOR Parity | 7 |
| Linux md RAID | 7 |
| Ten extracted drafts | 361 |
| Trusted Stateids | 36 |
| Proxy Server | 76 |
| Delta Writes | 33 |
| Complete family | 506 |

These counts include front matter and references. Historical estimates
understated the current chunk and escrow material. The layout/chunk
review group is 281 pages; the encoding review group is 56 pages.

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

## Separate remaining encoding specifications

The PASSTHROUGH and REPLICATED definitions move from Layout to
individual encoding documents. XOR parity and Linux md RAID move
from Encoding Framework and Registry to individual documents.
The comparison of encodings moves from Layout into the framework.
The registry points to the owning specification for every initial
value. Values 1 through 7 and all XDR declarations are unchanged.

The extraction tool routes recorded editorial rewrites to the new
owners and recalculates cross-document section references. Layout
retains its normative NFSv3 reference. PASSTHROUGH imports the
ordinary NFS operation profile from Chunks without requiring CHUNK
operations, and its security text does not claim chunk integrity.

The ten-document extraction reproduces byte for byte, preserves all
source paragraphs after the recorded rewrites and four IANA reshapes,
and preserves all 664 nonblank sentinel XDR lines. All ten builds
and source checks pass, text/PDF pagination agrees, and all 278
numbered rendered anchors match the extraction's section map.
Independent migration review found no important remaining issue.

At completion of the encoding extraction, compared with the previous
six-document split, Layout decreased by
2 pages and Encoding Framework and Registry by 5 pages. Chunks gained
1 page of reference overhead. The four new documents totaled 24 pages;
the extracted family therefore increased from 340 to 358 pages.
Subsequent protocol corrections are reflected in the current table.


## Loose CHUNK authorization and recovery

CHUNK capability requires NFSv4.2 and support for the required
operations; it does not require tight coupling. The parent, Layout,
Chunks, and Requirements now distinguish capability from authorization.
The changes are normative corrections, recorded separately from
editorial extraction changes in tools/loose-chunks-rewrites.json and
SOURCE-MAP.json protocol_rewrites. The baseline revision and hashes
remain unchanged. The family checker applies both recorded stages.

Loose entries use configured synthetic credentials and anonymous
stateids, without fallback from failed trusted/backend authorization.
Private ownership records distinguish the data-server client
incarnation, stable authorization identity, and persistent file fence
generation. Writer tags are client-enforced names in this profile.
Tag reuse waits for settlement; anonymous-stateid equality grants no
private visibility or lifecycle authority.

A chunk-file fence replaces both synthetic credentials atomically,
retires the old file generation, drains admitted CHUNK operations,
and transfers held locks to durable unassigned issuer custody without
unlocking. The control clientid must be bound to the current unexpired
issuer epoch by authenticated CHUNK_ESCROW_TAKEOVER or renewal.
SETATTR rejects stale bindings and partial credential rotations before
side effects. Escrow enumeration and installation expose and name that
custody without requiring the trusted-stateid feature. Loose recovery
uses ADOPT; TAKEOVER is rejected for loose data contexts.

Delta Writes follows the same admission and ownership model. Recall,
lease expiry, and credential replacement do not imply rollback.
Recovery discovers unsettled generations through CHUNK_HEADER_READ,
fences/drains obsolete writers, and uses explicit custody and
settlement. Log disposal preserves information needed for coordinated
recovery. Delta transport protection inherits the base profile and is
recommended without an extension-specific mandatory profile.

All changed documents build with matching RFC text/PDF counts. The
ten-document extraction reproduces byte for byte, all 278 numbered
rendered anchors agree, and all 664 sentinel XDR lines remain unchanged.
No operation number, flag, field, or error value changes. SETATTR gains
an explicit allowed use of the existing stale-epoch error for this
chunk-file fence. These checks do not establish implementation
interoperability.


## Companion reference migration

Proxy Server and Delta Writes attribute terminology, operation
semantics, registries, encodings, and layout fields to their owning
split documents. Operations 89--91 cite Trusted Stateids directly,
not the imported operation summaries in Chunks. Raw external source
anchor names have been replaced by section-qualified citations.
The companion CROSS-REFERENCES.json files retain the stable owner
anchors used to derive those section numbers.

The proxy descriptions distinguish layout-control, migration-control,
and per-leg data authorization. NFSv3 carries no data stateid; loose
NFSv4 uses anonymous stateids; trusted entries carry independently
authorized per-identity grants. Registering or withdrawing a data grant
does not register or revoke the common layout-control stateid.
Prose identifiers match the current layout and encoding definitions.
No sentinel XDR or assigned value changes.

Run tools/check-family-links.py with the sibling repository root to
check the 13 active documents. Add --rendered to require matching HTML
section targets, and --work-suffix for isolated worktrees. The checker
also validates recorded owner anchors and rejects retained-parent
citations or raw external-anchor pseudo-citations. It does not fetch
external websites or assert that an individual draft was submitted.


The migration builds retain Proxy Server at 76 RFC pages and place
Delta Writes at 33 pages. All 13 active documents pass the rendered
family citation check (347 citations), and both companion XDR extracts
are unchanged. Independent source review found no important remaining
citation or associated stateid-prose migration issue.


## Submission continuity and publication groups

The author elected to retain draft-haynes-nfsv4-flexfiles-v2 as the
reduced base and continue its existing revision sequence. The release
set contains Base-10, Proxy-05, Delta-01, and ten new -00 documents.
The separately named layout extraction candidate is retired and
preserved as an archive, outside the active submission set.

Generic encoding contracts and registration policies are Registry-owned.
Encoding definitions contain their transformations, canonical bytes,
reconstruction conditions, and vectors. FFv2 profiles, error handling,
and parameter carriage remain core-owned. Proxy-mediated layout shape
and transition commit rules now reside in Proxy Server. The independent
encoding migration is recorded in ENCODING-TRACK-MAP.json, with companion
citation updates in COMPANION-SOURCE-MAP.json.

The computed normative graph has twelve components: Base and Chunks
form one two-document component; the other eleven documents are
singletons. These components are not assigned RFC Editor cluster
numbers. Six planned tracks organize review without manufacturing
normative cycles. PUBLICATION-PLAN.json records every edge and
PUBLICATION-PLAN.md explains the publication ordering.


The Mojette chunk-sizing binding also corrects a pre-existing mismatch:
CHUNK_READ offsets are chunk indices, not byte offsets. Ordinary
short-read/EOF behavior applies at a projection's end; reading beyond
that end alone does not establish payload loss. This is recorded as a
protocol correction in the migration ledger. Encoding mathematics,
canonical shard bytes, vectors, and all wire assignments are unchanged.

The numbered builds use the versions frozen in tools/family-versions.json.
All family references identify those revisions and canonical Datatracker
URLs, which become available after author submission. This build does
not upload drafts or create publication tags. All original wire
assignments and extracted XDR are retained. Earlier monolithic content
is available through commit c3bf1ac8c101 and the published draft history.
