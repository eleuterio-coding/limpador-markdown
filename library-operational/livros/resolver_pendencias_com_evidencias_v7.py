#!/usr/bin/env python3
"""Resolucao auditavel de pendencias v6 por provas estruturais, sem homologacao.

O modulo nao acessa rede nem publica dados dos seis ZIPs. Referencias
exigem correspondencia unica na mesma publicacao.
"""
import argparse,json,re
from pathlib import Path
from hashlib import sha256
from collections import defaultdict,Counter
CODES=('XPHB','XDMG','XMM','TCE','MTF','XGE')
CD_TITLE=re.compile(r'^(Strength|Dexterity|Constitution|Intelligence|Wisdom|Charisma)\s*\(([^)]+)\)\s*DC\s*(\d{1,2})$',re.I)
PROCEDURAL_NAMES={'Record Your Feat','Describe Appearance and Personality','Fill In Numbers','Tracking Loyalty','Group Checks','Use Other Ability Scores','Atmosphere','Direct Input','Campaign Setting','Home Base','Key Events','Recurring Elements','Break Episodes','Customizing the Puzzle','Map','Material Components'}
def signature(row):
    return sha256(json.dumps(row,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def leaves(n):
    if isinstance(n,str):yield n
    elif isinstance(n,list):
        for x in n:yield from leaves(x)
    elif isinstance(n,dict):
        for k,v in n.items():
            if k not in ('name','type','caption','tag'):yield from leaves(v)
def valid_table(rows):
    if not isinstance(rows,list) or not rows:return False
    spans=[]
    for row in rows:
        if not isinstance(row,dict) or type(row.get('min'))!=int or type(row.get('max'))!=int:return False
        if not isinstance(row.get('choose'),dict) or not row['choose'].get('fromMatching'):return False
        spans.append((row['min'],row['max']))
    spans.sort()
    return spans[0][0]==1 and spans[-1][1]==100 and all(
        hi>=lo and (i==0 or lo==spans[i-1][1]+1) for i,(lo,hi) in enumerate(spans))
def classify(row,by_name):
    cat,name,raw=row.get('categoria'),row.get('nome'),row.get('regra')
    options=by_name.get(name,[])
    if cat=='itemFluff' and isinstance(raw,dict) and set(raw)=={'name','heranca_de_regra_nao_resolvida'}:
        copy=raw.get('heranca_de_regra_nao_resolvida')
        if isinstance(copy,dict) and set(copy)<={'name','operacoes'} and not copy.get('operacoes'):
            matches=[x for x in options if x['categoria'] in ('item','itemGroup')]
            if len(matches)==1:return 'referencia_vinculada','remissiva_item_sem_corpo',signature(matches[0]),None
    if cat=='card' and isinstance(raw,dict) and raw.get('type')=='statblock' and raw.get('tag')=='item' and set(raw)<={'name','type','tag'}:
        matches=[x for x in options if x['categoria']=='item']
        if len(matches)==1:return 'referencia_vinculada','cartao_statblock_sem_corpo',signature(matches[0]),None
    if cat=='data' and isinstance(raw,dict) and isinstance(raw.get('entries'),list):
        for x in options:
            rule=x.get('regra')
            if x['categoria']=='variantrule' and isinstance(rule,dict) and rule.get('entries')==raw['entries']:
                return 'referencia_vinculada','espelho_de_variante_identica',signature(x),None
    if cat=='card' and isinstance(raw,dict) and raw.get('set') and isinstance(raw.get('entries'),list) and any(str(x).strip() for x in raw['entries']):
        return 'novo_candidato','efeito_de_carta_expresso_na_fonte',None,None
    if cat=='magicItems' and isinstance(raw,dict) and valid_table(raw.get('table')):
        return 'novo_candidato','tabela_de_faixas_1_a_100_verificada',None,{'sorteio':'d100','faixas':len(raw['table'])}
    if cat=='itemProperty' and isinstance(raw,dict):
        if raw.get('type') in ('abilityDc','abilityAttackMod') and raw.get('attributes')==['spellcasting']:
            return 'novo_candidato','parametro_magico_de_conjuracao_expresso',None,{'tipo':raw['type']}
        if any('destroyed upon use' in s or 'become depleted' in s for s in leaves(raw)):
            return 'novo_candidato','propriedade_de_consumo_de_municao',None,None
    if cat=='regra_de_capitulo' and isinstance(raw,str):
        m=CD_TITLE.fullmatch(str(name))
        if m and len(raw.strip())>=20:
            ability,skill,dc=m.groups()
            return 'novo_candidato','teste_com_CD_expressa_no_titulo',None,{'habilidade':ability,'pericia':skill,'cd':int(dc)}
        if name in PROCEDURAL_NAMES and len(raw.strip())>35:
            if any(x in raw.lower() for x in ('character sheet','npcs','npc','your players','group checks','situation','characters','puzzle','handout','campaign','secrets','ability scores','base')):
                return 'novo_candidato','procedimento_operacional_explicito',None,None
    return 'revisao_semantica_pendente','sem_comprovacao_positiva',None,None
def execute(v6,destination,codes=CODES):
    v6,destination=map(Path,(v6,destination))
    if destination.resolve()==v6.resolve() or destination.resolve().is_relative_to(v6.resolve()):raise ValueError('Isolar saida')
    (destination/'json-consultivos').mkdir(parents=True,exist_ok=True)
    (destination/'auditoria-privada').mkdir(parents=True,exist_ok=True)
    out={};totals=Counter()
    for code in codes:
        rules=json.loads((v6/'json-consultivos'/f'{code}.json').read_text(encoding='utf8'))
        pending=json.loads((v6/'auditoria-privada/recuperacoes'/f'{code}-pendentes.json').read_text(encoding='utf8'))
        by_name=defaultdict(list)
        for r in rules:by_name[r.get('nome')].append(r)
        seen={signature(x) for x in rules}
        accepted=[];references=[];remaining=[];decisions=[]
        for row in pending:
            state,reason,link,mechanic=classify(row,by_name)
            decisions.append({'registro_sha256':signature(row),'estado':state,'criterio':reason,'referencia_candidata_sha256':link,'mecanica_identificada':mechanic,'homologacao_semantica':False})
            if state=='novo_candidato':
                if signature(row) in seen:raise ValueError('Duplicado literal: '+code)
                seen.add(signature(row));accepted.append(row)
            elif state=='referencia_vinculada':references.append({'registro_original':row,'hash_candidato':link})
            else:remaining.append(row)
        if len(accepted)+len(references)+len(remaining)!=len(pending):raise ValueError('Perda: '+code)
        (destination/'json-consultivos'/f'{code}.json').write_text(json.dumps(rules+accepted,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        for filename,obj in ((f'{code}-revisao-pendente.json',remaining),(f'{code}-referencias-vinculadas.json',references),(f'{code}-decisoes.json',decisions)):
            (destination/'auditoria-privada'/filename).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        out[code]={'candidatos':len(rules)+len(accepted),'novos':len(accepted),'remissoes':len(references),'pendentes':len(remaining)}
        totals.update(out[code])
    report={'format':'hub-rpg-v7.0','por_livro':out,'total':dict(totals),'homologacao_integral':False,'importacao_hub':False}
    (destination/'checkpoint-v7.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--v6',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();print(json.dumps(execute(a.v6,a.output)['total'],ensure_ascii=False,indent=2))
