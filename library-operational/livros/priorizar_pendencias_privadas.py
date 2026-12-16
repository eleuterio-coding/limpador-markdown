"""Triagem conservadora de fragmentos: prioriza, mas jamais homologa ou descarta.

Usa exclusivamente a fila privada dos seis ZIPs fornecidos; não baixa fontes,
não altera os dados de saída e preserva TODOS os pendentes.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

MECHANIC_MARKER=re.compile(r'(?i)\b(?:\d+d\d+|DC\s*\d+|\d+\s*(?:feet|ft\.|meters?|minutes?|rounds?|hours?|days?)|damage|saving throw|attack roll|ability check|hit points|armor class|proficiency bonus|spell slot|recharge|when you|once per|ability score|prerequisite|resistance|immunity|exhaustion|advantage|disadvantage|reaction|bonus action|you must|you can)\b')
CHAPTER_CONTEXT=re.compile(r'(?i)\b(?:DM|dungeon master|character|player|campaign|encounter|adventure|create|choose|build|prepare|table|roll)\b')
TABLES=frozenset(('table','tableGroup','tabela_de_capitulo'))
SPECIAL_MECHANICS=frozenset(('itemProperty','magicvariant','monster','vehicle','item','itemEntry','magicItems','status','reward'))

def classify(item):
    category=item.get('categoria','')
    text=json.dumps(item.get('regra',''),ensure_ascii=False)
    has_marker=bool(MECHANIC_MARKER.search(text))
    if category in TABLES:return 'alta','tabela_ou_sorteio'
    if category in SPECIAL_MECHANICS or has_marker:
        return 'alta','risco_mecanico_explicito'
    if category=='regra_de_capitulo' and CHAPTER_CONTEXT.search(text):
        return 'media','procedimento_ou_orientacao'
    if category.endswith('Fluff'):
        return 'media','complemento_pode_conter_excecoes'
    return 'baixa','texto_sem_marcador_mecanico_identificado'

def triage(review_dir,output_dir,selected=None):
    review_dir=Path(review_dir)
    output_dir=Path(output_dir)
    if review_dir.resolve()==output_dir.resolve():
        raise ValueError('Separar entrada e saída da triagem')
    output_dir.mkdir(parents=True,exist_ok=True)
    summary={}
    for code in selected or ('XPHB','XDMG','XMM','TCE','MTF','XGE'):
        rows=json.loads((review_dir/f'{code}-revisar.json').read_text(encoding='utf8'))
        ranked=[];counts=Counter()
        for row in rows:
            priority,why=classify(row)
            counts[priority]+=1
            raw=json.dumps(row,ensure_ascii=False,sort_keys=True)
            ranked.append({'prioridade':priority,'motivo':why,
                'chave_auditoria':sha256(raw.encode('utf8')).hexdigest(),
                'estado':'revisao_semantica_pendente','candidato_original':row})
        order={'alta':0,'media':1,'baixa':2}
        ranked.sort(key=lambda r:(order[r['prioridade']],r['chave_auditoria']))
        if len(ranked)!=len(rows):raise ValueError('Perda na triagem')
        (output_dir/f'{code}-fila-priorizada.json').write_text(
            json.dumps(ranked,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        summary[code]={'total_revisao':len(rows),'por_prioridade':dict(counts),
            'regras_semanticamente_homologadas':0,'revisao_semantica_concluida':False}
    (output_dir/'relatorio-priorizacao.json').write_text(
        json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return summary

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--review-dir',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(triage(args.review_dir,args.output),ensure_ascii=False,indent=2))
