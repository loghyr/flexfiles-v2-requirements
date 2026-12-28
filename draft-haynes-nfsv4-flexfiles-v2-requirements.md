---
title: Requirements and Rationale for the Flexible File Version 2 Layout Type
abbrev: Flexible File v2 Requirements
docname: draft-haynes-nfsv4-flexfiles-v2-requirements-latest
category: info
date: {DATE}
consensus: false
ipr: trust200902
area: Web and Internet Transport
workgroup: Network File System Version 4
keyword: Internet-Draft
stand_alone: true
pi:
- toc
- sortrefs
- symrefs
- docmapping
- comments
venue:
  group: Network File System Version 4
  type: Working Group
  mail: nfsv4@ietf.org
  arch: https://mailarchive.ietf.org/arch/browse/nfsv4/
  github: loghyr/flexfiles-v2-requirements
author:
- ins: T. Haynes
  name: Thomas Haynes
  email: loghyr@gmail.com
  org: Hammerspace
normative:
  RFC8881: null
informative:
  I-D.haynes-nfsv4-flexfiles-v2:
    title: Parallel NFS (pNFS) Flexible File Layout Version 2
    author:
    - ins: T. Haynes
      name: Thomas Haynes
    seriesinfo:
      Internet-Draft: draft-haynes-nfsv4-flexfiles-v2-10
    date: '2026-12-24'
    target: https://datatracker.ietf.org/doc/html/draft-haynes-nfsv4-flexfiles-v2-10
    display: BASE
  I-D.haynes-nfsv4-flexfiles-v2-chunks:
    title: Chunk Substrate and Operations for the Flexible File Version 2 Layout
      Type
    author:
    - ins: T. Haynes
      name: Thomas Haynes
    seriesinfo:
      Internet-Draft: draft-haynes-nfsv4-flexfiles-v2-chunks-00
    date: '2026-12-24'
    target: https://datatracker.ietf.org/doc/html/draft-haynes-nfsv4-flexfiles-v2-chunks-00
    display: CHUNKS
  I-D.haynes-nfsv4-flexfiles-v2-delta-writes:
    title: Delta-Write Extension for the Flexible File Version 2 Layout Type
    author:
    - ins: T. Haynes
      name: Thomas Haynes
    seriesinfo:
      Internet-Draft: draft-haynes-nfsv4-flexfiles-v2-delta-writes-01
    date: '2026-12-24'
    target: https://datatracker.ietf.org/doc/html/draft-haynes-nfsv4-flexfiles-v2-delta-writes-01
  I-D.haynes-nfsv4-flexfiles-v2-linux-md-raid:
    title: Linux md RAID Encoding
    author:
    - ins: T. Haynes
      name: Thomas Haynes
    seriesinfo:
      Internet-Draft: draft-haynes-nfsv4-flexfiles-v2-linux-md-raid-00
    date: '2026-12-24'
    target: https://datatracker.ietf.org/doc/html/draft-haynes-nfsv4-flexfiles-v2-linux-md-raid-00
    display: LINUX-MD
  I-D.haynes-nfsv4-flexfiles-v2-mojette:
    title: Mojette Transform Encodings
    author:
    - ins: T. Haynes
      name: Thomas Haynes
    seriesinfo:
      Internet-Draft: draft-haynes-nfsv4-flexfiles-v2-mojette-00
    date: '2026-12-24'
    target: https://datatracker.ietf.org/doc/html/draft-haynes-nfsv4-flexfiles-v2-mojette-00
    display: MOJETTE
  LINUX-RAID6:
    title: Linux kernel software RAID (md/raid6) -- lib/raid6
    author:
    - name: H. P. Anvin
    - org: Linux kernel contributors
    target: https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/tree/lib/raid6
    date: false
  RFC7942: null
  RFC8435: null
submissiontype: IETF

--- abstract

This document records the requirements, motivation, use cases, and design rationale for the Flexible File Version 2 Layout Type family.
It is part of a family of specifications extending Parallel NFS
(pNFS), which separates metadata management from data access.

The consistency goal of the flexible file v2 layout is RAID
consistency across the shards that make up an encoded stripe, not
POSIX write ordering across arbitrary application writes.

--- note_Note_to_Readers

This is an individual submission and does not reflect Working Group
consensus. Source and discussion information appear above.

--- middle

# Introduction

Parallel NFS (pNFS) separates file metadata management from data
access on storage devices. This document records the requirements, motivation, use cases, and design rationale for the Flexible File Version 2 Layout Type family.

The consistency goal of the flexible file v2 layout is RAID
consistency across the shards that make up an encoded stripe, not
POSIX write ordering across arbitrary application writes.

This Informational document explains the design requirements.
Protocol definitions and their implementation requirements are
specified in the companion Standards Track documents. References
to those documents describe the design and do not gate publication
of this requirements document.

# Requirements Language

{::boilerplate bcp14-tagged}

# Definitions

metadata server:
:  The server that manages file metadata and issues layouts.

data server:
:  A storage device that accepts the data operations named by a layout.

layout:
:  The information a client uses to locate and access file data
   directly on storage devices.

stripe:
:  A group of data and redundancy shards produced by one encoding.
   An erasure-coded stripe contains k data shards and m parity
   shards.

chunk:
:  The protocol unit carrying data together with consistency and
   integrity metadata.

#  Motivation {#sec-motivation}

Workloads that need both the throughput of parallel pNFS
data servers and the durability of erasure coding have
driven the work in this document.  The deployments span
scientific-instrumentation pipelines that produce
petabytes of detector data per year, training-checkpoint
files written hot from machine-learning jobs, archive
workloads in which a single file may hold the only copy of
an experiment's result, and ordinary production
filesystems where read patterns evolve across a file's
lifetime.  These deployments are documented in detail in
{{sec-use-cases}}; the protocol shape that follows is the
result of looking at them and asking what a pNFS layout
type would have to provide.

