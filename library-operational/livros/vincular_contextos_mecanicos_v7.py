"""Vincula contextos Fluff a entidades mecanicas da mesma publicacao.

Preserva texto integral na auditoria privada e nao o contabiliza como regra.
"""
import argparse,json,re
from pathlib import Path
from collections import defaultdict
from resolver_pendencias_com_evidencias_v7 import CODES,signature
from auditar_semantica_unitaria_privada import text_leaves
ASSOC={'monsterFluff':{'monster','legendaryGroup'},'classFluff':{'class'},
 'subclassFluff':{'subclass','subclassFeature'},'raceFluff':{'race','subrace'},
 'backgroundFluff':{'background'},'itemFluff':{'item','itemGroup'},
 'objectFluff':{'object'},'vehicleFluff':{'vehicle'}}
RISK=re.compile(r'(?i)\b(?:saving throw|ability check|attack roll|attack bonus|\bDC\s*\d+|\d+d(?:4|6|8|10|12|20|100)|\bdamage\b|recharge|bonus action|\breaction\b|\byour turn\b|you (?:can|must|gain|lose|regain|add|take|make|choose|roll|spend|use)|character (?:can|must)|creature (?:can|must)|the target|proficiency|long rest|short rest|spell slot|hit points?|armor class|movement speed|initiative|spellcasting|once per|each time|when (?:finishing|you finish|the creature|it)|roll on|roll a|advantage|disadvantage|immunity|resistance|vulnerability|(?:you|DM) should|can use|may use|can change|can choose|\b\d+\s*(?:feet|meters|miles|rounds|minutes|hours|days|years)\b)\b')
def classify(row,index):
    kinds=ASSOC.get(row.get('categoria'))
    if not kinds:return None
    matches=[r for r in index.get(row.get('nome'),[]) if r['categoria'] in kinds]
    if len(matches)!=1:return None
    for _,text,_ in text_leaves(row.get('regra')):
        if RISK.search(text):return None
    return {'estado':'contexto_descritivo_associado','hash_contexto':signature(row),
            'hash_entidade':signature(matches[0]),'referencia_local_unica':True,
            'sem_marcador_mecanico_explicito':True,'homologacao_semantica':False,
            'nota':'Classificacao consultiva; ausencia de marcador nao prova ausencia de toda regra.'}
def run(source,dest,codes=CODES):
    source,dest=map(Path,(source,dest))
    for folder in ('json-consultivos','auditoria-privada'):(dest/folder).mkdir(parents=True,exist_ok=True)
    result={}
    for code in codes:
        base=json.loads((source/'json-consultivos'/f'{code}.json').read_text(encoding='utf8'))
        pending=json.loads((source/'auditoria-privada'/f'{code}-pendentes.json').read_text(encoding='utf8'))
        by_name=defaultdict(list)
        for x in base:by_name[x.get('nome')].append(x)
        contextual=[];remaining=[]
        for row in pending:
            decision=classify(row,by_name)
            if decision:contextual.append({'decisao':decision,'registro_fonte':row})
            else:remaining.append(row)
        if len(contextual)+len(remaining)!=len(pending):raise ValueError('Perda de inventario')
        (dest/'json-consultivos'/f'{code}.json').write_text(json.dumps(base,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        (dest/'auditoria-privada'/f'{code}-contextos-associados.json').write_text(json.dumps(contextual,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        (dest/'auditoria-privada'/f'{code}-pendentes.json').write_text(json.dumps(remaining,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        result[code]={'contextos':len(contextual),'pendentes':len(remaining)}
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--previous',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();print(json.dumps(run(a.previous,a.output),ensure_ascii=False))
