#!/usr/bin/env python3
"""Segunda passagem sobre operacoes explicitas omitidas na primeira triagem.

Candidatos com evidencias sintaticas sao preservados sem homologacao automatica.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse,json,re

CODES=('XPHB','XDMG','XMM','TCE','MTF','XGE')
PATTERNS={
    'tempo_necessario_para_acionar':re.compile(r'(?i)\b(?:it\s+takes?)\s+\d+\s+(?:rounds?|minutes?|hours?|days?|weeks?)\s+to\s+\w+'),
    'efeito_de_condicao_de_aventura':re.compile(r'(?i)\b(?:solving|defeating|activating|drinking|touching|lighting|entering|opening|closing)\b[^.!?]{0,115}\b(?:causes|triggers|activates|opens|closes|reveals)\b'),
    'exigencia_de_equipamento':re.compile(r'(?i)\b(?:needs?|requires?)\s+to\s+be\s+(?:held|worn|carried|equipped|borne)'),
    'escala_explicita_de_mapa':re.compile(r'(?i)\b(?:hex|square|inch|centimeter|cm)\b[^.!?]{0,80}\b(?:equivalent\s+to|equal\s+to|represents?)\s+\d+\s*(?:miles?|feet|ft\.|meters?|kilometers?)\b'),
}

def digest(value):
    return sha256(json.dumps(value,ensure_ascii=False,sort_keys=True).encode()).hexdigest()

def extract(item):
    if item.get('categoria')!='regra_de_capitulo' or not isinstance(item.get('regra'),str):
        return []
    txt=item['regra']
    return [{'tipo':name,'inicio':m.start(),'fim':m.end(),
        'hash_evidencia':sha256(m.group().encode()).hexdigest()}
        for name,pattern in PATTERNS.items() for m in pattern.finditer(txt)]

def run(candidates,remaining,out,private,codes=CODES):
    candidates,remaining,out,private=map(Path,(candidates,remaining,out,private))
    if len({str(p.resolve()) for p in (candidates,remaining,out,private)})!=4:
        raise ValueError('Pastas devem permanecer distintas')
    out.mkdir(parents=True,exist_ok=True);private.mkdir(parents=True,exist_ok=True)
    stats={}
    for code in codes:
        original=json.loads((candidates/(code+'.json')).read_text(encoding='utf8'))
        pending=json.loads((remaining/(code+'-a-revisar.json')).read_text(encoding='utf8'))
        seen={digest(i) for i in original};added=[];active=[];proof=[];count=Counter()
        for item in pending:
            matches=extract(item)
            if not matches:active.append(item);continue
            key=digest(item)
            if key in seen:raise ValueError('Candidato duplicado')
            seen.add(key);added.append(item)
            proof.append({'registro_hash':key,'motivos':matches,
                          'status':'novo_candidato_sem_homologacao'})
            count.update({m['tipo'] for m in matches})
        if len(added)+len(active)!=len(pending):raise ValueError('Perda de registros')
        (out/(code+'.json')).write_text(json.dumps(original+added,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        (private/(code+'-pendentes.json')).write_text(json.dumps(active,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        (private/(code+'-recuperacoes-por-evidencia.json')).write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        stats[code]={'candidatos_iniciais':len(original),'recuperados':len(added),
            'candidatos_consultivos':len(original)+len(added),'pendentes_ativos':len(active),
            'pistas':dict(count),'homologacao_semantica_integral':False}
    (private/'resumo-operacoes-omitidas.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return stats

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--candidates',type=Path,required=True)
    p.add_argument('--remaining',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--private-audit',type=Path,required=True)
    a=p.parse_args();print(json.dumps(run(a.candidates,a.remaining,a.output,a.private_audit),ensure_ascii=False,indent=2))
