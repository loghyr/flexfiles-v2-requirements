#!/usr/bin/env python3
"""Verify the split against its source and compare text/PDF page counts.

Usage: python3 tools/check-family.py ROOT --source PARENT.md
Use --work-suffix=-split-12 for extraction worktrees.
"""
import argparse
import collections
import hashlib
import json
import re
import subprocess
from pathlib import Path

KINDS=('requirements','layout','chunks','encoding-registry','rs-vandermonde','mojette',
       'passthrough','replicated','xor-parity','linux-md-raid')


def xdr(text):
 return collections.Counter(re.sub(r'^\s*/// ?', '',line) for line in text.splitlines()
  if re.match(r'^\s*///',line) and re.sub(r'^\s*/// ?', '',line).strip())


def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('root',type=Path);ap.add_argument('--source',type=Path,required=True)
 ap.add_argument('--work-suffix',default='')
 ap.add_argument('--source-revision',default='c3bf1ac8c101',help='read the recorded monolithic revision with git show')
 args=ap.parse_args()
 source=args.source.read_text()
 if args.source_revision:
  source=subprocess.check_output(['git','show',args.source_revision+':'+args.source.name],cwd=args.source.parent,text=True)
 rules=json.loads(Path(__file__).with_name('publication-wording.json').read_text())
 combined=collections.Counter(); errors=[];total=0
 for kind in KINDS:
  name='flexfiles-v2' if kind=='layout' else 'flexfiles-v2-'+kind;repo=args.root/(name+args.work_suffix)
  draft=repo/('draft-haynes-nfsv4-'+name+'.md');s=draft.read_text()
  manifest=json.loads((repo/'SOURCE-MAP.json').read_text())
  if hashlib.sha256(source.encode()).hexdigest()!=manifest['source_sha256']:
   errors.append(name+': source differs from recorded extraction revision')
  combined+=xdr(s)
  subprocess.run(['python3',str(repo/'tools/check-source.py'),str(draft)],check=True)
  if kind=='requirements':
   norm=s.split('normative:\n',1)[1].split('informative:\n',1)[0]
   if re.search(r'^  I-D\.',norm,re.M):errors.append('requirements has a normative draft dependency')
  txt=draft.with_suffix('.txt');pdf=draft.with_suffix('.pdf')
  if txt.exists() and pdf.exists():
   pages=max(map(int,re.findall(r'\[Page (\d+)\]',txt.read_text())))
   info=subprocess.check_output(['pdfinfo',str(pdf)],text=True)
   pdfpages=int(re.search(r'^Pages:\s+(\d+)',info,re.M)[1])
   if pages!=pdfpages:errors.append(name+': inconsistent text/PDF pages')
   total+=pages;print(name+': '+str(pages)+' RFC pages')
 # Every source paragraph survives after recorded ownership rewrites, apart
 # from the four explicitly reshaped IANA paragraphs/tables.
 def normalize(part):
  for pattern,replacement in rules:part=re.sub(pattern,replacement,part,flags=re.I)
  part=re.sub(r'\{\{[^{}]+\}\}', '<REF>', part)
  part=re.sub(r'(?m)^#+ .*?(?:\n|$)|^--- back(?:\n|$)|^\{:[^\n]+\}(?:\n|$)', '', part)
  return re.sub(r'\s+', ' ', part).strip()
 expected=source.split('--- middle\n',1)[1]
 actual=[]
 for kind in KINDS:
  name='flexfiles-v2' if kind=='layout' else 'flexfiles-v2-'+kind
  repo=args.root/(name+args.work_suffix)
  manifest=json.loads((repo/'SOURCE-MAP.json').read_text())
  for oldtext,newtext in manifest.get('editorial_rewrites',[]):
   expected=expected.replace(oldtext,newtext)
  actual.append(next(repo.glob('draft-*.md')).read_text().split('--- middle\n',1)[1])
 for kind in KINDS:
  name='flexfiles-v2' if kind=='layout' else 'flexfiles-v2-'+kind
  repo=args.root/(name+args.work_suffix)
  manifest=json.loads((repo/'SOURCE-MAP.json').read_text())
  for oldtext,newtext in manifest.get('protocol_rewrites',[]):
   expected=expected.replace(oldtext,newtext)
 # Cross-owner rewrites form one ordered migration, not one application per
 # document. Their destination text may now live in the Proxy companion.
 manifest=json.loads((args.root/('flexfiles-v2-requirements'+args.work_suffix)/'SOURCE-MAP.json').read_text())
 for oldtext,newtext in manifest.get('independent_track_rewrites',[]):
  expected=expected.replace(oldtext,newtext)
 for kind in KINDS:
  name='flexfiles-v2' if kind=='layout' else 'flexfiles-v2-'+kind
  manifest=json.loads((args.root/(name+args.work_suffix)/'SOURCE-MAP.json').read_text())
  for oldtext,newtext in manifest.get('binding_protocol_rewrites',[]):
   expected=expected.replace(oldtext,newtext)
  for oldtext,newtext in manifest.get('implementation_rewrites',[]):
   expected=expected.replace(oldtext,newtext)
 companion=args.root/('flexfiles-v2-proxy-server'+args.work_suffix)/'draft-haynes-nfsv4-flexfiles-v2-proxy-server.md'
 actual.append(companion.read_text().split('--- middle\n',1)[1])
 actual.append((args.root/('flexfiles-v2-requirements'+args.work_suffix)/'DESIGN-NOTES.md').read_text())
 def paragraphs(text):
  return collections.Counter(normalize(x) for x in text.split('\n\n') if normalize(x))
 missing=paragraphs(expected)-paragraphs('\n\n'.join(actual))
 exceptions=('This document requests IANA to allocate two attribute numbers',
  '| Attribute Number | Attribute Name', 'This document defines seven encoding types:',
  '| Encoding Type Name | Value | RFC')
 for part,count in missing.items():
  if not any(part.startswith(prefix) for prefix in exceptions):
   errors.append('source paragraph missing: '+part[:160])
 print('Source paragraph coverage checked; '+str(sum(missing.values()))+' IANA paragraphs reshaped')
 old=xdr(source)
 if old!=combined:
  errors.append('XDR differs: missing '+str(old-combined)+'; added '+str(combined-old))
 if errors:print('\n'.join(errors));return 1
 print('All '+str(sum(old.values()))+' nonblank XDR lines preserved; '+str(len(KINDS))+'-draft total '+str(total)+' pages')
 return 0


if __name__=='__main__':raise SystemExit(main())
