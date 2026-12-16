"""Inventário independente de folhas documentais para conciliação com candidatos e revisão.
Esta prova cobre material textual estruturado nos ZIPs, NÃO auditoria mecânica humana.
"""
import argparse
import collections
import json
import zipfile
from pathlib import Path
from extrair_exaustivo_privado import CODES, MEDIA_TYPES, METADATA_KEYS, render_string

KEYS=('entries','entry','items','rows','footnotes','headerEntries','footerEntries',
      'text','description','colLabels','caption')

def leaves(node,active=False):
    if isinstance(node,str):
        if active and node.strip():yield render_string(node)
    elif isinstance(node,list):
        for v in node:yield from leaves(v,active)
    elif isinstance(node,dict):
        if isinstance(node.get('type'),str) and node['type'] in MEDIA_TYPES:return
        for k,v in node.items():
            if k in KEYS:
                yield from leaves(v,True)
            elif k in ('data','sections'):
                yield from leaves(v,False)
            elif k in ('sections','data','cells','row','entriesHigherLevel','formula','effect','result','roll','rules','nestedEntries'):
                yield from leaves(v,active)
            elif isinstance(v,(dict,list)) and k not in METADATA_KEYS and k not in ('colStyles','style','styles','display','renderCompact','href','image','images','img','width','height','parent','owner'):
                yield from leaves(v,active)

def output_strings(node):
    if isinstance(node,str):yield node
    elif isinstance(node,list):
        for v in node:yield from output_strings(v)
    elif isinstance(node,dict):
        for v in node.values():yield from output_strings(v)

def audit(zips,out,review):
    report={}
    for code,p in zips.items():
        with zipfile.ZipFile(p) as z:
            src=[]
            for ln in z.open('registros.jsonl'):
                r=json.loads(ln)
                if r.get('partition')=='livro_composto':src.extend(leaves(r['data']['bookData']))
        dest=json.loads((Path(out)/(code+'.json')).read_text())+json.loads((Path(review)/(code+'-revisar.json')).read_text())
        present=set(output_strings(dest))
        miss=collections.Counter(s for s in src if s not in present)
        report[code]={'folhas_textuais_origem':len(src),'folhas_distintas_origem':len(set(src)),
                      'folhas_sem_representacao':sum(miss.values()),
                      'exemplos_faltantes':list(miss)[:12]}
    return report

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--zip-dir',type=Path,required=True);a.add_argument('--output',type=Path,required=True);a.add_argument('--review-dir',type=Path,required=True);args=a.parse_args()
    z={}
    for c in CODES:
        matches=list(args.zip_dir.glob(c+'-*.zip'))
        if len(matches)!=1:raise ValueError('ZIP ambíguo '+c)
        z[c]=matches[0]
    print(json.dumps(audit(z,args.output,args.review_dir),ensure_ascii=False,indent=2))