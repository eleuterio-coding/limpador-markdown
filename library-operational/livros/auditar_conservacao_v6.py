#!/usr/bin/env python3
"""Auditoria de conservacao por multiconjunto dos 15567 registros da v6.

Compara registros da fonte extraida e quatro destinos possiveis, apos somente
limpeza editorial prevista e preenchimento local documentado. Nao homologa regra.
"""
import argparse,json
from collections import Counter
from hashlib import sha256
from pathlib import Path
from extrair_exaustivo_privado import CODES
from consolidar_mais_regras_privadas import sanitize_export
from materializar_parametros_locais import fill

def load(path):
    return json.loads(Path(path).read_text(encoding='utf8'))

def digest(value):
    item=fill(sanitize_export(value))[0]
    return sha256(json.dumps(item,ensure_ascii=False,sort_keys=True).encode()).hexdigest()

def reconcile(v5,v6,codes=CODES):
    v5,v6=map(Path,(v5,v6));summary={}
    for code in codes:
        original=[*load(v5/'baseline'/(code+'.json')),
                  *load(v5/'revisao-bruta'/(code+'-revisar.json'))]
        candidates=load(v6/'json-consultivos'/(code+'.json'))
        pending=load(v6/'auditoria-privada/recuperacoes'/(code+'-pendentes.json'))
        context=[x['registro_integral'] for x in load(v6/'auditoria-privada/contextos'/(code+'-contextos-classificados.json'))]
        closed=load(v5/'auditoria/triagem'/(code+'-identificadores-sem-regra.json'))
        before=Counter(map(digest,original))
        after=Counter(map(digest,[*candidates,*pending,*context,*closed]))
        absent=before-after;extra=after-before
        summary[code]={'originais':len(original),'candidatos':len(candidates),
             'pendentes':len(pending),'contextos':len(context),'sem_corpo':len(closed),
             'ausentes':sum(absent.values()),'excedentes':sum(extra.values()),
             'conservacao_com_multiplicidades':not absent and not extra,
             'homologacao_semantica':False}
    return summary

def run(v5,v6,audit,codes=CODES):
    audit=Path(audit)
    if audit.resolve().is_relative_to(Path(v5).resolve()) or audit.resolve().is_relative_to((Path(v6)/'json-consultivos').resolve()):
        raise ValueError('Auditoria deve ficar isolada dos originais e das regras')
    report=reconcile(v5,v6,codes)
    if any(not item['conservacao_com_multiplicidades'] for item in report.values()):
        raise ValueError('Falta ou excesso no inventario conciliado')
    audit.parent.mkdir(parents=True,exist_ok=True)
    audit.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--v5',type=Path,required=True)
    p.add_argument('--v6',type=Path,required=True);p.add_argument('--audit-out',type=Path,required=True)
    x=p.parse_args();print(json.dumps(run(x.v5,x.v6,x.audit_out),ensure_ascii=False,indent=2))