The first thing the deployments share is that erasure
coding moves work off the data servers that are already
the bottleneck in the write-heavy parallel case.
Server-side erasure coding makes each data server compute
its share of the parity transform on every write,
multiplying the per-write CPU cost by (k + m) across the
storage tier and serializing on the data server's limited
compute.  Client-side erasure coding shifts that compute
to the writers, which scale horizontally with the
workload, and lets the data servers stay close to their
strength -- storing and serving bytes.  Flexible file v1
layout ({{RFC8435}}) already chose client-side compute by
placing replication at the writer; this specification extends that
choice to client-side erasure coding.

<cref anchor="cref-implementation-evidence">
RFC Editor: Remove this implementation evidence before publication,
together with the Implementation Status section.
Benchmark
measurements summarized in <xref target="sec-implementation-status"/>
confirm that the resulting overhead is competitive with
server-side encoding on realistic workloads and that the
encoding compute scales with the writer population rather
than with the data-server count.
</cref>

Client-side erasure coding has a corollary that protocol
designers cannot avoid: when a client fans a stripe out
across multiple data servers and fails mid-write, no
single data server has whole-transaction visibility.  The
state left behind on each data server is a partial
fragment of a write that may or may not have completed
elsewhere.  A server-side coordinator that holds the whole
stripe -- the flexible file v1 case -- can resilver from a
surviving copy without any client involvement.  In the v2
case there is no such coordinator, and the on-wire
protocol specifies how the partial state is reconciled.
This is the load-bearing constraint that shapes the rest
of the design.

A natural-looking answer is to add a distributed-consensus
protocol between the data servers and have them agree on
which write committed.  That answer is rejected here.
Distributed consensus is operationally expensive,
introduces a synchronization cost on every write, and
makes the data servers themselves stateful peers in a way
that closes off the simpler implementations the protocol
is designed to accommodate.  Instead, this protocol uses two
narrowly-scoped primitives that together provide just
enough on-wire reconciliation: the chunk_guard4
compare-and-swap (CAS) and the CB_CHUNK_REPAIR callback.

