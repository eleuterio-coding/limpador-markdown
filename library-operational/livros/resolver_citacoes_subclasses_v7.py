"""Fecha apenas remissoes de sabor que tem identidade e citacoes quote, nao regras."""
import argparse,json
from collections import defaultdict
from pathlib import Path
from resolver_pendencias_com_evidencias_v7 import CODES,signature
ALLOWED={'name','shortName','className','heranca_de_regra_nao_resolvida','entries'}
def only_quotes(nodes):
    if not isinstance(nodes,list):return False
    for row in nodes:
        if not isinstance(row,dict):return False
        if row.get('type')=='quote':
            if set(row)-{'type','by','entries'} or not isinstance(row.get('entries'),list) or not all(isinstance(x,str) for x in row['entries']):return False
        elif row.get('type')=='entries':
            if set(row)-{'type','entries'} or not only_quotes(row.get('entries')):return False
        else:return False
    return True
def classify(item,index):
    if item.get('categoria')!='subclassFluff':return None
    d=item.get('regra')
    if not isinstance(d,dict) or set(d)-ALLOWED or not only_quotes(d.get('entries',[])):return None
    root=[r for r in index.get(item.get('nome'),[]) if r['categoria']=='subclass']
    if len(root)!=1:return None
    return {'registro':item,'hash_subclasse':signature(root[0]),'status':'citacao_de_sabor_vinculada','validacao_semantica':False}
def run(source,dest,codes=CODES):
    source,dest=map(Path,(source,dest))
    for folder in ('json-consultivos','auditoria-privada'):(dest/folder).mkdir(parents=True,exist_ok=True)
    result={}
    for code in codes:
        base=json.loads((source/'json-consultivos'/f'{code}.json').read_text(encoding='utf8'))
        pending=json.loads((source/'auditoria-privada'/f'{code}-pendentes.json').read_text(encoding='utf8'))
        index=defaultdict(list)
        for item in base:index[item['nome']].append(item)
        links=[];rest=[]
        for item in pending:
            match=classify(item,index)
            if match:links.append(match)
            else:rest.append(item)
        if len(links)+len(rest)!=len(pending):raise ValueError('Perda')
        (dest/'json-consultivos'/f'{code}.json').write_text(json.dumps(base,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        (dest/'auditoria-privada'/f'{code}-citacoes.json').write_text(json.dumps(links,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        (dest/'auditoria-privada'/f'{code}-pendentes.json').write_text(json.dumps(rest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        result[code]={'citacoes_vinculadas':len(links),'pendentes':len(rest)}
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--previous',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();print(json.dumps(run(a.previous,a.output),ensure_ascii=False))
