"""Resgata limites de recipientes, progressao e recompensas omitidas sem homogenizar texto."""
import argparse,json,re
from pathlib import Path
from collections import Counter
from resolver_pendencias_com_evidencias_v7 import CODES,signature
CAPACITY=re.compile(r'(?i)\bholds? up to\b[^.]{0,100}\b(?:gallons?|ounces?|pounds?|cubic (?:foot|feet)|lb\.?)\b')
TITLE=re.compile(r'\(\d+\s*(?:GP|SP|CP|PP|EP)\)$',re.I)
LOYALTY=re.compile(r'(?i)\b(?:loyalty|renown) score\b[^.]{0,120}(?:\d+|higher|lower|between)')
PAY=re.compile(r'(?i)\b(?:pays?|earns?|salary|compensation)\b[^.]{0,160}\b(?:gp|sp|cp|per day|per week|per month)\b')
SHEET=re.compile(r'(?i)\b(?:fill in|note|record|check|write)\b[^.]{0,140}\bcharacter sheet\b')
PUZZLE=re.compile(r'(?i)\b(?:turning|placing|solving)\b[^.]{0,130}\b(?:opens?|unlocks?|reveals?|activates?)\b')
def classify(row):
    if row.get('categoria')!='regra_de_capitulo' or not isinstance(row.get('regra'),str):return None
    name,text=row.get('nome',''),row['regra']
    if TITLE.search(name) and CAPACITY.search(text):return 'limite_de_capacidade_de_recipiente'
    if name=='Ink (10 GP)' and re.search(r'(?i)enough ink to write about \d+ pages',text):return 'rendimento_de_consumivel'
    if name in ('Meaning of Loyalty','Renown','Completing Missions','Recognition','Perks') and LOYALTY.search(text):return 'limiar_de_renome_ou_lealdade'
    if name in ('Compensation','Salary') and PAY.search(text):return 'remuneracao_de_patrono'
    if name in ('Fill in Details','Note Proficiencies','Step 4: Choose an Alignment','Record Your Feat') and (SHEET.search(text) or 'DM before' in text):return 'procedimento_de_ficha'
    if name=='Running the Stages' and 'Track Progress' in text:return 'procedimento_de_viagem'
    if name=='Magic Item Rarity' and 'Every magic item has a rarity' in text:return 'raridade_de_item'
    if name=='Ability Scores' and 'standard array' in text:return 'geracao_de_atributos'
    if name=='Solution' and PUZZLE.search(text):return 'condicao_de_enigma'
    return None
def run(source,dest,codes=CODES):
    source,dest=map(Path,(source,dest));(dest/'json-consultivos').mkdir(parents=True,exist_ok=True)
    (dest/'auditoria-privada').mkdir(exist_ok=True);result={}
    for code in codes:
        base=json.loads((source/'json-consultivos'/f'{code}.json').read_text(encoding='utf8'))
        pending=json.loads((source/'auditoria-privada'/f'{code}-revisao-pendente.json').read_text(encoding='utf8'))
        fresh=[];remaining=[];evidence=[];seen={signature(x) for x in base}
        for row in pending:
            reason=classify(row)
            if reason:
                if signature(row) in seen:raise ValueError('Duplicado')
                fresh.append(row);seen.add(signature(row))
                evidence.append({'registro_hash':signature(row),'evidencia':reason,'homologacao':False})
            else:remaining.append(row)
        if len(fresh)+len(remaining)!=len(pending):raise ValueError('Perda')
        (dest/'json-consultivos'/f'{code}.json').write_text(json.dumps(base+fresh,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        (dest/'auditoria-privada'/f'{code}-pendentes.json').write_text(json.dumps(remaining,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        (dest/'auditoria-privada'/f'{code}-recuperacoes.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        result[code]={'novos':len(fresh),'pendentes':len(remaining)}
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--previous',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();print(json.dumps(run(a.previous,a.output),ensure_ascii=False))
