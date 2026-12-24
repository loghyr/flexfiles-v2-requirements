#!/usr/bin/env python3
"""Extract the current flexible-file draft into the author's ten split repos.

Run with SOURCE.md and DESTINATION_ROOT. Repository directories are created by
this tool's caller. Source ownership is recorded before reference rewriting.
"""
import argparse
import importlib.util
import collections
import copy
import hashlib
import json
import re
import sys
import subprocess
from pathlib import Path

import yaml

KINDS = ('requirements', 'layout', 'chunks', 'encoding-registry',
         'rs-vandermonde', 'mojette', 'passthrough', 'replicated',
         'xor-parity', 'linux-md-raid')
ENCODINGS = ('rs-vandermonde', 'mojette', 'passthrough', 'replicated',
             'xor-parity', 'linux-md-raid')
VALUES = {
 'rs-vandermonde': '4 (FFV2_ENCODING_RS_VANDERMONDE)',
 'mojette': '2 (FFV2_ENCODING_MOJETTE_SYSTEMATIC) and\n3 (FFV2_ENCODING_MOJETTE_NON_SYSTEMATIC)',
 'passthrough': '1 (FFV2_ENCODING_PASSTHROUGH)',
 'replicated': '5 (FFV2_ENCODING_REPLICATED)',
 'xor-parity': '6 (FFV2_ENCODING_XOR_PARITY)',
 'linux-md-raid': '7 (FFV2_ENCODING_LINUX_MD_RAID)',
}
TITLES = {
 'requirements': 'Requirements and Rationale for the Flexible File Version 2 Layout Type',
 'layout': 'Parallel NFS (pNFS) Flexible File Layout Version 2',
 'chunks': 'Chunk Substrate and Operations for the Flexible File Version 2 Layout Type',
 'encoding-registry': 'Encoding Framework and Registry',
 'rs-vandermonde': 'Reed-Solomon Vandermonde Encoding',
 'mojette': 'Mojette Transform Encodings',
 'passthrough': 'PASSTHROUGH Encoding',
 'replicated': 'REPLICATED Encoding',
 'xor-parity': 'XOR Parity Encoding',
 'linux-md-raid': 'Linux md RAID Encoding',
}
ABBREVS = {'requirements':'Flexible File v2 Requirements', 'layout':'Flex File Layout v2',
 'chunks':'Flexible File v2 Chunks', 'encoding-registry':'Encoding Framework',
 'rs-vandermonde':'RS Vandermonde Encoding', 'mojette':'Mojette Encodings',
 'passthrough':'PASSTHROUGH Encoding', 'replicated':'REPLICATED Encoding',
 'xor-parity':'XOR Parity Encoding', 'linux-md-raid':'Linux md RAID Encoding'}
SCOPES = {
 'requirements': 'records the requirements, motivation, use cases, and design rationale for the Flexible File Version 2 Layout Type family',
 'layout': 'specifies the Flexible File Version 2 Layout Type, device addressing, coupling, and layout lifecycle',
 'chunks': 'specifies the chunk substrate, consistency model, data operations, escrow operations, repair callback, and integrity mechanisms used by the Flexible File Version 2 Layout Type',
 'encoding-registry': 'specifies an encoding identifier registry, common terminology, registration requirements, and comparisons of byte encodings',
 'rs-vandermonde': 'specifies the Reed-Solomon Vandermonde encoding on byte blocks',
 'mojette': 'specifies the systematic and non-systematic Mojette Transform encodings on byte blocks',
 'passthrough': 'specifies the PASSTHROUGH encoding on byte blocks',
 'replicated': 'specifies the REPLICATED encoding on byte blocks',
 'xor-parity': 'specifies the exclusive OR (XOR) parity encoding on byte blocks',
 'linux-md-raid': 'specifies the Linux md RAID encoding on byte blocks',
}

CONSISTENCY_SCOPE = (
 'The consistency goal of the flexible file v2 layout is RAID\n'
 'consistency across the shards that make up an encoded stripe, not\n'
 'POSIX write ordering across arbitrary application writes.\n'
)
OLD_SCOPE_START = (
 'Scope note: the consistency goal of flexible file v2\n'
 'layout is RAID consistency across the shards that make\n'
 'up an encoded stripe, not POSIX write ordering across\n'
 'arbitrary application writes.  The protocol does not'
)
CORE_SCOPES = ('requirements', 'layout', 'chunks')
BENCHMARK_CLAIM = (
 'Benchmark\n'
 'measurements summarized in {{sec-implementation-status}}\n'
 'confirm that the resulting overhead is competitive with\n'
 'server-side encoding on realistic workloads and that the\n'
 'encoding compute scales with the writer population rather\n'
 'than with the data-server count.'
)
BENCHMARK_COMMENT = (
 '<cref anchor="cref-implementation-evidence">\n'
 'RFC Editor: Remove this implementation evidence before publication,\n'
 'together with the Implementation Status section.\n'
 + BENCHMARK_CLAIM.replace('{{sec-implementation-status}}', '<xref target="sec-implementation-status"/>') + '\n</cref>'
)
BENCHMARK_CONTEXT = 'choice to client-side erasure coding.  '+BENCHMARK_CLAIM
BENCHMARK_REPLACEMENT = 'choice to client-side erasure coding.\n\n'+BENCHMARK_COMMENT