Every CHUNK_WRITE carries a cohort header (a 64-bit
writer-chosen chunk_cohort_id4 plus the writer's 32-bit
layout-granted client id) once for the batch, and the
data server performs a per-chunk compare-and-swap against
its own chunk_guard4 (a 32-bit per-chunk generation
counter plus the last writer's client id) when the client
sets cwa_guard on receipt.  If two writers race for the
same chunk, exactly one wins on each data server, the
loser receives NFS4ERR_CHUNK_GUARDED for that chunk, and
the chunks the loser intended to write are left
unchanged.  No data server needs to consult its peers;
the CAS is local.  The cost on the metadata server is
bounded by the 12-byte cohort header per CHUNK_WRITE
plus a 32-bit per-layout client identifier
({{Section 10.2 of I-D.haynes-nfsv4-flexfiles-v2-chunks}}, {{Section 6.9 of I-D.haynes-nfsv4-flexfiles-v2}}).
Independent collisions on different chunks resolve
independently; there is no file-wide lock and no global
ordering across writes.

When the per-chunk CAS detects that a stripe ended up
non-atomic -- some shards under writer A's guard, others
under writer B's, or a writer crashed mid-fan-out -- the
metadata server selects a repair actor via
CB_CHUNK_REPAIR, and that actor
drives the repair: it acquires CHUNK_LOCK on the affected
range, reads the surviving shards, decodes through the
erasure transform, writes the reconstructed shards via
CHUNK_WRITE_REPAIR, and clears the errored state via
CHUNK_REPAIRED.  The repair actor may be a client, a data
server with the required client and repair capabilities, or a proxy server;
exactly one holds the chunk-range lock per repair episode
so the data servers still do not coordinate among themselves.
The repair-actor selection rule is given in
{{Section 4.4 of I-D.haynes-nfsv4-flexfiles-v2-chunks}}.

These two primitives -- the per-chunk CAS and the
callback-driven repair -- replace what would otherwise
require a distributed-consensus protocol.  The CAS handles
the common case at local cost, where independent writers
racing for different chunks resolve independently and
concurrent writers on the same chunk get a clean win/loss
decision.  CB_CHUNK_REPAIR handles the rare case of
partial-failure non-atomicity with a single coordinator
selected per repair episode.  The cost model is asymmetric
on purpose: the hot path pays for an 8-byte header and a
local CAS; the cold path pays for a selected actor and a
small number of round-trips.

The CHUNK operation set in the protocol family is the minimum
sufficient to drive the chunk state machine
({{Section 6.6 of I-D.haynes-nfsv4-flexfiles-v2-chunks}}) plus the repair flow
above.  CHUNK_WRITE places PENDING content; CHUNK_FINALIZE
signals that the writer is done with a generation;
CHUNK_COMMIT promotes that generation to durable, globally
visible state; CHUNK_READ retrieves it; CHUNK_HEADER_READ
provides the fast probe that lets repair coordinators and
recovering writers inspect chunk metadata without reading
payloads.  CHUNK_LOCK, CHUNK_UNLOCK, CHUNK_ERROR,
CHUNK_REPAIRED, CHUNK_WRITE_REPAIR, and CHUNK_ROLLBACK
together drive the repair flow.  Each operation does one
well-scoped job; the complexity is in the state machine
the operations drive, not in the operation set itself.
Each of these primitives closes a specific gap in the
lifecycle or the repair path.  The detailed treatment of
the operation set is in {{Section 11 of I-D.haynes-nfsv4-flexfiles-v2-chunks}}.

The same design discipline shapes the rest of the
specification.  The protocol describes wire format and
server obligations; it does not pin a data-server
backend, a control protocol between metadata server and
data server, a checksum algorithm, or a file-attribute
representation on the data server.  Different
implementations resolve these choices differently and
remain conformant.  TRUST_STATEID
({{Section 4.4 of I-D.haynes-nfsv4-flexfiles-v2}}) is one such control
protocol used by the layout binding; storage devices with
their own established control protocols are conformant
without implementing it.  The tagged checksum4
({{Section 10.7 of I-D.haynes-nfsv4-flexfiles-v2-chunks}}) lets the metadata server pick any
registered checksum algorithm per file.  The
authorization-outcome parity rule
({{Section 4.3 of I-D.haynes-nfsv4-flexfiles-v2}}) lets data servers that do not
expose a POSIX file namespace satisfy the tight coupling
requirements without materializing POSIX uid/gid bits.

A protocol-level consequence of placing erasure coding at
the client is that the layout is able to describe a
file's storage shape over its full lifetime -- including
the transition windows when the file is being assimilated
from a non-erasure-coded source, re-encoded from one
encoding to another, or recovered from a correlated encoding
failure through a mirror under a different encoding.
This protocol allows a single file's layout to contain
mirrors under different encodings.  The
heterogeneous-mirror capability is not a steady-state
expectation; most files have one encoding most of the
time.  It is the protocol shape that lets transitions
happen while the file remains readable.  The deployment
cases that drive the allowance are catalogued in
{{sec-use-cases}}.

The protocol does not make overlapping application writes from
different clients atomic. File locking ({{Section 12 of RFC8881}})
and application-level coordination provide that ordering. Readers
and repair actors identify a write through the cohort pair in
each returned chunk_owner4 and select compatible shard generations;
a chunk_guard4 is CAS state, not the returned payload's transaction
identity. The chunk protocol defines these identities and the
per-chunk consistency boundary in {{Section 10.3 of I-D.haynes-nfsv4-flexfiles-v2-chunks}} and
{{Section 6.8 of I-D.haynes-nfsv4-flexfiles-v2-chunks}}. This does not provide atomic
visibility across arbitrary application writes.

#  Use Cases {#sec-use-cases}

Deployments that use an XOR-based erasure encoding and
expect frequent small edits from this workload class MAY
additionally use the delta-write protocol defined in
{{I-D.haynes-nfsv4-flexfiles-v2-delta-writes}}, which lets
the client forward per-projection XOR deltas directly to
each data server, avoiding client-side read-modify-write of
the full stripe on the small-edit path.


The protocol is designed around three workload classes.  The
labels below reflect the relative frequency of each class in
installations that choose flexible file v2 layout for its combination of
integrity and performance; individual deployments may diverge.

Single writer, multiple readers (the common case):
:  A file written by one client and subsequently read by many.
   Examples include artifacts deposited by batch jobs, container
   images, and media files.  The protocol is optimized for this
   case; see {{Section 6.12 of I-D.haynes-nfsv4-flexfiles-v2-chunks}}.

Multiple writers without sustained contention (occasional):
:  Files with multiple concurrent writers where races on the same
   chunk are rare.  Examples include shared-directory append-only
   logs and distributed builds.  The chunk_guard4 CAS primitive and
   per-chunk locking cover this case without penalizing the common
   single writer path.

Multiple writers, disjoint regions (rare):
:  High-performance computing (HPC) checkpoint workloads, in which
   many ranks write disjoint regions of the same file in lockstep.
   The protocol relies on block alignment to keep per-chunk
   contention rare despite overall high writer count.  Contention
   that does occur is resolved via the deterministic tiebreaker
   rule defined in {{Section 10.2 of I-D.haynes-nfsv4-flexfiles-v2-chunks}}.  Deployments that use an
   XOR-based erasure encoding (see {{Section 3 of I-D.haynes-nfsv4-flexfiles-v2-mojette}}) and
   expect frequent small edits from this workload class MAY use the
   optional delta-write protocol defined in
   {{I-D.haynes-nfsv4-flexfiles-v2-delta-writes}}, which lets the
   client forward per-projection XOR deltas directly to each data
   server, avoiding client-side read-modify-write of the full
   stripe on the small-edit path.

Scale targets include multi-thousand-client deployments (on the
order of tens of thousands of concurrent clients for HPC
checkpointing), parallel-filesystem replacements, and multi-rack
shared-storage clusters.  The repair protocol (see
{{Section 4.4 of I-D.haynes-nfsv4-flexfiles-v2-chunks}}) is designed to let such deployments
tolerate data-server failures and concurrent writer races without
blocking the critical path for the first two workload classes.

# Security Considerations

This document records requirements and rationale and defines no
new wire protocol or authorization mechanism. Security requirements
are implemented by the layout, chunk, and trusted stateid protocols
described in the companion specifications.

# IANA Considerations

This document requests no IANA actions.

--- back

# Implementation Status {#sec-implementation-status}
{:numbered="false" removeInRFC="true"}

This section records prototype work predating the trusted control
migration from commit a3dbc868a867. It does not establish support
for the new feature negotiation, unavailable-position flag, or
independent per-identity grant semantics. No interoperability claim
for those changes is made here.

This appendix records the implementation status of this
specification at the time of writing.  The purpose, per
{{RFC7942}}, is to help reviewers evaluate the protocol
against running code and to document which parts have
been validated end-to-end versus specified on paper.
This appendix is reviewer-aid material and is removed
from the final RFC.

##  reffs (metadata server, data server, and ec_demo client)
{:numbered="false"}

Organization:
:  Independent / open source.

License:
:  AGPL-3.0-or-later.

Source:
:  <https://github.com/loghyr/reffs>.

Implementation:
:  `reffs` is an NFSv4.2 server written in C that acts as both a
   metadata server and a data server in a flexible file v2 layout
   deployment.  A separate binary implements the proxy server role
   defined in the proxy server document.  `ec_demo` is a client-side
   library with a demonstration driver that
   exercises the flexible file v2 layout data path over NFSv4.2.

Coverage:

- CHUNK_WRITE, CHUNK_READ, CHUNK_FINALIZE, and CHUNK_COMMIT (the
  happy-path data-plane operations) are implemented end-to-end
  and have been exercised against multiple encoding families.

- CHUNK_WRITE_REPAIR and CHUNK_REPAIRED (client-driven single-shard
  reconstruction with server-side layout-flag clearing)
  are implemented end-to-end and have been exercised across four
  file sizes, two encoding families, and one- and two-shard-loss
  patterns; end-to-end integrity verification passes on
  substantially all measured cells.

- The chunk_guard4 CAS primitive, including the conflict-detection
  and deterministic-tiebreaker rules in {{Section 10.2 of I-D.haynes-nfsv4-flexfiles-v2-chunks}}, is
  implemented on both the client and the data server.

- Per-chunk checksum integrity checking (see
  {{Section 15.1 of I-D.haynes-nfsv4-flexfiles-v2-chunks}}) is implemented end-to-end.

- Per-inode persistent storage of chunk state (PENDING /
  FINALIZED / COMMITTED) is implemented using write-temp /
  fdatasync / rename for crash safety.

- Encoders for FFV2_ENCODING_REPLICATED, FFV2_ENCODING_PASSTHROUGH,
  FFV2_ENCODING_XOR_PARITY, FFV2_ENCODING_LINUX_MD_RAID,
  FFV2_ENCODING_RS_VANDERMONDE, FFV2_ENCODING_MOJETTE_SYSTEMATIC,
  and FFV2_ENCODING_MOJETTE_NON_SYSTEMATIC are all implemented
  and cross-verified against the wire-compatibility relationships
  described in the encoding companion specifications.

- The tight coupling control protocol (TRUST_STATEID,
  REVOKE_STATEID, BULK_REVOKE_STATEID) is specified but not
  yet implemented.  Data servers currently advertise
  `ffv2dv_coupling = FFV2_COUPLING_SYNTHETIC_UIDS`, and
  synthetic
  AUTH_SYS credentials with fencing are used for access
  control.

- The proxy server mediated repair callback CB_PROXY_REPAIR is
  specified but not yet implemented.  Single-shard repair is
  currently client-driven via `ec_demo`.

Level of maturity:
:  Research-quality prototype.  The implementation demonstrates
   the protocol and has produced the benchmark data summarized
   below.  It is not production-ready.

Contact:
:  loghyr@gmail.com.

Last update:
:  August 2026.

##  Linux kernel flexible file v2 client
{:numbered="false"}

Organization:
:  Independent / open source.  Out-of-tree kernel module built
   against a mainline Linux release candidate.

License:
:  GPL-2.0.

Source:
:  Topic branch tracked against a mainline Linux release
   candidate; contact the author for the current tree pointer.

Implementation:
:  A native pNFS layout driver at `fs/nfs/flexfilesv2/`
   implementing the flexible file v2 layout for the Linux
   NFS client.  Layout registration, XDR decode of
   `ffv2_layout4`, device-info discovery, striped and mirrored
   read and write, and the CHUNK operation wire path are implemented as
   a peer layout driver alongside the existing flexible file v1
   driver.

Coverage:

- CHUNK_WRITE, CHUNK_READ, CHUNK_FINALIZE, and CHUNK_COMMIT are
  implemented end-to-end and wire-verified against the `reffs`
  metadata server + data server on a 64-bit ARM Linux host at
  the 7.2-rc series.

- Per-chunk checksum integrity, chunk_guard4 CAS,
  writeback-chain sequencing (CHUNK_WRITE -> CHUNK_FINALIZE ->
  CHUNK_COMMIT), and DENSE per-shard offset canonicalization
  are implemented.

- Encoders for FFV2_ENCODING_REPLICATED, FFV2_ENCODING_XOR_PARITY,
  FFV2_ENCODING_LINUX_MD_RAID, and FFV2_ENCODING_RS_VANDERMONDE
  are present.  FFV2_ENCODING_MOJETTE_SYSTEMATIC is scaffolded
  (returns -EOPNOTSUPP; native kernel implementation deferred).

- NFSv3 and NFSv4.2 data-server dispatch are both implemented.

- NFS4ERR_DELAY retry-with-backoff for concurrent writer
  contention on CHUNK_WRITE is not yet implemented; multi-writer
  workloads fall back to routing writes through the metadata
  server.

- Client-side single-shard repair write-back is not yet
  implemented in the kernel client.  Reconstruction is
  available via `ec_demo` against the same metadata server.

Level of maturity:
:  Developer preview.  Wire-verified on the CHUNK operation happy path
   against the `reffs` server.

Contact:
:  loghyr@gmail.com.

Last update:
:  August 2026.

##  Interoperability and Benchmarks
{:numbered="false"}

Two independent implementations of the client role now exist
(the `ec_demo` userspace library and the Linux kernel layout
driver above), and wire-compatibility between them on the
CHUNK operation data path has been demonstrated against the `reffs`
metadata server.  In addition, the Mojette encoders in this
document have been cross-verified against an independent
Mojette implementation with byte-identical output for
FFV2_ENCODING_MOJETTE_SYSTEMATIC and
FFV2_ENCODING_MOJETTE_NON_SYSTEMATIC.

The benchmark suite is now organized to distinguish two costs
that were previously conflated in a single-host Docker
measurement:

Algorithm cost:

: the CPU + memory-bandwidth cost of
  encoding and decoding, measured against pre-allocated RAM
  buffers with no I/O and no network.  This is the encoder
  ceiling on a given host.

Transmit cost:

: the end-to-end cost of a write or read
  on a real NFSv4.2 mount across three hosts on a LAN,
  including RPC round-trips, fsync commits, and network
  serialization.

The two-axis measurement makes explicit what the previous
single-host measurement obscured: on a real network, encoder
algorithm cost is a small fraction of end-to-end transmit
cost at typical operating points.

### Algorithm cost
{:numbered="false"}

Algorithm cost has been measured at k=4, m=2, 64 KiB shards
across the encoders described in the companion specifications.  Reference hosts
spanned four CPU classes: Apple silicon (aarch64, NEON), Intel
x86_64 (SSE+AVX2), AMD Zen 2 mobile (SSE+AVX2), and ten uniform
AMD Zen 3 virtual machines (variance across the fleet under 5%
on all encoders).

Across these encoders and the four host classes, algorithm-cost
spread on the same host reaches approximately two orders of
magnitude at k=4, m=2 (the fastest SIMD-vectorized encoders
approach the memory-bandwidth ceiling in the tens of GB/s; the
slowest scalar encoders are compute-bound in the low hundreds
of MB/s).

Two hand-tuning passes on the Reed-Solomon Vandermonde encoder
described in the companion specification, performed without any change to the wire
format or test vectors, compounded to roughly 17x on aarch64
NEON and roughly 39x on x86_64 SSSE3 -- a precomputed field-multiplication
table pass followed by a SIMD byte-shuffle field
arithmetic pass (`vqtbl1q_u8` / `pshufb`).  A similar
implementation-only optimization pass on the Mojette encoder
wrapper yielded roughly 4.85x on x86_64 AVX2, again with
byte-identical output.

The generalization is that a naive per-encoder microbenchmark
cell measures implementation quality on that host, not the
encoding algorithm.  Wide reported spreads across encoders in
the literature reflect this in large part.

### Wire compatibility across encoders
{:numbered="false"}

Cross-encoder byte-identity holds among the GF(2^8) encoders
described in the companion specifications at low parity counts, verified by
encoding on one implementation and decoding on another
byte-for-byte:

- At m = 1: FFV2_ENCODING_XOR_PARITY, the P row of
  FFV2_ENCODING_LINUX_MD_RAID, and the m=1 parity row of
  FFV2_ENCODING_RS_VANDERMONDE all emit byte-identical output
  for the same (k, data) input.
- At m = 2: FFV2_ENCODING_LINUX_MD_RAID and
  FFV2_ENCODING_RS_VANDERMONDE emit byte-identical output for
  the same (k, data) input, provided RS_VANDERMONDE uses the
  hand-crafted P + Q parity rows the encoding specifications define (see
  {{Section 3 of I-D.haynes-nfsv4-flexfiles-v2-linux-md-raid}}).
- At m >= 3: the encoders diverge; RS_VANDERMONDE reverts to
  normalized-Vandermonde bottom rows and no cross-encoder
  byte-identity holds.

The practical consequence is that a receiver that supports any
one of the m <= 2 members consumes bytes emitted by any of the
others without re-encoding.

### Transmit cost -- three-host real-network sweep
{:numbered="false"}

A three-host LAN measurement distributes the roles: one client
host (kernel NFSv4.2 mount), one proxy server host, and one
host running both the metadata server and the data servers.
Four wire-path variants are distinguished:

| Variant | Client wire        | Encoder location    | Path hops |
|---------|--------------------|---------------------|-----------|
| a       | FFv1 -> 1 DS       | none (baseline)     | 1         |
| b       | FFv1 striped       | none (fan-out only) | 1         |
| c       | FFv2 -> DSes       | client              | 1         |
| d       | FFv2 -> PS -> DSes | proxy server        | 2         |

A 180-cell sweep across five encoders x four variants x three
file sizes x three iterations verified end-to-end data
integrity in every cell.

Median write throughput at 1 MiB was:

- Variant a (FFv1, single data server): approximately
  3.2 to 5.1 MB/s across encoders.
- Variant b (FFv1, striped): approximately
  9.3 to 13.0 MB/s across encoders.
- Variant c (FFv2, client-direct): approximately
  10.0 to 13.5 MB/s across encoders.
- Variant d (FFv2, via proxy server): approximately
  1.1 to 2.2 MB/s across encoders.

The key finding: an approximately three-order-of-magnitude
algorithm-cost spread across encoders collapses to
approximately 1.15x wire spread at the client-direct FFv2
variant (variant c) at 1 MiB.  End-to-end throughput on this
topology is dominated by RPC round-trips, fsync commits, and
network serialization; encoder algorithm cost is a rounding-error
contributor at these operating points.

The approximately seven-fold variant d penalty (1.1-2.2 MB/s
vs 10.0-13.5 MB/s) is the extra client to proxy server hop,
not the encoder.

Decomposing a 1 MiB write on this topology into cost
components:

| Cost item                                        | ms/MiB     |
|--------------------------------------------------|-----------:|
| Fastest SIMD encode (algorithm only)             | 0.05       |
| Reed-Solomon Vandermonde SSSE3 encode            | 1.7        |
| Reed-Solomon Vandermonde scalar encode (pre-opt) | 66         |
| Variant a: FFv1 to 1 DS (no EC, baseline)        | 215        |
| Variant b: FFv1 striped (no EC, fan-out)         | 95         |
| Variant c: FFv2 direct to DSes (client EC)       | 92         |
| Variant d: FFv2 via PS (PS EC)                   | 610-910    |

The variant c wire floor of approximately 92 ms/MiB is where
end-to-end throughput lives; encoder algorithm cost accounts
for well under 2 ms of that budget for every SIMD-tuned
implementation measured.

### Cost of fault tolerance -- single-shard repair
{:numbered="false"}

Client-driven single-shard reconstruction, using the wire-level
`OP_CHUNK_WRITE_REPAIR` + `OP_CHUNK_REPAIRED` operations
the chunk specification defines, was benchmarked on a colocated topology
across the following axes:

- File sizes: 4 KB, 64 KB, 1 MB, 16 MB
- Encoding families: Reed-Solomon Vandermonde and Mojette
  systematic (both at k=4, m=2)
- Loss patterns: one shard missing, two shards missing
- Five iterations per cell (80 cells total)

Substantially all cells passed end-to-end integrity
verification.  Median repair time at 1 MB, RS 4+2, one shard
lost was approximately 80 ms; at 16 MB, approximately 990 ms.
Mojette systematic at the same operating points was
approximately 72 ms and 900 ms respectively.  Repair cost
decomposes as `degraded-read cost + write-back cost per lost
shard` (not (k + m) writes -- CHUNK_WRITE_REPAIR is targeted).

At file sizes >= 64 KB, repair cost is within one order of
magnitude of a healthy write of the same size -- not the
catastrophic overhead the phrase "erasure coding repair" might
imply.  Healthy no-loss reads on any systematic encoding pay
zero decode cost (the shard is copied through unchanged).

### Encoder-family trade-offs
{:numbered="false"}

The wire-spread convergence does not mean encoder choice is
irrelevant.  It means encoder choice is decided by properties
other than raw algorithm speed at typical operating points:

Fault tolerance and geometry:

: FFV2_ENCODING_RS_VANDERMONDE and the Mojette family support
  arbitrary (k, m); FFV2_ENCODING_XOR_PARITY is m = 1 only;
  FFV2_ENCODING_LINUX_MD_RAID is m = 2 only.

Interoperability:

: the m <= 2 byte-identical set described above lets a
  deployment mix implementations of different encoders at the
  same k and m without cross-encoding.

Reconstruction cost:

: systematic encodings (FFV2_ENCODING_RS_VANDERMONDE,
  FFV2_ENCODING_MOJETTE_SYSTEMATIC, FFV2_ENCODING_XOR_PARITY,
  FFV2_ENCODING_LINUX_MD_RAID) short-circuit no-loss reads at
  wire speed; FFV2_ENCODING_MOJETTE_NON_SYSTEMATIC transforms
  every shard on every read.

Wide-geometry scaling:

: at k >= 8, m >= 4, the Mojette back-projection reconstruction
  cost scales with m (parity count) rather than k (data count),
  so its reconstruction overhead does not exhibit the O(k^3)
  growth Reed-Solomon matrix inversion incurs at wider
  geometries.

Implementation availability:

: FFV2_ENCODING_XOR_PARITY has no external dependency;
  FFV2_ENCODING_LINUX_MD_RAID's reference construction is
  present in every Linux kernel at `lib/raid6/`
  ({{LINUX-RAID6}}).  The remaining encoders in the family
  have reference implementations in the sources cited above.

A full benchmark report with per-cell tables, per-host medians,
and per-variant transmit decompositions is available alongside
the source code.

## Architectural Implication: Cost of Fault Tolerance {#sec-architectural-implication}
{:numbered="false"}

The headline question every storage audience asks of an
erasure-coding protocol is: "what does it cost when something goes
wrong?"  At the systematic-encoding operating points measured
(Mojette systematic at 4+2 and 8+2), the benchmark answer is
essentially zero.  Mojette systematic at 4+2 reconstructs a
missing data shard with read-latency overhead within run-to-run
noise of healthy operation.  Mojette systematic at 8+2 holds at
approximately +4%.

This shifts the deployment conversation away from "is erasure
coding cheap enough to enable" and toward "which encoding and
geometry minimize the compromise."  The compromise that remains is
not the cost of fault tolerance; it is the cost of write-time
encoding, which is bounded (under 60% at 1 MB, under 25% at 64 KB),
and the cost of crash-safe durability via the chunk state machine
(see {{Section 6.8 of I-D.haynes-nfsv4-flexfiles-v2-chunks}}), which is +7% to +22% on
writes and +2% to +10% on reads.

Wire-format performance objections raised earlier in the working
group's review of this work are addressed in
{{sec-rejected-alternatives}}: the per-RPC byte-shuffling cost of
the original Mojette-specific projection header has been replaced
with XDR-encoded chunk metadata (see {{Section 10.2 of I-D.haynes-nfsv4-flexfiles-v2-chunks}}), so the
remaining wire format cost is the XDR-encoded chunk header itself,
which is identical for every encoding and is part of the +7% to +22%
v2 write overhead measured above.

# Design Rationale: Rejected Alternatives {#sec-rejected-alternatives}
{:numbered="false"}

This appendix records design alternatives that were
considered and rejected during the development of this
specification.  It is reviewer-aid material in this document
and is retained in the final RFC as design-history
context for future implementers; the alternatives below
are not part of the normative specification.

The design of flexible file v2 layout went through several iterations between
2024 and 2026 that are recorded here for the benefit of future
reviewers and implementers.  Each alternative below was considered
and rejected, with the specific concern that led to its rejection.
Understanding why these approaches were rejected may help reviewers
evaluate the current design against a fuller space of possibilities
and may guide future extensions or replacements.

##  Proprietary Projection Header Inside Opaque Payload
{:numbered="false"}

The earliest iteration placed a 16-byte Mojette-specific header at
the start of the READ/WRITE opaque payload, interpreted in the
endianness of the writer's host.  The motivation was concrete:
NFSv3 READ and WRITE arguments carry data as `opaque data<>` and
provide no XDR room for per-write structured metadata such as
encoding geometry, integrity, or write-ordering tiebreakers.  An
NFSv3 server cannot be extended; if a flexible file v2 layout deployment
wanted an NFSv3 server to participate as a data server in an
erasure-coded layout, the only place to put encoding metadata was
inside that opaque payload, prepended to the data bytes.  The data server
stored the entire opaque blob without interpreting it; the reader
peeled the 16-byte prefix off and acted on it.

This was rejected because:

-  It embedded a specific erasure encoding type (Mojette) into the
   generic replication-method framework, preventing alternate
   codings from reusing the same wire format.

-  The header bytes were not XDR-aligned, which required every
   implementation to handle endianness explicitly rather than
   relying on XDR's natural byte order.

-  Carrying integrity and identification data inside an opaque
   disrespected the XDR self-description model that the rest of
   NFSv4 relies on.  A generic NFSv3 inspector watching the wire
   could not tell those bytes apart from application data, which
   among other things made debugging, traffic analysis, and
   middlebox processing rely on out-of-band knowledge.

The endianness objection raised at IETF 120 (July 2024) was the
surface complaint; the structural objection -- that smuggling
structured fields through an opaque type bypasses XDR's
self-description -- was the deeper reason the working group
declined the approach.  Once the design accepted that data
servers in a flexible file v2 layout deployment would speak
NFSv4.2 (with new ops in this document), the constraint that
forced the smuggling disappeared: chunk metadata could be
expressed as proper XDR fields in CHUNK_WRITE / CHUNK_READ /
chunk_guard4, visible to every observer of the wire.

##  Per-Client Swap Files with metadata server MAPPING_RECALL
{:numbered="false"}

One proposal split logical and physical chunk addressing: the
metadata server maintained a mapping from logical offset to
physical location, and the client appended new chunks to a
per-client staging file on each data server before asking the
metadata server to atomically remap the file to the new chunks.
This was rejected because:

-  The MAPPING_RECALL operation required to atomically update the
   mapping would, in a multi-writer deployment, have to recall all
   outstanding read/write layouts on the file -- grinding the
   application to a halt during every remap.

-  Each client required its own staging file on every data server,
   producing N clients * M data servers staging files that had to
   be reconciled on client restart.

-  The approach was biased toward correctness at the expense of
   throughput, which inverted the expected workload mix where
   single writer cases dominate.

##  Server-Side Byte-Range Lock Manager per File
{:numbered="false"}

Another proposal relied on byte range locks obtained by clients
before writing, with the lock manager state spread across the data
servers.  This was rejected because:

-  A failed lock holder required a lock manager to arbitrate
   recovery, effectively reintroducing a centralized decision
   point for each chunk.

-  The lock recall path for HPC checkpoint workloads (many ranks
   writing disjoint regions) would have required thousands of
   locks per file, with recall storms on every phase transition.

-  The design did not specify how the lock manager itself would
   be replicated for high availability, deferring the hardest
   part of the problem.

The current design uses CHUNK_LOCK (see {{Section 11.6 of I-D.haynes-nfsv4-flexfiles-v2-chunks}}) but
only on the repair path, not on the normal write path.

##  Modified Two-Touch Paxos on Each Chunk
{:numbered="false"}

A fully distributed-consensus proposal placed a lightweight
(modified two-touch) Paxos round on each chunk write, reaching
agreement among the data servers holding the mirror set.  This was
rejected because:

-  The constant-factor cost per write (two or three round trips,
   leader election overhead, majority quorum requirement) was
   unacceptable for workloads where single writer throughput
   dominates the deployment mix.

-  The approach demanded that data servers be peers in a
   consensus protocol, which is a substantially heavier
   requirement than being independent chunk stores.

-  A majority of (k + m) data servers must be reachable for any
   progress, which is a strictly stronger availability requirement
   than the k-of-(k + m) needed for erasure-coded reads.

Working-group feedback on this proposal was uniformly negative.
The current design retains the option -- nothing in this
specification prevents an implementation from running classical
consensus internally among metadata server replicas (see
{{Section 6.13 of I-D.haynes-nfsv4-flexfiles-v2-chunks}}) -- but does not require it per
write.

##  Automatic Commit of Empty Chunks
{:numbered="false"}

An earlier version included a WRITE_BLOCK_FLAGS_COMMIT_IF_EMPTY
flag (later renamed CHUNK_WRITE_FLAGS_ACTIVATE_IF_EMPTY) that
automatically committed a write to a previously-empty chunk
without a separate CHUNK_COMMIT round trip.  The flag is retained
in the current design but its scope was narrowed: it is
performant in the exclusive-writer case but produces blocks that
cannot be rolled back if a racing writer appears concurrently,
requiring either hole-punching or an extension of CHUNK_ROLLBACK
to work on committed blocks.  The narrow scope is documented in
the flag's definition; a broader version was rejected because it
created rollback liabilities that were disproportionate to the
single-RTT savings.

##  Global Clock or Wall-Clock-Based Generation Counter
{:numbered="false"}

An early design used a wall-clock timestamp as the cg_gen_id.
This was rejected because:

-  No global clock exists among the many clients of a
   multi-rack deployment.  Clock skew can cause a newer write
   to appear to have an earlier timestamp than an older one.

-  Timestamps at millisecond or microsecond resolution are not
   fine-grained enough to disambiguate bursty writes from the
   same client.

-  Mixing client identity bits into the low-order bits of a
   timestamp (to make it unique) reduces effective timestamp
   resolution without providing a useful total ordering.

The current design uses a per-chunk monotonic counter scoped to
the chunk on the data server, with cg_client_id as the
disambiguator across clients.  See {{Section 10.2 of I-D.haynes-nfsv4-flexfiles-v2-chunks}}.

##  Layout-Level Generation Counter
{:numbered="false"}

An alternative raised at IETF 122 (March 2025) was adding a
generation counter to the layout itself, transmitted to the
data servers alongside each I/O, so that the metadata server
could redirect writes to new data servers without issuing a
full CB_LAYOUTRECALL storm across every holder of the file.
This is a natural extension of the per-chunk cg_gen_id: where
cg_gen_id disambiguates successive writes to the same chunk, a
layout-level counter would disambiguate successive placements
of the same data.  This was rejected because:

-  The use case is already covered.  CB_CHUNK_REPAIR (see
   {{Section 12.1 of I-D.haynes-nfsv4-flexfiles-v2-chunks}}) and the proxy server mechanism
   together handle mid-layout remap without requiring a
   layout-level epoch on the wire.  CB_CHUNK_REPAIR reaches the specific
   chunks that need redirection; the proxy server reaches the
   broader re-placement case; between them the full remap
   space is covered.

-  Adding a layout-level counter introduces a second,
   potentially-conflicting epoch alongside cg_gen_id.  The CAS
   semantics on the data server would have to compose the two
   generations (per-chunk and per-layout), which multiplies
   the states the data server must reason about without
   strengthening any guarantee the protocol offers today.

-  The CB_LAYOUTRECALL storm that motivated the proposal is a
   worst-case cost that the current design pays only during a
   genuine data-server retirement or full re-placement.
   Partial remaps -- the common case -- already flow through
   CB_CHUNK_REPAIR + layout refresh on LAYOUTGET without
   disturbing other holders.

If a future revision determines that layout-level generation is
needed, it can be added as a protocol extension: the on-wire
change is additive rather than a replacement, because
cg_gen_id's semantics are independent of any outer layout
epoch.

##  Declustered RAID with Dynamic Parity Mapping
{:numbered="false"}

An alternative raised at IETF 121 (November 2024) was
borrowing from declustered RAID designs: the
metadata server maintains, for every fixed-size region of each
file, a mapping from logical address to the specific data
servers that currently hold that region's data and parity
shards; writes do not update chunks in place but instead produce
a new parity stripe on a freshly allocated set of data servers,
and the mapping is atomically swapped on the metadata server
once the new stripe is durable.  The attraction is that
overwrite is replaced by remap, eliminating the write-hole
problem entirely at the cost of moving consistency into the
mapping table.  This was rejected because:

-  The mapping load scales with the file's chunk count, not with
   the file count.  A single large file with billions of chunks
   produces a billion-entry mapping that the metadata server
   must maintain with transactional semantics; the overhead is
   inverted from the usual "a few large files" regime that
   pNFS is designed for.

-  Remapping storms during rebalancing, data-server addition, or
   data-server failure require atomic updates to many mapping
   entries at once.  Providing those updates with the
   reasonable-latency bounds required by HPC checkpoint
   workloads is an open research problem, not a specifiable
   protocol.

-  The approach reintroduces the metadata-server scale bottleneck
   that client-side erasure coding is designed to avoid: every
   write traverses the mapping table, and the mapping table is
   the hot-spot under concurrent writes.

-  The mapping table becomes the single point of failure that
   the rest of the flexible file v2 layout architecture works hard to avoid;
   replicating it with strong consistency requires a consensus
   protocol on the metadata server, which the current design
   deliberately does not require (see {{Section 6.13 of I-D.haynes-nfsv4-flexfiles-v2-chunks}}).

The current design uses fixed per-file chunk placement decided
at LAYOUTGET time plus chunk_guard4 CAS for writes, which
localizes consistency decisions to the chunks being written
rather than to a global mapping table.

# Acknowledgments
{:numbered="false"}

The following from Hammerspace were instrumental in driving Flexible
File Version 2 Layout Type: David Flynn, Trond Myklebust, Didier
Feron, Jean-Pierre Monchanin, Pierre Evenou, and Brian Pawlowski.

The Mojette Transform encoding type specification in
{{Section 3 of I-D.haynes-nfsv4-flexfiles-v2-mojette}} -- including the algebra, the bin
convention, the projection sizing, and the reconstruction
algorithms -- was contributed by Pierre Evenou, drawing on the
work of Nicolas Normand, Benoit Parrein, and the discrete
geometry research group at the University of Nantes.

Christoph Hellwig was instrumental in making sure the Flexible File
Version 2 Layout Type was applicable to more than the Mojette
Transformation.

David Black clarified at IETF 124 that the consistency goal of
flexible file v2 layout is RAID consistency across the shards of a stripe
rather than POSIX write ordering across application writes; that
framing is reflected in {{sec-motivation}} and in the Non-Goals
of {{Section 6.8 of I-D.haynes-nfsv4-flexfiles-v2-chunks}}.

Lucheng Bao asked how a trusted stateid registration is
protected against an on-path attacker, and why a data server
under tight coupling would not need its own Kerberos keytab.

Jon Curley observed that these drafts tend to assume loosely
coupled storage devices.

The authors thank Dave Noveck, Chuck Lever, Tigran
Mkrtchyan, Rick Macklem, Christoph Hellwig, and Sorin
Faibish for their detailed review of earlier revisions of
this document.  Their comments shaped the system model
presentation, the chunk lifecycle and guard semantics, the
trusted stateid design, and many smaller choices recorded
throughout the
document.

Chris Inacio, Brian Pawlowski, Chuck Lever, Zahed Sarker, and
Gorry Fairhurst guided this process.
