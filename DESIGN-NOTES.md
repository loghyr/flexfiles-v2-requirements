# Archived working-group concern notes

Historical author notes from the source draft; not part of the
proposed Internet-Drafts and not a statement of working-group consensus.

# Working Group Concern: Encoding on Every Client {#sec-wg-concern-encoding-on-client}
{:numbered="false" removeInRFC="true"}

This appendix captures a working-group concern raised
during the review of an earlier revision of this draft:
the source of the concern, the question as the working
group asked it, the authors' understanding of what was
being asked, and how the current specification addresses
it.  This appendix is reviewer-aid material and is
removed from the final RFC.

## Source
{:numbered="false"}

Christoph Hellwig, IETF 120, NFSv4 Working Group session, during the
discussion of the original Flexible File Version 2 erasure-coding
proposal.

## The Question as Asked
{:numbered="false"}

Christoph stated that he was "very scared of the implications of
having every client be a full participant in a distributed storage
system."  He pointed out that any erasure-coding or replication
protocol that runs at the client requires every client implementation
to understand the encoding, and that encodings evolve over time as new
algorithms appear in the storage research literature.  He observed
that the same problem appears with replication ("simple two-, three-,
four-way replication"): a client power-failure event mid-write leaves
the participating data servers in inconsistent states, and the
recovery machinery (mirrored logs, write-ahead replay, partial-write
detection) is "a bit of overkill for simple replication."

David Black seconded the concern in the same session, stating that
"it's better to have the data protection algorithm be inside the
boundary of what you think the storage system is than outside."

## What We Believe Is Being Asked
{:numbered="false"}

Two coupled requirements:

1.  Encoding correctness and encoding evolution must not be a per-client
    burden.  An ecosystem in which every client must ship and update
    every supported encoding does not interoperate at scale: an
    organization cannot upgrade its storage system's encoding without
    coordinating an upgrade across every client.

2.  The expensive recovery paths (partial writes, durable shard
    placement, mirrored logging) must not live at the client either.
    A protocol that exposes those paths to the client forces every
    client implementation to carry the failure-recovery machinery,
    which is precisely what RAID controllers and distributed storage
    systems put behind a service boundary so that hosts do not have
    to reason about it.

In short: the data-protection algorithm and its recovery story
belong inside a storage boundary, not at the client.

## How the Proxy Server Addresses This
{:numbered="false"}

The proxy server role is the storage boundary that Christoph
and David asked for.

A proxy server is a peer of the metadata server and the data servers that:

-  speaks the encoding on behalf of clients that cannot;
-  receives whole-stripe operations from an encoding-ignorant client;
-  encodes (or decodes) using whatever the layout's
    {{fig-ffv2_encoding_type4}} demands;
-  drives the CHUNK operations to the participating data servers;
-  carries the partial-write / FINALIZE / COMMIT recovery machinery
    that the encoding requires.

Three properties follow:

-  A legacy NFSv4.2 (or even NFSv3) client gets erasure-coded
    durability without speaking erasure coding.  The proxy server is where
    the encoding lives; the client does not have to be upgraded when
    the encoding is upgraded.

-  Encoding evolution is a server-side concern.  Adding a new entry
    to {{fig-ffv2_encoding_type4}} requires updating the proxy servers and data servers,
    not every client in the deployment.  This matches the operational
    pattern of every other distributed-storage protocol on the wire.

-  The recovery machinery (PENDING -> FINALIZED -> COMMITTED, the
    chunk-state machine, partial-write detection via
    {{sec-chunk_guard4}}) executes on the proxy server, not the client.  Clients
    see ordinary NFSv4.2 semantics; the proxy server is responsible for
    converting those semantics into the chunk state-machine the
    data servers implement.

An encoding-aware NFSv4.2 client is still permitted (and is the fast
path: no proxy hop, no double bandwidth on the proxy's link).  The
proxy server is the answer for clients that either cannot speak the encoding
or are too old to be upgraded.  In Christoph's framing, the proxy server is
the inside of the storage boundary; encoding-aware clients are
implementations that have been admitted into that boundary by
design.

The proxy server does carry a data-plane cost: client bytes traverse the
proxy on the way to the data servers, so the proxy's link sees roughly
twice the bandwidth of a direct client-to-data server path, and the proxy server pays
the encode/decode CPU.  This is the price of admission for clients
that do not speak the encoding; it is the same store-and-forward cost
any storage gateway pays.  It does not affect encoding-aware clients,
which talk to the data servers directly.

# Working Group Concern: Coherent Multi-data server Writes Without Recall Storms {#sec-wg-concern-recall-storms}
{:numbered="false" removeInRFC="true"}

This appendix captures a working-group concern raised
during the review of an earlier revision of this draft:
the source of the concern, the question as the working
group asked it, the authors' understanding of what was
being asked, and how the current specification addresses
it.  This appendix is reviewer-aid material and is
removed from the final RFC.

## Source
{:numbered="false"}

Christoph Hellwig, IETF 122, NFSv4 Working Group session, during
the flexible file v2 layout erasure-coding discussion.

## The Question as Asked
{:numbered="false"}

Christoph observed that performing erasure coding across a set of
data servers, where clients need a coherent view of the encoded
data while writes are in flight, is "just really complicated,
especially without recalling layouts."  He continued: "maybe we
need a more efficient network operation that doesn't recall layout
but updates layouts in a different way, and that might reduce
the overhead.  Basically any scheme would require either a fair
amount of intelligence on the data servers or some form of updating
outstanding layouts to point to a new right-out-of-place location."
He explicitly noted he was "leaning to updating the data servers
to be smarter."

The same conversation introduced the idea of a "generation counter
that gets sent over the wire to the data servers, which means the
data server now needs to look for a new location for the same
existing layout."

## What We Believe Is Being Asked
{:numbered="false"}

Two coupled requirements:

1.  The metadata server must be able to mutate where data lives -- replace a
    failing data server, redirect to a spare, rebalance, repair --
    without serializing every layout-holding client through a
    CB_LAYOUTRECALL round-trip.  A recall is global with respect
    to the layout: every client holding it must drain in-flight I/O
    and DELEGRETURN before the metadata server can mutate.  In an erasure-coded
    workload with many concurrent clients, this turns a localized
    data server hiccup into a global stall.

2.  The data servers must be smart enough to enforce per-client
    access on a finer grain than "the file is reachable from the
    network."  Anonymous-stateid I/O combined with synthetic-uid
    fencing is a coarse instrument: fencing one client's access
    to a file affects every client's access to that file.  The
    only way to selectively revoke is to teach the data server who is
    permitted, on which file, with which iomode -- which is the
    "smarter data server" Christoph was asking for.

## How TRUST_STATEID, REVOKE_STATEID, and BULK_REVOKE_STATEID Address This
{:numbered="false"}

The control operations in {{I-D.haynes-nfsv4-trusted-stateids}}
and their binding in {{sec-tight-coupling-control}} let the metadata
server install and withdraw individual authorization grants.

At LAYOUTGET, the metadata server registers independent trusted data
stateids before returning usable data paths. The common layout
stateid continues to govern layout management. A per-grant revoke
withdraws that grant; client-wide withdrawal affects every identity
of the selected client. Successful withdrawal includes the I/O drain
and chunk-lock escrow barriers.

A client reports missing registration through LAYOUTERROR and uses
bounded data retries. NFS4_OK acknowledges only the report. A revoked
grant instead requires new authorization through LAYOUTGET; the
client does not receive a refreshed layout in a LAYOUTERROR reply.
Storage mapping changes retain the normal shared recall/return
requirements, even when targeted grant withdrawal is available.

Repair placement, mirror availability, and metadata server fan-out
determine the actual cost. The control protocol itself guarantees
neither one-round-trip repair nor a recall-free mapping change.

The chunk state machine (PENDING -> FINALIZED -> COMMITTED) and
{{sec-chunk_guard4}} address the orthogonal concern of partial-write
recovery, ensuring that even when the metadata server reroutes mid-write the
data servers can detect non-atomic stripes via per-chunk generation
checks rather than via a global wall-clock or consensus protocol.

## Combined Effect on the "Cluster Tax"
{:numbered="false"}

The proxy server affects encoding-distribution costs. Trusted grants
provide finer withdrawal scope while retaining registration, renewal,
recovery, and fencing costs. Work depends on the active grants and
data servers. Shared mapping or write-membership changes can still
require recalls and barriers across affected clients.
