"""Recupera procedimentos documentais apos triagem por regras de abertura precisas."""
import argparse,json,re
from collections import Counter
from pathlib import Path
from resolver_pendencias_com_evidencias_v7 import CODES,signature
PATTERNS={
 'XPHB':{
 'Ability Scores':r'^Each ability has a score from \d+',
 'Step 2: Determine Origin':r'^Determining your character.s origin involves choosing',
 'Assign Ability Scores':r'^Once you.ve generated six scores, assign',
 'Record Class Features':r'^Some class features offer choices\.',
 'Character Backgrounds':r'^Each background includes a brief narrative',
 'Character Species':r'^The peoples of the D&D multiverse',
 },
 'XDMG':{
 'Step 2':r'^Identify the encounters you want to run',
 'Step 3':r'^Gather any maps you.ll need',
 'One-Hour Preparation':r'^(?:For combat encounters|For social interaction encounters|For exploration encounters)',
 'Step 5':r'^Skim the encounters you flagged',
 'Two-Hour Preparation':r'^With another hour to prepare',
 'Step 6':r'^Carefully review each',
 'Step 7':r'^Devote any time you have left',
 'Step 8':r'^Skim each',
 'Step 2:':r'^Draw In the Players',
 'Step 3:':r'^Plan Adventures',
 'Step 4:':r'^Bring It to an End',
 },
 'TCE':{
 'Creating a Sidekick':r'^(?:You decide who plays the sidekick|The players jointly play the sidekick|You play the sidekick)',
 'Unraveling Magic':r'^A dragon, a fey, or an elemental of challenge rating \d+ or higher dies',
 'Creature Paintings':r'^Characters should be free to explore the gallery',
 },
 'XGE':{
 'Traps Revisited':r'^Rather than characterize traps as mechanical or magical',
 'Designing Complex Traps':r'^Familiarize yourself with the advice on designing',
 'Creating a Rival':r'^It.s possible for the characters to have two or three rivals',
 'Adventure Duration':r'^(?:Three or four simple combat encounters|Three or four scenes involving significant exploration)',
 'Combat Encounters':r'^For each battle, provide guidelines',
 'Rewards':r'^Adventures in a shared campaign that uses variant rules',
 },
}
COMPILED={code:{name:re.compile(pattern,re.I) for name,pattern in rules.items()} for code,rules in PATTERNS.items()}
def check(code,row):
    if row.get('categoria')!='regra_de_capitulo' or not isinstance(row.get('regra'),str):return False
    pattern=COMPILED.get(code,{}).get(row.get('nome'))
    return bool(pattern and pattern.search(row['regra']))
def run(source,dest,codes=CODES):
    source,dest=map(Path,(source,dest))
    for folder in ('json-consultivos','auditoria-privada'):(dest/folder).mkdir(parents=True,exist_ok=True)
    result={}
    for code in codes:
        base=json.loads((source/'json-consultivos'/f'{code}.json').read_text(encoding='utf8'))
        queue=json.loads((source/'auditoria-privada'/f'{code}-pendentes.json').read_text(encoding='utf8'))
        present={signature(x) for x in base};added=[];rest=[];decisions=[]
        for row in queue:
            if check(code,row):
                h=signature(row)
                if h in present:raise ValueError('Duplicado')
                present.add(h);added.append(row);decisions.append({'hash':h,'criterio':'enunciado_operacional','validacao_semantica':False})
            else:rest.append(row)
        if len(added)+len(rest)!=len(queue):raise ValueError('Perda')
        (dest/'json-consultivos'/f'{code}.json').write_text(json.dumps(base+added,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        (dest/'auditoria-privada'/f'{code}-pendentes.json').write_text(json.dumps(rest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        (dest/'auditoria-privada'/f'{code}-procedimentos-recuperados.json').write_text(json.dumps(decisions,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        result[code]={'novos_procedimentos':len(added),'pendentes':len(rest)}
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--previous',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();print(json.dumps(run(a.previous,a.output),ensure_ascii=False))
