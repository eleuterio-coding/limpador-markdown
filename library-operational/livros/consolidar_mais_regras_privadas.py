#!/usr/bin/env python3
"""Admite tabelas, mecânicas e procedimentos da fila de revisão como CANDIDATOS.

Preserva integralmente os originais e gera inventário com decisão rastreável.
Classificar por marcadores explícitos NÃO significa homologar semanticamente;
textos incertos continuam na fila privada de revisão.
"""
from __future__ import annotations
import argparse
from collections import Counter
from pathlib import Path
from hashlib import sha256
import json
from extrair_exaustivo_privado import CODES
from auditar_semantica_unitaria_privada import digest

PROMOTE={'mecanica_candidata','procedimento_candidato','tabela_consultiva_ou_mecanica'}
TERMINAL={'somente_identificador'}
DENIED={'source','page','originalPage','referenceSources','otherSources','additionalSources','srd',
        'srd52','basicRules','basicRules2024','url','href','_copy','_versions'}


def sanitize_export(node):
    """Retira referências documentais mesmo quando embutidas em heranças.

    O original completo permanece somente na auditoria privada.
    """
    if isinstance(node,list):return [sanitize_export(x) for x in node]
    if isinstance(node,dict):
        return {k:sanitize_export(v) for k,v in node.items()
                if (k not in DENIED and not k.startswith('_') and
                    not k.lower().endswith('source') and not k.lower().endswith('page'))}
    return node


def reject_metadata(node,path='$'):
    if isinstance(node,list):
        for i,x in enumerate(node):yield from reject_metadata(x,path+'/'+str(i))
    elif isinstance(node,dict):
        for key,v in node.items():
            if (key in DENIED or key.startswith('_') or key.lower().endswith('source') or key.lower().endswith('page')):
                yield path+'/'+key
            yield from reject_metadata(v,path+'/'+key)


def main_process(baseline,pending,decisions,output,private,codes=CODES):
    baseline,pending,decisions,output,private=map(Path,(baseline,pending,decisions,output,private))
    if output.resolve() in (baseline.resolve(),pending.resolve(),private.resolve()):raise ValueError('Saída isolada obrigatória')
    output.mkdir(parents=True,exist_ok=True);private.mkdir(parents=True,exist_ok=True)
    totals={}
    for code in codes:
        originals=json.loads((baseline/(code+'.json')).read_text(encoding='utf8'))
        to_review=json.loads((pending/(code+'-revisar.json')).read_text(encoding='utf8'))
        decisions_pending=json.loads((decisions/(code+'-pendente-analise.json')).read_text(encoding='utf8'))
        mapping={x['digest']:x for x in decisions_pending}
        if len(mapping)!=len(to_review):raise ValueError('Falta decisão para pendente: '+code)
        seen={digest(item) for item in originals};statistics=Counter();new=[];still=[];closed=[];changes=[]
        for item in to_review:
            d=digest(item)
            if d not in mapping:raise ValueError('Registro sem análise')
            analysis=mapping[d]['decisao']
            nature=analysis['natureza_detectada']
            if nature in PROMOTE:
                if d in seen:raise ValueError('Item repetido no conjunto de regras')
                seen.add(d);new.append(item)
                action='admitida_como_candidata_nao_homologada'
                changes.append({'hash':d,'decisao':action,'tipo':nature})
            elif nature in TERMINAL:
                if not (isinstance(item.get('regra'),dict) and
                        set(item['regra'])<={'name','caption','type','shortName','chapter'}):
                    raise ValueError('Fechamento sem corpo sem critério estrito')
                closed.append(item)
                action='somente_identificador_sem_regra'
                changes.append({'hash':d,'decisao':action,'tipo':nature})
            else:
                still.append(item)
                action='revisao_semantica_indispensavel'
            statistics[action]+=1
        final=sanitize_export(originals+new)
        leaks=list(reject_metadata(final))
        if leaks:raise ValueError('Metadado documental na saída: '+repr(leaks[:5]))
        if len(final)!=len(originals)+len(new):raise ValueError('Perda de candidatos')
        if len(to_review)!=len(new)+len(still)+len(closed):raise ValueError('Perda na revisão')
        (output/(code+'.json')).write_text(json.dumps(final,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        (private/(code+'-pendentes-restantes.json')).write_text(json.dumps(still,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        (private/(code+'-identificadores-sem-regra.json')).write_text(json.dumps(closed,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        (private/(code+'-decisoes-individuais.json')).write_text(json.dumps(changes,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        totals[code]={'candidatos_anteriores':len(originals),'novos_candidatos':len(new),
            'total_candidatos_consultivos':len(final),'revisoes_anteriores':len(to_review),
            'pendentes_semanticos_restantes':len(still),'identificadores_encerrados':len(closed),
            'decisoes':dict(statistics),'homologacao_semantica_integral':False}
    (private/'relatorio-consolidacao.json').write_text(json.dumps(totals,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return totals


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--baseline',type=Path,required=True)
    p.add_argument('--pending',type=Path,required=True)
    p.add_argument('--decisions',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--private',type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(main_process(a.baseline,a.pending,a.decisions,a.output,a.private),ensure_ascii=False,indent=2))