def repo(k): return 'flexfiles-v2' if k == 'layout' else 'flexfiles-v2-' + k

def draft(k): return 'draft-haynes-nfsv4-' + repo(k)

def ref(k): return 'I-D.haynes-nfsv4-' + repo(k)

def anchors(s):
 return [a or b for a,b in re.findall(r'\{#([\w-]+)\}|\{:\s*#([\w-]+)',s)]

def blocks(s):
 lines=s.splitlines(keepends=True); out=[]; fence=False; start=0; level=0; title=''
 for i,l in enumerate(lines):
  if l.startswith(('~~~','```')): fence=not fence
  m=re.match(r'^(#{1,6})\s+(.*?)\s*$',l)
  if m and not fence:
   if i>start: out.append([level,title,''.join(lines[start:i])])
   start=i; level=len(m[1]); title=re.sub(r'\s*\{#.*','',m[2]).strip()
 if start<len(lines):out.append([level,title,''.join(lines[start:])])
 return out

def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('source',type=Path);parser.add_argument('destination',type=Path)
 parser.add_argument('--work-suffix',default='')
 parser.add_argument('--source-revision',default='c3bf1ac8c101',help='read the recorded monolithic revision with git show')
 args=parser.parse_args();source=args.source;dest=args.destination;suffix=args.work_suffix
 text=source.read_text()
 if args.source_revision:
  text=subprocess.check_output(['git','show',args.source_revision+':'+source.name],cwd=source.parent,text=True)
 publication_rules=json.loads(Path(__file__).with_name('publication-wording.json').read_text())
 release=json.loads(Path(__file__).with_name('family-versions.json').read_text())
 front_raw,body=text.split('--- abstract\n',1)
 front=yaml.safe_load(front_raw[4:].replace('date: {DATE}', 'date: CURRENT'))
 middle=text.split('--- middle\n',1)[1].replace('--- back\n','')
 srcblocks=blocks(middle)
 docs={k:[] for k in KINDS}; archive=[]; manifest=[]; h1=''; owner=None; shift=0
 source_intro=''; source_defs=''; source_ack=''
 for level,title,s in srcblocks:
  if not level: continue
  if level==1:
   h1=title; shift=0
   if title=='Introduction':source_intro=s;owner=None
   elif title=='Requirements Language':owner=None
   elif title=='Definitions':source_defs=s;owner=None
   elif title in ('Motivation','Use Cases','Implementation Status','Design Rationale: Rejected Alternatives'): owner='requirements'
   elif title.startswith('Working Group Concern:'): owner='archive'
   elif title=='Acknowledgments':source_ack=s;owner=None
   elif title=='Client-Side Protection Modes':owner=None
   elif title in ('Coupling of Storage Devices','Device Addressing and Discovery','Flexible File Version 2 Layout Type','Striping','Recovering from Client I/O Errors','Flexible File Version 2 Layout Type Return','Flexible File Version 2 Layout Type LAYOUTERROR','Flexible File Version 2 Layout Type LAYOUTSTATS','Flexible File Version 2 Layout Type Creation Hint','ff_layouthint4','Recalling a Layout','Layout Revocation and Fencing','EXCHGID4_FLAG_USE_ERASURE_DS','XDR Description of the Flexible File Version 2 Layout Type'):owner='layout'
   elif title in ('System Model and Correctness','NFSv4.2 Operations Allowed to Data Files','New NFSv4.2 Error Values','New NFSv4.2 Common Data Structures','New NFSv4.2 Operations','New NFSv4.2 Callback Operations','Composed Rollback Guarantee and Error Decision Tree'):owner='chunks'
   elif title=='New NFSv4.2 Attributes':owner=None
   elif title in ('Security Considerations','IANA Considerations'):owner='layout'
   else:raise ValueError(('unmapped H1',title))
  if h1=='Definitions' and level>1:
   source_defs+=s; continue
  if h1=='Client-Side Protection Modes' and level==2:
   shift=1
   if title=='Client-Side Mirroring':owner='layout'
   elif title=='FFV2_ENCODING_PASSTHROUGH':owner='passthrough'
   elif title=='FFV2_ENCODING_REPLICATED':owner='replicated'
   elif title in ('Client-Side Erasure Coding','Handling write holes'):owner='chunks'
   elif title in ('Mixing of Encoding Types','Comparison of Encoding Types'):owner='encoding-registry'
   elif title=='FFV2_ENCODING_XOR_PARITY':owner='xor-parity'
   elif title=='FFV2_ENCODING_LINUX_MD_RAID':owner='linux-md-raid'
   elif title.startswith('Reed-Solomon Vandermonde Encoding'):owner='rs-vandermonde'
   elif title.startswith('Mojette Transform Encoding'):owner='mojette'
   else:raise ValueError(('unmapped protection mode',title))
  if h1=='New NFSv4.2 Attributes' and level==2:
   owner='layout' if title.startswith('Attribute 89:') else 'chunks';shift=1
  if h1=='Security Considerations' and level==2:
   owner='layout' if title in ('Transport Layer Security','RPCSEC_GSS and Security Services','Trusted Stateids') else 'chunks'
  if h1=='IANA Considerations' and level==2:owner='chunks'
  # The IANA preamble holds independent layout and encoding requests.
  if h1=='IANA Considerations' and level==1:
   reg=s.index("This document introduces the 'Flexible File Version 2 Layout Type\nErasure Encoding Type Registry'")
   layout_iana=s[:reg]; enc_iana=s[reg:]
   # Attribute 90 is part of the chunk protocol. Preserve the allocation value.
   row=next(l for l in layout_iana.splitlines(keepends=True) if '| 90 ' in l)
   layout_iana=layout_iana.replace(row,'').replace('allocate two attribute numbers','allocate an attribute number')
   docs['layout'].append(layout_iana)
   docs['encoding-registry'].append('# IANA Considerations {#iana-encoding-types}\n\n'+enc_iana)
   docs['chunks'].append('# IANA Considerations {#iana-chunks}\n\nThis document requests allocation of attribute 90,\nFATTR4_CHUNKED_DATA_FILE, as specified in\n{{sec-fattr4_chunked_data_file}}. The error definitions and\noperation and callback dispatch amendments in this document\nretain their assigned numeric values.\n\n')
   manifest.append({'heading':title,'owners':['layout','encoding-registry','chunks'],'sha256':hashlib.sha256(s.encode()).hexdigest()})
   continue
  if owner:
   original=s
   if shift:s=re.sub(r'^(#{1,6})(?= )',lambda m:m[1][shift:],s,count=1)
   # Each destination records a standalone security heading.
   if owner=='archive':archive.append(s)
   else:docs[owner].append(s)
   manifest.append({'heading':title,'owner':owner,'level':level,'sha256':hashlib.sha256(original.encode()).hexdigest()})
 # Definitions remain authoritative in the layout; domain terms are repeated
 # in chunks so that its consistency model can be read independently.
 docs['layout'].insert(0,source_defs)
 defs=source_defs.split('## Naming the layout type',1)[0]
 terms=re.split(r'(?m)^(?=[^\s#][^\n]*:\n\n:)',defs.split('\n',1)[1])
 selected=[s for s in terms if re.match(r'(block|shard|chunk|compare-and-swap \(CAS\)|escrow \(lock escrow, metadata-server escrow\)|write hole):',s)]
 docs['chunks'].insert(0,'# Definitions\n\n'+''.join(selected))
 docs['layout'].insert(0,source_intro)
 reqdefs='''# Definitions\n\nmetadata server:\n:  The server that manages file metadata and issues layouts.\n\ndata server:\n:  A storage device that accepts the data operations named by a layout.\n\nlayout:\n:  The information a client uses to locate and access file data\n   directly on storage devices.\n\nstripe:\n:  A group of data and redundancy shards produced by one encoding.\n   An erasure-coded stripe contains k data shards and m parity\n   shards.\n\nchunk:\n:  The protocol unit carrying data together with consistency and\n   integrity metadata.\n\n'''
 docs['requirements'].insert(0,reqdefs)
 docs['requirements'].append(source_ack)
 docs['requirements'].append('')
 # All original source prose has a destination or an explicit shared treatment.
 manifest.extend([{'heading':'Introduction','owner':'layout','treatment':'shared introductions'},
 {'heading':'Requirements Language','owner':'all','treatment':'BCP 14 boilerplate'},
 {'heading':'Definitions','owner':'layout','treatment':'domain terms duplicated in chunks'},
 {'heading':'Acknowledgments','owner':'requirements','treatment':'full attribution retained; scoped acknowledgments elsewhere'}])
 # Per-document opening and closing material.
 for k in KINDS:
  content=''.join(docs[k])
  if k!='layout':
   intro=f'# Introduction\n\nParallel NFS (pNFS) separates file metadata management from data\naccess on storage devices. This document {SCOPES[k]}.\n\n'
   if k=='requirements':intro+='This Informational document explains the design requirements.\nProtocol definitions and their implementation requirements are\nspecified in the companion Standards Track documents. References\nto those documents describe the design and do not gate publication\nof this requirements document.\n\n'
   elif k=='passthrough':intro+='The layout and device addressing are specified in\n{{'+ref('layout')+'}}. The ordinary NFS data-access\nprofile is specified in {{sec-passthrough-data-ops}}.\nThat profile does not require CHUNK operations for PASSTHROUGH.\n\n'
   else:intro+='The layout and chunk protocol are specified in\n{{'+ref('layout')+'}} and\n{{'+ref('chunks')+'}}.\n\n'
   if k in ENCODINGS:intro+='The encoding framework and registry are specified in\n{{'+ref('encoding-registry')+'}}.\n\n'
   if k in ('xor-parity','linux-md-raid'):intro+='In this document, k is the number of data shards and m is the\nnumber of parity shards in an encoded stripe.\n\n'
   content=intro+content
  # Avoid a self-reference in the chunks introduction.
  if k=='chunks':content=content.replace('The layout and chunk protocol are specified in\n{{'+ref('layout')+'}} and\n{{'+ref('chunks')+'}}.', 'The layout, device addressing, and trusted stateid binding are\nspecified in {{'+ref('layout')+'}}.')
  if k=='requirements':
   i=content.index('# Implementation Status')
   mainbody=content[:i];back=content[i:];content=mainbody+'# Security Considerations\n\nThis document records requirements and rationale and defines no\nnew wire protocol or authorization mechanism. Security requirements\nare implemented by the layout, chunk, and trusted stateid protocols\ndescribed in the companion specifications.\n\n# IANA Considerations\n\nThis document requests no IANA actions.\n\n--- back\n\n'+back
  else:
   if k=='chunks':
    # Source security subsections were promoted; place them beneath their
    # own Security Considerations parent without altering their prose.
    start=re.search(r'^##\s+Checksum Integrity Scope',content,re.M).start()
    stop=content.index('# IANA Considerations',start)
    sec=content[start:stop]
    content=content[:start]+'# Security Considerations\n\nThe access-control and transport-security requirements in\n{{'+ref('layout')+'}} apply to data operations in this document.\n\n'+sec+content[stop:]
   if k in ('encoding-registry', *ENCODINGS):
    sec='''# Security Considerations\n\nAn encoding provides redundancy against data loss. It does not\nauthenticate a writer or establish the integrity of reconstructed\ndata. The chunk checksum, authorization, and repair validation\nrequirements in {{'''+ref('chunks')+'''}} and\n{{'''+ref('layout')+'''}} apply to each encoding defined here.\nAn implementation validates the layout's geometry and bounds\nbefore allocating buffers or processing encoded data.\n\n'''
    if k=='passthrough':
     sec='''# Security Considerations\n\nPASSTHROUGH has no chunk checksum or chunk envelope. The transport\nsecurity, coupling, and access-control requirements in {{'''+ref('layout')+'''}}\napply to its ordinary READ, WRITE, and COMMIT operations. Replica\nselection does not authenticate a writer or establish the integrity\nof a replica's bytes.\n\n'''
    elif k=='encoding-registry':
     sec=sec.replace('apply to each encoding defined here.', 'apply to chunked encodings. PASSTHROUGH retains the ordinary\nNFS data-access and security rules specified by the layout.')
    if '# IANA Considerations' in content:content=content.replace('# IANA Considerations',sec+'# IANA Considerations',1)
    else:content+=sec
   if k in ENCODINGS:
    vals=VALUES[k]
    content+='# IANA Considerations\n\nThis document supplies the encoding specification for values\n'+vals+'\nin the registry established by\n{{'+ref('encoding-registry')+'}}. The registry\ndocument contains the initial assignment table.\n\n'
   content+='--- back\n\n# Acknowledgments\n{:numbered="false"}\n\nThe contributors to the original flexible file v2 layout draft\nmade these specifications possible. The full acknowledgments\nappear in {{'+ref('requirements')+'}}.\n\n'
   if k=='mojette':content+='The Mojette Transform specification was contributed by Pierre\nEvenou, drawing on the work of Nicolas Normand, Benoit Parrein,\nand the discrete geometry research group at the University of Nantes.\n\n'
  # Insert boilerplate immediately following the introduction (not in its body).
  b=blocks(content);insert=next((i for i,x in enumerate(b) if i and x[0]==1),len(b))
  b.insert(insert,[1,'Requirements Language','# Requirements Language\n\n{::boilerplate bcp14-tagged}\n\n'])
  docs[k]=''.join(x[2] for x in b)
 # Adapt local ownership statements without changing their requirements.
 editorial = {
  'layout': [
   ('In this document, the\nchunk_guard4 mechanism', 'In the chunk protocol, the\nchunk_guard4 mechanism'),
   ("The imported trusted stateid control protocol and this document's\nCB_CHUNK_REPAIR callback", "The imported trusted stateid control protocol and the\nCB_CHUNK_REPAIR callback in {{sec-CB_CHUNK_REPAIR}}"),
   ('This document also introduces\nnew operations that allow the client to roll back writes to the data\nfile.', 'The chunk protocol in {{sec-new-ops}} introduces operations that\nallow the client to roll back writes to the data file.'),
   ('This document defines one such control protocol, the TRUST_STATEID\nfamily', 'This document binds the TRUST_STATEID control protocol in\n{{I-D.haynes-nfsv4-trusted-stateids}} to the layout'),
   ("through this document's TRUST_STATEID family", 'through the trusted stateid binding in this document'),
   ('operations defined here. Their own authority and epoch checks apply;',
    'operations specified in {{sec-new-ops}}. Their own authority and\nepoch checks apply;'),
   ('defined in this document; NFSv3 and NFSv4.1 storage devices',
    'specified in {{sec-new-ops}}; NFSv3 and NFSv4.1 storage devices'),
   ('uses the new operations defined here:', 'uses the chunk operations specified in {{sec-new-ops}}:'),
   ('new NFSv4.2 operations introduced in this document.',
    'chunk operations specified in {{sec-new-ops}}.'),
   ('the IANA registry established by\n   this document)',
    'the encoding registry in {{tbl-coding-ranges}})'),
   ('encoding types this document defines fall into two groups:',
    'encoding types selected by this layout fall into two groups:'),
   ('See the individual encoding sections\n   for the mathematical constructions',
    'See the individual encoding specifications\n   for the mathematical constructions'),
  ],
  'chunks': [('encoding types defined in this document -- i.e., every',
              'encoding types named by the layout -- i.e., every')],
  'encoding-registry': [('wire format revision in this document:', 'wire format revision in the Reed-Solomon specification:'),
                        ('the chunked\nMIRRORED (see {{sec-encoding-replicated}})',
                         'the chunked\nREPLICATED (see {{sec-encoding-replicated}})')],
  'requirements': [(OLD_SCOPE_START, CONSISTENCY_SCOPE+'\nThe protocol does not'),
                   (BENCHMARK_CONTEXT, BENCHMARK_REPLACEMENT),
                   ('The CHUNK operation set in this draft', 'The CHUNK operation set in the protocol family'),
                   ('protocol that this draft defines;', 'protocol used by the layout binding;'),
                   ('described in the per-encoding sections of this document.', 'described in the encoding companion specifications.'),
                   ('in this document, performed without any change to the wire', 'described in the companion specification, performed without any change to the wire'),
                   ('hand-crafted P + Q parity rows this document defines', 'hand-crafted P + Q parity rows the encoding specifications define'),
                   ('this document defines, was benchmarked', 'the chunk specification defines, was benchmarked'),
                   ('The remaining encoders in this document', 'The remaining encoders in the family'),
('across the encoders defined in this document.',
                    'across the encoders described in the companion specifications.'),
                   ('defined in this document at low parity counts, verified by',
                    'described in the companion specifications at low parity counts, verified by')],
 }
 for filename in ('rfc8435-rewrites.json', 'control-flag-rewrites.json'):
  replacements=json.loads(Path(__file__).with_name(filename).read_text())
  for k,changes in replacements.items():editorial.setdefault(k,[]).extend(changes)
 pending=editorial;editorial={}
 for preferred,changes in pending.items():
  for old,new in changes:
   if old==new:continue
   candidates=[preferred] if old in docs[preferred] else [k for k in KINDS if old in docs[k]]
   if len(candidates)!=1:raise ValueError(('ambiguous or missing editorial source',preferred,candidates,old))
   k=candidates[0]
   editorial.setdefault(k,[]).append((old,new))
   docs[k]=docs[k].replace(old,new)
 # Protocol corrections are recorded separately from extraction edits.
 protocol=json.loads(Path(__file__).with_name('loose-chunks-rewrites.json').read_text())
 for k,changes in protocol.items():
  for old,new in changes:
   if old not in docs[k]:raise ValueError(('missing protocol source',k,old))
   docs[k]=docs[k].replace(old,new)
 spec=importlib.util.spec_from_file_location('independent_codecs',Path(__file__).with_name('independent-codecs.py'))
 independent=importlib.util.module_from_spec(spec);spec.loader.exec_module(independent)
 track=independent.transform(docs,manifest)
 # Corrections to relocated consuming-protocol bindings are a separately
 # recorded change after the ownership migration.
 binding_protocol=json.loads(Path(__file__).with_name('encoding-binding-corrections.json').read_text())
 for k,changes in binding_protocol.items():
  for old,new in changes:
   if old not in docs[k]:raise ValueError(('missing binding correction source',k,old))
   docs[k]=docs[k].replace(old,new)
 # Implementation feedback can clarify the extracted protocol independently
 # of the ownership migration. Keep those changes replayable and explicit.
 implementation=json.loads(Path(__file__).with_name('implementation-clarifications.json').read_text())
 for k,changes in implementation.items():
  for old,new in changes:
   if old not in docs[k]:raise ValueError(('missing implementation clarification source',k,old))
   docs[k]=docs[k].replace(old,new)
 # Present the consistency boundary before protocol mechanisms. The
 # detailed discussion remains in Motivation, following this summary.
 for k in CORE_SCOPES:
  if k=='requirements':
   assert docs[k].count(CONSISTENCY_SCOPE+'\n')==1
   docs[k]=docs[k].replace(CONSISTENCY_SCOPE+'\n','',1)
  opening,rest=docs[k].split('# Introduction\n\n',1)
  lead,rest=rest.split('\n\n',1)
  docs[k]=opening+'# Introduction\n\n'+lead+'\n\n'+CONSISTENCY_SCOPE+'\n'+rest
 for k in ('layout','chunks'):
  note='# XDR Assembly\n\nThe layout and chunk declarations are interdependent. Extract the\nsentinel-marked declarations from both {{'+ref('layout')+'}} and\n{{'+ref('chunks')+'}} and insert them into the appropriate\nparts of the NFSv4.2 XDR in {{RFC7863}}. Order declarations by their\ntype dependencies before compilation; concatenating either draft\nto the base file is insufficient. The operation and callback\ndispatch blocks amend existing unions rather than define new ones.\nThe trusted stateid protocol supplies its own declarations and\ndispatch amendments in {{I-D.haynes-nfsv4-trusted-stateids}}.\n\n'
  note=note.replace('{{'+ref(k)+'}}', 'this document')
  docs[k]=docs[k].replace('--- back\n',note+'--- back\n',1)
 # The aggregate initial registration table points to the owning specifications.
 rows=docs['encoding-registry'].splitlines(keepends=True)
 for i,line in enumerate(rows):
  if '| FFV2_ENCODING_' not in line or 'RFCTBD10' not in line:continue
  if 'MOJETTE' in line:authority='mojette'
  elif 'RS_VANDERMONDE' in line:authority='rs-vandermonde'
  elif 'PASSTHROUGH' in line:authority='passthrough'
  elif 'REPLICATED' in line:authority='replicated'
  elif 'XOR_PARITY' in line:authority='xor-parity'
  elif 'LINUX_MD_RAID' in line:authority='linux-md-raid'
  else:raise ValueError(('unmapped encoding registration',line))
  rows[i]=line.replace('RFCTBD10','{{'+ref(authority)+'}}' if authority else 'This document')
 docs['encoding-registry']=''.join(rows)
 # Make the chunk-owned allocation requests explicit in its IANA section.
 opnames=re.findall(r'OP_(CHUNK_[A-Z_]+)\s*=\s*(\d+)',text)
 errors=re.findall(r'NFS4ERR_([A-Z_]+)\s*=\s*(\d{5})',text)
 def table(title,entries):
  result='## '+title+'\n\n| Name | Value |\n| --- | ---: |\n'
  for name,value in dict(entries).items():result+='| '+name+' | '+value+' |\n'
  return result+'\n'
 extra='IANA is requested to allocate the following values in the\nNFSv4 operation, callback operation, and error registries.\n\n'
 extra+=table('Operation Assignments',[('OP_'+n,v) for n,v in opnames])
 extra+=table('Callback Operation Assignment',[('OP_CB_CHUNK_REPAIR','16')])
 extra+=table('Error Assignments',[('NFS4ERR_'+n,v) for n,v in errors])
 pos=docs['chunks'].index('##  Checksum Algorithm Registry')
 docs['chunks']=docs['chunks'][:pos]+extra+docs['chunks'][pos:]
 # Build a unique owner map; repeated terminology uses the layout authority.
 owners={};positions={};numbermaps={}
 for k in KINDS:
  counts=[0]*6; appendix=False; mapping={}
  for level,title,s in blocks(docs[k]):
   if not level:continue
   numbered=not re.match(r'^#+[^\n]*\n\{:[^\n]*numbered="false"',s)
   if numbered:
    counts[level-1]+=1
    for j in range(level,6):counts[j]=0
    section='.'.join(str(v) for v in counts[:level])
   else:section=None
   for a in anchors(s):
    mapping[a]=section
    if a not in owners or k=='layout':owners[a]=k
  numbermaps[k]=mapping
 # Fix section references after moving the target. Section-qualified citations
 # preserve precision while avoiding unpublished-reference network lookups.
 for k in KINDS:
  local=set(anchors(docs[k]));external=set()
  def xref(m):
   token=m[1].strip(); opt=token.startswith('?');token=token.lstrip('?!')
   if token in local:return m[0]
   if token in owners:
    target=owners[token];external.add(target)
    n=numbermaps[target][token]
    return '{{'+(('Section '+n+' of ') if n else '')+ref(target)+'}}'
   return m[0]
  docs[k]=re.sub(r'\{\{([^{}]+)\}\}',xref,docs[k])
  # The IANA registry's aggregate table identifies each specification's ownership.
  if k=='encoding-registry':
   docs[k]=docs[k].replace('This document defines seven encoding types:', 'The following specifications define the seven initial encoding types:')
  # References in acknowledgments and appendices are background.
  ack=docs[k].find('# Acknowledgments')
  main=docs[k][:ack] if ack>=0 else docs[k]
  refs_used=set(re.findall(r'(?:I-D\.[\w.-]+|RFC\d+)\b',docs[k]))
  refs_used.update(t for t in front['informative'] if re.search(r'\{\{[?!]?'+re.escape(t)+r'\}\}',docs[k]))
  nf={};inf={}
  for tag in refs_used:
   if tag==ref(k):continue
   definition=front.get('normative',{}).get(tag,front.get('informative',{}).get(tag))
   family=next((v for v in KINDS if tag==ref(v)),None)
   if family:
    definition={'title':TITLES[family],'author':[{'ins':'T. Haynes','name':'Thomas Haynes'}], 'seriesinfo':{'Internet-Draft':draft(family)+'-00'}, 'date':'2026-12-23', 'target':'https://github.com/loghyr/'+repo(family)}
   if family:definition['display']={'requirements':'REQUIREMENTS','layout':'BASE','chunks':'CHUNKS','encoding-registry':'ENCODINGS','rs-vandermonde':'RS','mojette':'MOJETTE','passthrough':'PASSTHROUGH','replicated':'REPLICATED','xor-parity':'XOR','linux-md-raid':'LINUX-MD'}[family]
   if tag=='I-D.haynes-nfsv4-trusted-stateids':
    definition=copy.deepcopy(definition)
    definition['target']='https://github.com/loghyr/trusted-stateids'
   normative=(tag in front['normative'] or family is not None or '{{!'+tag+'}}' in docs[k])
   if (k=='requirements' and tag.startswith('I-D.')) or (family and tag not in main):normative=False
   # V2 defines its own behavior; remaining v1 references are background.
   if tag=='RFC8435':normative=False
   # The layout still requires NFSv3 access and COMMIT semantics even
   # though the PASSTHROUGH encoding definition has moved.
   if tag=='RFC1813' and k=='layout':normative=True
   # Requirements records rationale; protocol dependencies retain their
   # own normative classification.
   if tag.endswith('-requirements'):normative=False
   if tag=='I-D.haynes-nfsv4-flexfiles-v2-proxy-server':normative=False
   if tag=='I-D.haynes-nfsv4-flexfiles-v2-delta-writes' and k=='chunks':normative=False
   if k=='encoding-registry' and family in ENCODINGS:normative=False
   stem=tag.replace('I-D.','draft-',1)
   if stem in release['revisions']:
    if definition is None:
     title='Proxy-Driven Server for Flexible Files Version 2' if tag.endswith('-proxy-server') else 'Delta-Write Extension for the Flexible File Version 2 Layout Type'
     definition={'title':title,'author':[{'ins':'T. Haynes','name':'Thomas Haynes'}]}
    definition=copy.deepcopy(definition)
    version=stem+'-'+release['revisions'][stem]
    definition['seriesinfo']={'Internet-Draft':version}
    definition['date']=release['date']
    definition['target']='https://datatracker.ietf.org/doc/html/'+version
   (nf if normative else inf)[tag]=definition
  f=copy.deepcopy(front)
  f.update(title=TITLES[k],abbrev=ABBREVS[k],docname=draft(k)+'-latest',category='info' if k=='requirements' else 'std',consensus=False,submissiontype='IETF',area='Web and Internet Transport',date='DATE')
  f['venue']['github']='loghyr/'+repo(k)
  if k=='layout':
   f['venue']['github']='ietf-wg-nfsv4/flexfiles-v2'
   f['consensus']=front.get('consensus',False)
  f['venue'].pop('latest',None)
  for author in f.get('author',[]):
   if 'organization' in author:author['org']=author.pop('organization')
  f['normative']={x:nf[x] for x in sorted(nf)};f['informative']={x:inf[x] for x in sorted(inf)}
  header=yaml.safe_dump(f,sort_keys=False,allow_unicode=False,width=75).replace('date: DATE','date: {DATE}')
  intro='--- abstract\n\nThis document '+SCOPES[k]+'.\nIt is part of a family of specifications extending Parallel NFS\n(pNFS), which separates metadata management from data access.\n\n--- note_Note_to_Readers\n\nThis is an individual submission and does not reflect Working Group\nconsensus. Source and discussion information appear above.\n\n--- middle\n\n'
  if k in ('encoding-registry', *ENCODINGS):
   intro=intro.replace('It is part of a family of specifications extending Parallel NFS\n(pNFS), which separates metadata management from data access.\n','')
  if k in CORE_SCOPES:
   intro=intro.replace('--- note_Note_to_Readers', CONSISTENCY_SCOPE+'\n--- note_Note_to_Readers',1)
  if k=='layout':
   note='''# Document Split {#sec-document-split}
{:numbered="false" removeInRFC="true"}

This document continues draft-haynes-nfsv4-flexfiles-v2 and its
revision history. Revision -10 retains the layout type, device
addressing, coupling bindings, striping, and layout lifecycle.
Requirements, the trusted stateid control protocol, chunk substrate,
encoding framework and registry, and individual encoding definitions
are specified in companion documents. Earlier monolithic revisions
remain available in the draft archive and source history.

'''
   docs[k]=docs[k].replace('# Acknowledgments',note+'# Acknowledgments',1)
  out=dest/(repo(k)+suffix);out.mkdir(exist_ok=True)
  # Trim existing source trailing whitespace without changing code tokens.
  result='---\n'+header+'\n'+intro+re.sub(r'\{\{[?!]([^{}]+)\}\}',r'{{\1}}',docs[k])
  for pattern,replacement in publication_rules:result=re.sub(pattern,replacement,result,flags=re.I)
  result='\n'.join(l.rstrip() for l in result.splitlines()).rstrip()+'\n'
  (out/(draft(k)+'.md')).write_text(result)
  provenance={'source':'draft-haynes-nfsv4-flexfiles-v2.md','source_commit':'c3bf1ac8c101','source_sha256':hashlib.sha256(text.encode()).hexdigest(),'document':draft(k),'editorial_rewrites':editorial.get(k,[]),'publication_wording_rules':publication_rules,'sections':[m for m in manifest if m.get('owner') in (k,'all') or k in m.get('owners',[])]}
  if protocol.get(k):provenance['protocol_rewrites']=protocol[k]
  provenance['independent_track_rewrites']=track['rewrites']
  provenance['binding_moves']=track['moves']
  if binding_protocol.get(k):provenance['binding_protocol_rewrites']=binding_protocol[k]
  if implementation.get(k):provenance['implementation_rewrites']=implementation[k]
  (out/'SOURCE-MAP.json').write_text(json.dumps(provenance,indent=2)+'\n')
 req=dest/(repo('requirements')+suffix)
 (req/'ENCODING-TRACK-MAP.json').write_text(json.dumps(track,indent=2)+'\n')
 (req/'DESIGN-NOTES.md').write_text(('# Archived working-group concern notes\n\nHistorical author notes from the source draft; not part of the\nproposed Internet-Drafts and not a statement of working-group consensus.\n\n'+''.join(archive)).rstrip()+'\n')
 (req/'split-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 print('Extracted',len(KINDS),'drafts;',len(manifest),'source sections accounted for')

if __name__=='__main__':main()
