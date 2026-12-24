"""Move consuming-protocol bindings out of the encoding specifications."""
import hashlib
import re


MATH = ('encoding-registry', 'rs-vandermonde', 'mojette', 'passthrough',
        'replicated', 'xor-parity', 'linux-md-raid')


def transform(docs, manifest):
    moves = []
    rewrites = []
    proxy = []
    base_bindings = []
    chunk_bindings = []

    def edit(kind, old, new):
        if old not in docs[kind]:
            raise ValueError(('missing independent-track source', kind, old[:100]))
        rewrites.append([old, new])
        docs[kind] = docs[kind].replace(old, new)

    def take(kind, start, stop, target, title):
        first = docs[kind].index(start)
        last = docs[kind].index(stop, first)
        text = docs[kind][first:last]
        docs[kind] = docs[kind][:first] + docs[kind][last:]
        moves.append({'from': kind, 'to': target, 'heading': title,
                      'sha256': hashlib.sha256(text.encode()).hexdigest()})
        return text

    def lower(text):
        return re.sub(r'(?m)^(#{1,5}) ', r'#\1 ', text)

    # Mirroring, protocol selection, assimilation, and mediation are bindings.
    mixing = take('encoding-registry', '# Mixing of Encoding Types',
                  '# Comparison of Encoding Types', 'layout', 'Mixing of Encoding Types')
    base_bindings.append(lower(mixing))

    # Keep the protocol interoperability obligation in the base; the common
    # registration contract belongs with the namespace.
    start = docs['layout'].index('### Encoding Type Interoperability')
    stop = docs['layout'].index('\n## ', start)
    old = docs['layout'][start:stop]
    criterion_start = old.index('This interoperability requirement means')
    rationale_start = old.index('The rationale for this requirement')
    criteria = old[criterion_start:rationale_start]
    binding = old[:criterion_start].replace(
        '### Encoding Type Interoperability {#encoding-type-interoperability}',
        '### Encoding Binding Contract {#sec-encoding-binding-contract}')
    binding += 'The registration contract is specified in {{encoding-type-interoperability}}.\n\n'
    binding += old[rationale_start:]
    docs['layout'] = docs['layout'][:start] + binding + docs['layout'][stop:]
    framework = '''# Encoding Framework {#sec-encoding-framework}

An input block is an ordered finite sequence of bytes. An encoding
produces an ordered set of shards from that block and its parameters.
A decoder reconstructs the input from a permitted subset of intact
shards. In a systematic erasure encoding, k denotes the number of
data shards and m the number of redundancy shards. A replication
encoding uses N for the number of copies.

The defining specification supplies the transformation, parameter
constraints, output ordering, byte serialization, and reconstruction
conditions. Consuming protocols carry the identifier and parameters
and define framing, storage, authorization, and recovery operations.
Those protocol choices do not change the canonical encoded bytes.

## Encoding Specification Requirements {#encoding-type-interoperability}

'''
    docs['encoding-registry'] = docs['encoding-registry'].replace(
        '# Comparison of Encoding Types', framework + criteria + '# Comparison of Encoding Types', 1)
    moves.append({'from': 'layout', 'to': 'encoding-registry',
                  'heading': 'Encoding Type Interoperability',
                  'sha256': hashlib.sha256(criteria.encode()).hexdigest()})

    # Codes1 and5 remain separate identities. Their consuming profiles own
    # the distinction between raw files and framed chunks.
    generic = {
        'passthrough': '''# PASSTHROUGH Encoding {#sec-encoding-passthrough}

PASSTHROUGH is the byte-identity transformation. Given an input block
D, the encoded output is D with the same length and byte order.
Decoding returns those bytes unchanged. No parity, padding, header,
checksum, or other bytes are added by this transformation.

The transformation has one input and one output. A consuming protocol
can apply it separately to multiple copies; copy count, placement,
and access behavior belong to that protocol's binding. The identity
transformation alone adds no redundancy or corruption detection.

An empty input produces an empty output. A decoder requires the full
encoded sequence to recover the full input.

''',
        'replicated': '''# REPLICATED Encoding {#sec-encoding-replicated}

REPLICATED maps an input block D to N byte-identical output shards,
where N is a positive replica count. Output slots are numbered
0 through N-1; each contains D with its original length and byte order.
The transformation adds no parity, padding, header, or checksum bytes.

Any one intact output shard reconstructs the input by copying its
bytes. The encoding tolerates loss of up to N-1 replicas when one
intact copy remains. It does not itself identify which copy is intact
when surviving copies disagree; a consuming protocol supplies any
integrity and version-selection rules it requires.

For an input of L bytes, each output is L bytes and total encoded
storage is N times L. Empty inputs produce N empty outputs.
Replica placement, envelopes, access control, write coordination,
and repair operations are consuming-protocol bindings.

'''}
    for kind in ('passthrough', 'replicated'):
        start = docs[kind].index('# FFV2_ENCODING_')
        stop = docs[kind].index('# Security Considerations', start)
        old = docs[kind][start:stop]
        profile = lower(old)
        profile = profile.replace('{#sec-encoding-' + kind + '}',
                                  '{#sec-ffv2-' + kind + '-binding}', 1)
        base_bindings.append(profile)
        docs[kind] = docs[kind][:start] + generic[kind] + docs[kind][stop:]
        moves.append({'from': kind, 'to': 'layout', 'heading': 'FFV2_ENCODING_' + kind.upper(),
                      'sha256': hashlib.sha256(old.encode()).hexdigest(),
                      'derived_codec': 'byte identity and replication properties'})

    # Intrinsic shard lengths remain mathematical; chunk granularity is a
    # consuming-protocol mapping, with no new wire field.
    old = '''All RS shards (data and parity) are exactly shard_len bytes.  This
simplifies the CHUNK operation protocol: chunk_size is exactly the
shard size for all mirrors.'''
    math = 'All RS shards (data and parity) are exactly shard_len bytes.'
    binding = ('For FFV2_ENCODING_RS_VANDERMONDE, chunk_size is exactly the\n'
               'shard size for all mirrors. The shard serialization is defined in\n'
               '{{I-D.haynes-nfsv4-flexfiles-v2-rs-vandermonde}}.')
    edit('rs-vandermonde', old, math)
    rewrites[-1][1] = math + '\n\n' + binding
    chunk_bindings.append(binding + '\n\n')
    for kind, name in [('xor-parity', 'XOR_PARITY'), ('linux-md-raid', 'LINUX_MD_RAID')]:
        old = 'bytes.  chunk_size equals shard_len for every mirror in the\nlayout.  Total storage overhead'
        if old not in docs[kind]:
            raise ValueError(('missing shard binding', kind))
        first = docs[kind].rfind('\n\n', 0, docs[kind].index(old)) + 2
        last = docs[kind].index('\n\n', docs[kind].index(old))
        paragraph = docs[kind][first:last]
        edit(kind, old, 'bytes. Total storage overhead')
        # Match complete source paragraphs after their split, rather than
        # creating a fragment in the coverage ledger.
        rewrites.pop()
        binding = ('For FFV2_ENCODING_' + name + ', chunk_size equals shard_len\n'
                   'for every mirror in the layout. The shard serialization is\n'
                   'defined in {{I-D.haynes-nfsv4-flexfiles-v2-' + kind + '}}.')
        rewrites.append([paragraph, paragraph.replace(old, 'bytes. Total storage overhead') + '\n\n' + binding])
        chunk_bindings.append(binding + '\n\n')
        moves.append({'from': kind, 'to': 'chunks', 'heading': name + ' chunk-size binding'})

    mojette = take('mojette', 'Chunk sizing for variable-length projections:',
                   '# Security Considerations', 'chunks', 'Mojette chunk sizing')
    chunk_bindings.append('## Mojette Projection Chunk Mapping {#sec-mojette-chunk-binding}\n\n' + mojette)

    # Reserved values and private-ID rejection belong to the receiver profile.
    start = docs['encoding-registry'].index('The upper 16 bits of the 32-bit value space')
    stop = docs['encoding-registry'].index('Standards Track (', start)
    old = docs['encoding-registry'][start:stop]
    generic_reserved = '''The upper 16 bits of the 32-bit value space are reserved for future
range extensions. Value0 is reserved as the uninitialized identifier
and MUST NOT be allocated to an encoding. Consuming protocols define
how unsupported or reserved identifiers are rejected.

'''.replace('Value0', 'Value 0')
    docs['encoding-registry'] = docs['encoding-registry'][:start] + generic_reserved + docs['encoding-registry'][stop:]
    base_bindings.append('## Reserved Encoding Values {#sec-encoding-reserved-binding}\n\n' + old)
    start = docs['encoding-registry'].index('Private/proprietary (0x8000-0xFFFE):')
    stop = docs['encoding-registry'].index('This partitioning prevents', start)
    old = docs['encoding-registry'][start:stop]
    boundary = old.index('  A client that encounters')
    generic_private = old[:boundary].rstrip() + '\n\n'
    docs['encoding-registry'] = docs['encoding-registry'][:start] + generic_private + docs['encoding-registry'][stop:]
    # Preserve the full original profile paragraph protocol-side.
    base_bindings.append('## Private Encoding Values {#sec-encoding-private-binding}\n\n' + old)

    start = docs['encoding-registry'].index('This document defines seven encoding types:')
    stop = docs['encoding-registry'].index(' | Encoding Type Name', start)
    intro = '''The following specifications define the seven initial encoding
identities. Their numeric values and registered names are stable;
the defining documents specify canonical encoded bytes.

'''
    docs['encoding-registry'] = docs['encoding-registry'][:start] + intro + docs['encoding-registry'][stop:]
    rows = docs['encoding-registry'].splitlines(keepends=True)
    for i, row in enumerate(rows):
        if row.startswith(' | Encoding Type Name'):
            rows[i] = ' | Encoding Type Name | Value | Specification |\n'
        elif row.startswith(' | FFV2_ENCODING_'):
            columns = row.split('|')
            rows[i] = '| ' + ' | '.join(part.strip() for part in columns[1:4]) + ' |\n'
    docs['encoding-registry'] = ''.join(rows)
    marker = 'The registry uses a 32-bit value'
    first = docs['encoding-registry'].rfind('\n\n', 0, docs['encoding-registry'].index(marker)) + 2
    last = docs['encoding-registry'].index('\n\n', first)
    paragraph = docs['encoding-registry'][first:last]
    edit('encoding-registry', paragraph, paragraph.replace(marker,
         'Allocation policies use {{!RFC8126}}. The registry uses a 32-bit value'))
    base_bindings.append('''## Encoding Applicability {#sec-encoding-applicability}

The initial registry values1 through7 are layout encodings (How L)
for NFS minor version2. The registry owns their allocation; this
binding owns their NFS applicability and parameter carriage.
The data-protection notation for PASSTHROUGH has one data carrier
and additional copies; the identity transform in
{{I-D.haynes-nfsv4-flexfiles-v2-passthrough}} is applied to each
copy. REPLICATED maps its replica count to N identical outputs,
as specified in {{I-D.haynes-nfsv4-flexfiles-v2-replicated}}.
Other encodings map the data and parity counts to k and m.

'''.replace('values1', 'values 1').replace('through7', 'through 7').replace('version2', 'version 2'))

    # Optional extension behavior is kept in the extension. Retain the
    # mixed-layout primitive and its safety requirements in the base.
    base = '\n'.join(base_bindings)
    for beginning in ('The wire-level coordination that makes',
                      'The two-mirror layout shown in'):
        source = docs['layout'] if beginning.startswith('The wire-level') else base
        first = source.index(beginning)
        last = source.index('\n\n', first)
        paragraph = source[first:last]
        revised = paragraph
        if beginning.startswith('The wire-level'):
            revised = '''The mixed-encoding layout primitive is defined in
{{fig-example_mixing}}. During a proxy-mediated transition, a client
receives a single layout naming the proxy server, rather than separate
layouts naming the source and destination encodings. The metadata
server commits the transition as a single transaction, as specified
in {{sec-layout-shape}} and {{sec-atomic-commit}} of this document.'''
        else:
            revised = '''The two-mirror layout in {{fig-example_mixing}} represents the
metadata server's full mirror set. During a proxy-mediated assimilation
or migration, an arriving client instead receives a layout naming the
proxy server as its single endpoint. The proxy server selects which
of the file's mirrors to read or write on the client's behalf.'''
        rewrites.append([paragraph, revised])
        proxy.append(revised)
        source = source[:first] + source[last:]
        if beginning.startswith('The wire-level'):
            docs['layout'] = source
        else:
            base = source
    first = base.index('In this steady-state case, no proxy server mediated transition')
    last = base.index('\n\n', first)
    paragraph = base[first:last]
    revised = '''In this steady-state case, the client receives a layout
enumerating the mirrors at different `ffv2m_coding` values and
routes chunk operations to the appropriate data server per segment.
A client that does not support an advertised encoding follows the
negotiation rules in {{sec-encoding-negotiation}}. The per-mirror
encoding naming primitive describes this case without additional
protocol elements.'''
    extension = '''A client that cannot access one of the encodings in a heterogeneous
mirror set can use the encoding translation provided by
{{sec-encoding-translation}}. This applies to steady-state layouts
as well as transitions; the base layout's encoding negotiation rules
remain applicable.'''
    rewrites.append([paragraph, revised + '\n\n' + extension])
    proxy.append(extension)
    base = base[:first] + revised + base[last:]
    base += '''\n\n## Transition Safety {#sec-encoding-transition-safety}

A metadata server MUST NOT advertise an encoding representation before
the data required by the layout is available under that layout's
access and recovery rules. The mirror naming primitives in this
document do not define a live encoding-transition procedure. A live
encoding transition MUST use an extension that defines the
client-visible layout during the transition and the atomic cutover
of the authoritative representation. That extension MUST preserve
the layout recall, fencing, and repair requirements of this document
and {{I-D.haynes-nfsv4-flexfiles-v2-chunks}}.
'''
    docs['layout'] = docs['layout'].replace('#  Security Considerations',
        '# Encoding Protocol Bindings {#sec-encoding-bindings}\n\n' + base + '\n\n#  Security Considerations', 1)
    if base not in docs['layout']:
        # Some source headings have one rather than two spaces.
        docs['layout'] = docs['layout'].replace('# Security Considerations',
            '# Encoding Protocol Bindings {#sec-encoding-bindings}\n\n' + base + '\n\n# Security Considerations', 1)
    if base not in docs['layout']:
        raise ValueError('base binding insertion failed')
    docs['chunks'] = docs['chunks'].replace('# Security Considerations',
        '# Encoding Chunk Mappings {#sec-encoding-chunk-bindings}\n\n' + ''.join(chunk_bindings) + '# Security Considerations', 1)
    # All core references to the old profile sections now name the binding.
    for kind in ('layout', 'chunks', 'requirements'):
        for codec in ('passthrough', 'replicated'):
            docs[kind] = docs[kind].replace('{{sec-encoding-' + codec + '}}',
                '{{sec-ffv2-' + codec + '-binding}}')
    # Relocate the optional small-edit use case to the requirements discussion.
    start = docs['chunks'].index('Deployments that use an XOR-based erasure encoding and')
    stop = docs['chunks'].index('\n\n', start)
    optional_delta = docs['chunks'][start:stop]
    prior = docs['chunks'].rfind('\n\n', 0, start) + 2
    full_paragraph = docs['chunks'][prior:stop]
    rewrites.append([full_paragraph,
                     docs['chunks'][prior:start].rstrip() + '\n\n' + optional_delta])
    docs['chunks'] = docs['chunks'][:start] + docs['chunks'][stop:]
    docs['requirements'], count = re.subn(r'(?m)^(#\s+Use Cases[^\n]*\n)',
        lambda match: match[1] + '\n' + optional_delta + '\n\n', docs['requirements'], count=1)
    if count != 1:
        raise ValueError('Requirements use-case insertion failed')

    # Generic introductions and security do not import a consuming protocol.
    for kind in MATH:
        start = docs[kind].index('# Introduction\n')
        stop = docs[kind].index('# Requirements Language', start)
        intro = '''# Introduction

An encoding maps input bytes to an ordered collection of output shards.
Consuming protocols define parameter
carriage, framing, placement, access control, and repair operations.

In this document, k and m denote data and redundancy shard counts;
replication uses N for the copy count. The design motivation is
recorded in {{I-D.haynes-nfsv4-flexfiles-v2-requirements}}.

'''
        if kind != 'encoding-registry':
            intro += 'The encoding framework and registry are defined in\n{{I-D.haynes-nfsv4-flexfiles-v2-encoding-registry}}.\n\n'
        else:
            intro += ('This document defines the identifier namespace and the\n'
                      'interoperability requirements for encoding specifications.\n\n')
        docs[kind] = docs[kind][:start] + intro + docs[kind][stop:]
        start = docs[kind].index('# Security Considerations')
        stop = docs[kind].index('# IANA Considerations', start)
        security = '''# Security Considerations

Redundancy does not authenticate an encoder or establish the integrity
of reconstructed content. These transformations supply no access
control, transport protection, or version-selection mechanism.
Consuming protocols provide those mechanisms where required.

Implementations MUST validate parameter bounds, shard indices, lengths,
and arithmetic before allocating buffers or processing encoded input.
Resource limits MUST account for the encoded output and reconstruction
working space. Invalid input MUST NOT cause unchecked allocation or
out-of-bounds access.

'''
        docs[kind] = docs[kind][:start] + security + docs[kind][stop:]
    old = 'parameter ranges typical of flexible file v2 layout deployments (high redundancy,\nwide stripes)'
    edit('mojette', old, 'parameter ranges with high redundancy and wide stripes')

    # Source-section ownership records preserve the original monolithic hashes.
    for entry in manifest:
        heading = entry.get('heading', '')
        owner = entry.get('owner')
        if heading in ('Mixing of Encoding Types', 'Steady-state heterogeneous mirrors'):
            entry.pop('owner', None)
            entry['owners'] = ['layout', 'proxy-server']
        elif heading == 'Encoding Type Interoperability':
            entry.pop('owner', None)
            entry['owners'] = ['layout', 'encoding-registry']
        elif heading in ('FFV2_ENCODING_PASSTHROUGH', 'FFV2_ENCODING_REPLICATED'):
            entry.pop('owner', None)
            entry['owners'] = ['layout', owner]
        elif heading.endswith('Shard Sizes') or heading == 'Mojette Shard Sizes and Layout':
            if owner in MATH:
                entry.pop('owner', None)
                entry['owners'] = [owner, 'chunks']
    return {'moves': moves, 'rewrites': rewrites,
            'external_moves': {'proxy-server': '\n\n'.join(proxy)}}
