"""Fecha somente registros sem corpo de regra; conserva integralmente os demais.

Não usa palavras-chave para provar ausência de regra. Conteúdo misto, procedural
ou tabelar continua sujeito a revisão semântica individual.
"""
import argparse
from collections import Counter
from pathlib import Path
import json
from extrair_exaustivo_privado import CODES

SAFE_KEYS={'name','caption','type','shortName'}

def split(rows):
    closed=[];pending=[]
    for row in rows:
        value=row.get('regra')
        if isinstance(value,dict) and set(value) <= SAFE_KEYS:
            closed.append({'decisao':'sem_corpo_documental_no_registro',
                           'fundamento':'apenas_campos_de_identificacao',
                           'item_original':row})
        else:pending.append(row)
    if len(closed)+len(pending)!=len(rows):raise ValueError('perda de registros')
    return pending,closed

def run(review,out,books=None):
    review=Path(review);out=Path(out)
    if review.resolve()==out.resolve():raise ValueError('usar pastas separadas')
    out.mkdir(parents=True,exist_ok=True)
    totals={}
    for code in books or CODES:
        rows=json.loads((review/f'{code}-revisar.json').read_text())
        pending,closed=split(rows)
        (out/f'{code}-restantes.json').write_text(json.dumps(pending,ensure_ascii=False,indent=2)+'\n')
        (out/f'{code}-sem-corpo.json').write_text(json.dumps(closed,ensure_ascii=False,indent=2)+'\n')
        totals[code]={'inicial':len(rows),'sem_corpo':len(closed),
                      'pendentes':len(pending),'perdas':0,
                      'validacao_semantica_integral':False}
    (out/'relatorio.json').write_text(json.dumps(totals,ensure_ascii=False,indent=2)+'\n')
    return totals

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--review-dir',type=Path,required=True)
    a.add_argument('--out',type=Path,required=True)
    args=a.parse_args()
    print(json.dumps(run(args.review_dir,args.out),ensure_ascii=False))
