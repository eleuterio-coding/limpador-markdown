"""Auditoria de fidelidade de 100% dos registros rastreados nos seis ZIPs privados.

Verifica payloads, nomes, contagens, campos removidos, dependências e origem.
NÃO afirma homologação semântica nem autoriza importar/executar regras no Hub.
Relatórios com localizadores ficam exclusivamente no diretório privado informado.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import zipfile
from extrair_exaustivo_privado import CODES,clean,render_string

def digest(item):
    return hashlib.sha256(json.dumps(item,ensure_ascii=False,sort_keys=True).encode()).hexdigest()

def walk(node,key):
    if isinstance(node,list):
        for v in node:yield from walk(v,key)
    elif isinstance(node,dict):
        for k,v in node.items():
            if k==key:yield v
            yield from walk(v,key)

def audit_book(code,path,out,review):
    rules=json.loads((out/f'{code}.json').read_text())
    pend=json.loads((review/f'{code}-revisar.json').read_text())
    log=json.loads((review/f'{code}-auditoria-interna.json').read_text())
    index={name:{digest(x):x for x in rows} for name,rows in
           (('candidata',rules),('revisar',pend))}
    source={}
    with zipfile.ZipFile(path) as z:
        if z.testzip():raise ValueError('CRC invalido')
        manifest=json.loads(z.read('manifesto.json'))
        if manifest.get('code')!=code or manifest.get('bloquear_importacao') is not True:
            raise ValueError('politica de origem incoerente')
        for line in z.open('registros.jsonl'):
            r=json.loads(line)
            if r.get('partition')!='livro_composto':
                if r.get('id') in source:raise ValueError('ID original duplicado')
                source[r.get('id')]=r
    counts=Counter();issues=[];used={'candidata':set(),'revisar':set()}
    for item in log:
        if item.get('tipo') not in ('registro','livro'):continue
        state,h=item.get('status'),item.get('hash')
        if h not in index.get(state,{}):
            issues.append({'motivo':'saida_ausente','anchor':item.get('anchor')});continue
        used[state].add(h);counts[state+'_origens']+=1
        if item.get('tipo')=='livro':continue
        original=source.get(item.get('anchor'))
        if not original:
            issues.append({'motivo':'fonte_ausente','anchor':item.get('anchor')});continue
        data=original.get('data')
        if not isinstance(data,dict):
            issues.append({'motivo':'fonte_estrutura_invalida','anchor':item.get('anchor')});continue
        expected={'categoria':original['category'],
                  'nome':render_string(data.get('name') or data.get('caption') or 'Sem nome'),
                  'regra':clean(data)}
        counts['registros_conferidos']+=1
        if expected!=index[state][h]:
            issues.append({'motivo':'regra_ou_valor_divergente','anchor':item.get('anchor')})
        for field in ('_copy','_versions','entriesTemplate'):
            if any(True for _ in walk(data,field)):
                counts['dependencia_'+field]+=1
                issues.append({'motivo':'dependencia_a_resolver_'+field,'anchor':item.get('anchor')})
    for state,rows in index.items():
        for h,r in rows.items():
            counts[state+'_itens_conferidos']+=1
            if h not in used[state]:issues.append({'motivo':'item_sem_origem','hash':h})
            def check(node):
                if isinstance(node,dict):
                    for k,v in node.items():
                        if k in ('source','page','referenceSources','otherSources','_copy','_versions'):
                            issues.append({'motivo':'metadados_na_exportacao','hash':h,'campo':k})
                        check(v)
                elif isinstance(node,list):
                    for v in node:check(v)
            check(r)
    counts['avisos_e_falhas']=len(issues)
    failures=[r for r in issues if r['motivo'] in (
        'saida_ausente','fonte_ausente','fonte_estrutura_invalida',
        'regra_ou_valor_divergente','item_sem_origem','metadados_na_exportacao')]
    return {'codigo':code,'totais':dict(counts),'falhas_estruturais':len(failures),
            'avisos':issues,'auditoria_de_representacao':len(failures)==0,
            'homologacao_semantica':False,'importacao':False,'execucao_mecanica':False}

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--zip-dir',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--review-dir',type=Path,required=True)
    p.add_argument('--audit-out',type=Path,required=True)
    a=p.parse_args()
    if a.audit_out.resolve() in (a.output.resolve(),a.review_dir.resolve()):
        raise ValueError('auditoria e exportacao devem ficar separadas')
    a.audit_out.mkdir(parents=True,exist_ok=True)
    summary={}
    for code in CODES:
        matches=list(a.zip_dir.glob(code+'-*.zip'))
        if len(matches)!=1:raise ValueError('ZIP inexistente ou ambiguo: '+code)
        r=audit_book(code,matches[0],a.output,a.review_dir)
        summary[code]={k:v for k,v in r.items() if k!='avisos'}
        (a.audit_out/f'{code}-validacao-interna.json').write_text(
            json.dumps(r,ensure_ascii=False,indent=2)+'\n')
        if r['falhas_estruturais']:raise ValueError('Divergencia estrutural: '+code)
    (a.audit_out/'resumo-publicavel-sem-dados.json').write_text(
        json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(summary,ensure_ascii=False))

if __name__=='__main__':main()
