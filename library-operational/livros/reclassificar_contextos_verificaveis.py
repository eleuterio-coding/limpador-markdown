#!/usr/bin/env python3
"""Segrega contextos com evidencias estruturais; nao homologa regras.

Originais ficam em auditoria privada. Dados editoriais nao entram no GitHub.
"""
from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
import argparse,json,re

CODES=('XPHB','XDMG','XMM','TCE','MTF','XGE')
SPEAKER=re.compile(r'^(?:Amy|Jared|Maeve|Phillip|Russell)(?:\s*\([^)]*\))?:$')
EDITORIAL=re.compile(r'(?i)^(?:(?:lead|principal|senior|additional|managing|guest|executive|interior|concept|cover|graphic|art|product|design|rules|project|production|brand|licensing|imaging|prepress|print|publicity)\s+)*(?:designers?|design(?: department| management| manager)|development|editors?|editing|art directors?|illustrators?|cartographers?|concept artists?|consultants?|consultation|producers?|technicians?|playtesters?|playtest analysts?|project management|production services|prepress specialists?|operations engineers?|other d&d team members|product managers?|brand managers?|licensing managers?|imaging technicians?|publicity|based on the player.s handbook.*|building on the original game created by.*):$')
DEITY_KEYS=frozenset(('name','title','pantheon','worshipers','plane','symbol','alignment','domains','province','category'))

def digest(value):
    return sha256(json.dumps(value,ensure_ascii=False,sort_keys=True).encode()).hexdigest()

def decide(item,index):
    if not isinstance(item,dict) or not {'categoria','nome','regra'}<=set(item):
        raise ValueError('Registro sem formato esperado')
    category=item['categoria']; name=item['nome']; raw=item['regra']
    if category=='regra_de_capitulo' and isinstance(raw,str):
        txt=raw.strip();links=index.get(txt.casefold(),[])
        if (1<=len(txt.split())<=6 and len(links)==1 and not any(c in txt for c in '.!?;:')
            and not re.search(r'\b(?:should|must|can|roll|choose|take|gain|spend|if|when)\b',txt,re.I)):
            return 'rotulo_vinculado','titulo_de_regra_ja_extraida',links[0]
        if SPEAKER.fullmatch(name):return 'transcricao_de_exemplo','fala_em_cena_de_exemplo',None
        if EDITORIAL.fullmatch(name):return 'credito_editorial','campo_editorial',None
    if category=='deity' and isinstance(raw,dict) and set(raw)<=DEITY_KEYS:
        return 'ficha_de_panteao','campos_de_identificacao_sem_enunciado',None
    return 'revisao_pendente','analise_semantica_necessaria',None

def process(candidates,remaining,output,codes=CODES):
    candidates,remaining,output=map(Path,(candidates,remaining,output))
    if output.resolve() in (candidates.resolve(),remaining.resolve()):
        raise ValueError('Saida isolada obrigatoria')
    output.mkdir(parents=True,exist_ok=True);result={}
    for code in codes:
        rules=json.loads((candidates/(code+'.json')).read_text(encoding='utf8'))
        pending=json.loads((remaining/(code+'-pendentes-restantes.json')).read_text(encoding='utf8'))
        index=defaultdict(list)
        for item in rules:
            if isinstance(item.get('nome'),str):
                index[item['nome'].strip().casefold()].append(digest(item))
        classified=[];active=[];counts=Counter()
        for item in pending:
            kind,reason,ref=decide(item,index);counts[kind]+=1
            if kind=='revisao_pendente':active.append(item)
            else:classified.append({'hash':digest(item),'estado':kind,'criterio':reason,
                'candidato_referenciado':ref,'registro_integral':item,'homologacao_de_regra':False})
        if len(classified)+len(active)!=len(pending):raise ValueError('Perda de registros')
        (output/(code+'-contextos-classificados.json')).write_text(json.dumps(classified,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        (output/(code+'-a-revisar.json')).write_text(json.dumps(active,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        result[code]={'originais':len(pending),'reclassificados':len(classified),
            'revisao_ativa':len(active),'motivos':dict(counts),'regras_homologadas_por_classificacao':0}
    (output/'resumo-reclassificacao.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--candidates',type=Path,required=True)
    p.add_argument('--remaining',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();print(json.dumps(process(a.candidates,a.remaining,a.output),ensure_ascii=False,indent=2))
