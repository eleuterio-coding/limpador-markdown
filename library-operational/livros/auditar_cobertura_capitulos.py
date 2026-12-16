"""Auditoria independente de representacao textual dos capitulos nos seis ZIPs.

Confronta TODA folha de conteudo textual estruturado do livro com os candidatos
e a fila de revisao. Nao implica certificacao semantica nem homologacao mecanica.
"""
import argparse
import collections
import json
import zipfile
from pathlib import Path
from extrair_regras_cruas_privadas import CODES, MEDIA_TYPES, plain

CONTENT=('entries','entry','items','rows','footnotes','headerEntries',
         'footerEntries','text','description','colLabels','caption')
IGNORE=('colStyles','style','styles','display','renderCompact','href',
        'image','images','img','width','height','parent','owner',
        'source','page','id','credit','by','path')

def folhas(node, active=False):
    if isinstance(node,str):
        if active and node.strip():yield plain(node)
    elif isinstance(node,list):
        for value in node:yield from folhas(value,active)
    elif isinstance(node,dict):
        kind=node.get('type')
        if isinstance(kind,str) and kind in MEDIA_TYPES:return
        for key,value in node.items():
            if key in CONTENT:yield from folhas(value,True)
            elif key in ('data','sections','cells','row','result','effect','roll',
                         'formula','rules','nestedEntries'):
                yield from folhas(value,active)
            elif key not in IGNORE and isinstance(value,(dict,list)):
                yield from folhas(value,active)

def textos(node):
    if isinstance(node,str):yield node
    elif isinstance(node,list):
        for x in node:yield from textos(x)
    elif isinstance(node,dict):
        for x in node.values():yield from textos(x)

def auditoria(fontes,saida,pendencias):
    relatorio={}
    for codigo,arquivo in fontes.items():
        with zipfile.ZipFile(arquivo) as z:
            originais=[]
            for linha in z.open('registros.jsonl'):
                registro=json.loads(linha)
                if registro.get('partition')=='livro_composto':
                    originais.extend(folhas(registro['data'].get('bookData',[])))
        out=json.loads((Path(saida)/(codigo+'.json')).read_text(encoding='utf8'))
        revisao=json.loads((Path(pendencias)/(codigo+'-revisar.json')).read_text(encoding='utf8'))
        presentes=set(textos(out+revisao))
        faltando=collections.Counter(x for x in originais if x not in presentes)
        relatorio[codigo]={
            'folhas_textuais_de_capitulo':len(originais),
            'folhas_distintas':len(set(originais)),
            'nao_representadas':sum(faltando.values()),
            'cobertura_textual_sem_perdas':not bool(faltando),
            'integralmente_homologado':False
        }
    return relatorio

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--zip-dir',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--review-dir',type=Path,required=True)
    args=p.parse_args()
    sources={}
    for code in CODES:
        found=list(args.zip_dir.glob(code+'-*.zip'))
        if len(found)!=1:p.error(code+': fonte ambigua ou ausente')
        sources[code]=found[0]
    report=auditoria(sources,args.output,args.review_dir)
    print(json.dumps(report,ensure_ascii=False,indent=2))
    if any(x['nao_representadas'] for x in report.values()):raise SystemExit(2)

if __name__=='__main__':main()
