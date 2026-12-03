#!/usr/bin/env python3
"""Build an installable ZIP using runtime files only. Requires Python 3.8+."""
import argparse, hashlib, re, zipfile, json, html
from pathlib import Path
parser=argparse.ArgumentParser()
parser.add_argument('--source',type=Path)
parser.add_argument('--output',type=Path,default=Path('dist'))
parser.add_argument('--version',required=True)
parser.add_argument('--product',choices=['widget','editorial'],default='widget')
a=parser.parse_args();version=a.version
if not re.fullmatch(r'\d+\.\d+\.\d+',version):raise SystemExit('A stable x.y.z version is required')
slug='grid-accessibility-toolbar' if a.product=='widget' else 'grid-editorial-tools'
root=(a.source or (Path(__file__).resolve().parents[1] / slug)).resolve()
name='GRID Accessibility Widget' if a.product=='widget' else 'GRID Editorial Tools'
tag_prefix='v' if a.product=='widget' else 'editorial-v'
main=(root/(slug+'.php')).read_text()
for pattern in [r'\* Version:\s*([\d.]+)',r"const VERSION = '([\d.]+)'"]:
 match=re.search(pattern,main)
 if not match or match.group(1)!=version:raise SystemExit('Plugin version does not match release version')
if not re.search(r'^Stable tag:\s*'+re.escape(version)+r'\s*$',(root/'readme.txt').read_text(),re.M):raise SystemExit('Readme stable tag does not match release')
allowed=[slug+'.php','readme.txt','LICENSE.txt','THIRD-PARTY-NOTICES.txt','assets','includes','vendor']
files=[]
for entry_name in allowed:
 p=root/entry_name
 if not p.exists():raise SystemExit('Missing runtime path: '+name)
 files.extend([p] if p.is_file() else sorted(q for q in p.rglob('*') if q.is_file()))
for p in files:
 rel=p.relative_to(root)
 if p.is_symlink() or any(x.startswith('.') for x in rel.parts):raise SystemExit('Unexpected runtime path: '+str(rel))
 b=p.read_bytes()
 if re.search(rb'github_pat_[A-Za-z0-9_]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',b):raise SystemExit('Potential secret in: '+str(rel))
a.output.mkdir(parents=True,exist_ok=True);target=a.output/(slug+'-'+version+'.zip')
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p in files:
  entry = zipfile.ZipInfo(slug + '/' + p.relative_to(root).as_posix())
  entry.create_system = 3
  entry.external_attr = 0o100644 << 16
  z.writestr(entry, p.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
with zipfile.ZipFile(target) as z:
 assert z.testzip() is None
 assert len(z.namelist())==len(files)
 for p in files:assert z.read(slug+'/'+str(p.relative_to(root)))==p.read_bytes()
digest=hashlib.sha256(target.read_bytes()).hexdigest()
(a.output/'SHA256SUMS.txt').write_text(digest+'  '+target.name+'\n')
print(target.name, 'files='+str(len(files)), 'sha256='+digest)

minimum_wp=re.search(r'\* Requires at least:\s*([^\n]+)',main).group(1).strip()
minimum_php=re.search(r'\* Requires PHP:\s*([^\n]+)',main).group(1).strip()
notes=(root/'RELEASE-NOTES.md').read_text() if (root/'RELEASE-NOTES.md').exists() else 'Published stable plugin release.'
metadata={'name':name,'slug':slug,'version':version,'homepage':'https://github.com/grid-arendal/wordpress','author':'GRID-Arendal','author_homepage':'https://www.grida.no/','requires':minimum_wp,'requires_php':minimum_php,'download_url':'https://github.com/grid-arendal/wordpress/releases/download/'+tag_prefix+version+'/'+target.name,'sha256':digest,'sections':{'description':'<p>Independent GRID-Arendal '+a.product+' plugin. Configure and update this product separately.</p>','changelog':'<p>'+html.escape(notes).replace('\n','<br>')+'</p>'}}
(a.output/'updates.json').write_text(json.dumps(metadata,indent=2)+'\n')
