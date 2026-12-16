#!/usr/bin/env python3
"""Substitui apenas placeholders {=nome} com valor ESCALAR no próprio registro.

Não faz interpolação de {{item.*}}, _copy ou parâmetros de outra edição.
Os originais e os recibos são conservados privadamente; nunca homologa efeitos.
"""
from __future__ import annotations
from collections import Counter
from pathlib import Path
import argparse
import json
import re
from hashlib import sha256
from extrair_exaustivo_privado import CODES

VARIABLE=re.compile(r'\{=([A-Za-z][\w]*)\}')


def fill(item):
    if not isinstance(item.get('regra'),dict):return item,[]
    raw=item['regra'];receipts=[]
    def change(node,path):
        if isinstance(node,str):
            def replace(m):
                key=m.group(1)
                if key in raw and type(raw[key]) in (int,float,str):
                    val=str(raw[key])
                    receipts.append({'campo':path,'parametro':key,
                                     'valor_hash':sha256(val.encode()).hexdigest(),
                                     'antes_hash':sha256(m.group().encode()).hexdigest()})
                    return val
                return m.group()
            return VARIABLE.sub(replace,node)
        if isinstance(node,list):return [change(x,path+'/'+str(i)) for i,x in enumerate(node)]
        if isinstance(node,dict):return {k:change(v,path+'/'+k) for k,v in node.items()}
        return node
    converted={**item,'regra':change(raw,'$/regra')}
    return converted,receipts


def run(indir,outdir,auditdir,codes=CODES):
    indir,outdir,auditdir=map(Path,(indir,outdir,auditdir))
    if len({x.resolve() for x in (indir,outdir,auditdir)})!=3:raise ValueError('Separar os três diretórios')
    outdir.mkdir(parents=True,exist_ok=True);auditdir.mkdir(parents=True,exist_ok=True)
    summary={}
    for code in codes:
        items=json.loads((indir/(code+'.json')).read_text(encoding='utf8'))
        revised=[];proof=[];counts=Counter()
        for item in items:
            transformed,changes=fill(item)
            revised.append(transformed)
            counts['registros_examinados']+=1
            counts['parametros_preenchidos']+=len(changes)
            counts['registros_com_interpolacao_local']+=int(bool(changes))
            if changes:
                proof.append({'registro_nome':item.get('nome'),
                              'registro_hash_anterior':sha256(json.dumps(item,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),
                              'registro_hash_atual':sha256(json.dumps(transformed,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),
                              'alteracoes':changes})
        (outdir/(code+'.json')).write_text(json.dumps(revised,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        (auditdir/(code+'-interpolacoes.json')).write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        summary[code]=dict(counts)
    (auditdir/'relatorio-interpolacoes.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return summary


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--audit',type=Path,required=True)
    a=p.parse_args();print(json.dumps(run(a.input,a.out,a.audit),ensure_ascii=False,indent=2))