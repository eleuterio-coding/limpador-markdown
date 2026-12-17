#!/usr/bin/env python3
"""Reconciliacao conservadora sobre biblioteca v9 recuperada do RPG Extractor.

Nao usa rede ou SRD. Links dependem de igualdade textual integral a um unico
candidato da MESMA publicacao. Promocoes dependem de escolhas privadas explicitas,
com provas nos ZIPs autorizados. Sem homologacao automatica nem importacao no Hub.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import zipfile

from resolver_pendencias_com_evidencias_v7 import CODES, signature
from extrair_exaustivo_privado import clean, render_string


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write(path, payload):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def hash_file(path):
    digest=sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):
            digest.update(block)
    return digest.hexdigest()


def string_leaves(node):
    if isinstance(node,str):
        yield node
    elif isinstance(node,list):
        for child in node:yield from string_leaves(child)
    elif isinstance(node,dict):
        for key,value in node.items():
            if key not in {'name','type','caption','chapter','source','page'}:
                yield from string_leaves(value)


def exact_index(candidates):
    """Lista de textos completos existentes, sem busca aproximada ou semântica."""
    links=defaultdict(set)
    for item in candidates:
        h=signature(item)
        for text in string_leaves(item.get('regra')):
            if len(text.strip())>=20:
                links[text].add(h)
    return links


def source_index(path,expected_code):
    """Original integral do ZIP, separado por livro, sem acessar arquivos externos."""
    with zipfile.ZipFile(path) as z:
        if z.testzip():raise ValueError('CRC invalido: '+expected_code)
        manifest=json.loads(z.read('manifesto.json'))
        if manifest.get('code')!=expected_code or manifest.get('bloquear_importacao') is not True:
            raise ValueError('Fonte nao autorizada: '+expected_code)
        records={}
        books={}
        for line in z.open('registros.jsonl'):
            row=json.loads(line)
            if row.get('partition')=='livro_composto':
                books[expected_code]=row['data']
                continue
            key=(row['path'],row['pointer'])
            if key in records:raise ValueError('Ancora original repetida: '+str(key))
            records[key]=row['data']
    if expected_code not in books:raise ValueError('Livro composto ausente')
    return books[expected_code],records


def anchored_value(ref,book,record_index,code):
    if '#' not in ref:raise ValueError('Ancora sem ponteiro')
    path,pointer=ref.split('#',1)
    if path==f'data/book/book-{code.lower()}.json':
        node=book
        for token in pointer.strip('/').split('/'):
            node=node[int(token)] if isinstance(node,list) else node[token]
        return clean(node)
    return clean(record_index[(path,pointer)])


def source_confirmed(row,unit,book,index,code):
    anchors=unit['localizadores']
    if not anchors:raise ValueError('Origem sem localizador')
    for ref in anchors:
        node=anchored_value(ref,book,index,code)
        if node!=row['regra'] and render_string(node)!=row['regra']:
            raise ValueError('Origem divergente: '+code+' '+signature(row)+' '+ref)
    return anchors


def validate_choices(entries,allpending):
    if not isinstance(entries,list):raise ValueError('Decisoes privadas devem ser lista')
    decisions={}; totals=Counter()
    for d in entries:
        if set(d) != {'livro','sha256_registro','tratamento','justificativa','escopo'}:
            raise ValueError('Formato de decisao privada invalido')
        if d['livro'] not in CODES or d['tratamento']!='promover_candidato':
            raise ValueError('Categoria de decisao nao autorizada')
        h=d['sha256_registro']; key=(d['livro'],h)
        if key in decisions or h not in allpending[d['livro']]:
            raise ValueError('Decisao duplicada ou origem nao pendente')
        if len(d['justificativa'])<12 or not isinstance(d['escopo'],str) or not d['escopo']:
            raise ValueError('Falta fundamentacao/escopo')
        decisions[key]=d;totals[d['livro']]+=1
    return decisions,totals


def run(base,checkpoint,zipdir,choices,out,codes=CODES):
    base,checkpoint,zipdir,choices,out=map(Path,(base,checkpoint,zipdir,choices,out))
    if any(out.resolve()==p.resolve() or out.resolve().is_relative_to(p.resolve()) for p in [base,zipdir]):
        raise ValueError('Nao sobrescrever entrada')
    if out.exists() and any(out.iterdir()):raise ValueError('Saida ja preenchida')
    ck=read(checkpoint)
    if ck.get('formato')!='hub-rpg-regras-entrega/9.0':raise ValueError('Checkpoint v9 invalido')
    srcs={}; allpending={}
    for c in codes:
        paths=list(zipdir.glob(c+'-*.zip'))
        if len(paths)!=1 or hash_file(paths[0])!=ck['fontes_privadas_sha256'][c]:
            raise ValueError('ZIP fonte ausente ou alterado: '+c)
        if hash_file(base/'json-consultivos'/f'{c}.json')!=ck['biblioteca_jsons_sha256'][c]:
            raise ValueError('JSON anterior diverge do checkpoint: '+c)
        srcs[c]=paths[0]
        pending=read(base/'auditoria-privada'/f'{c}-pendentes.json')
        if len(pending)!=ck['por_livro'][c]['pendentes_v9']:
            raise ValueError('Fila anterior diverge do checkpoint: '+c)
        allpending[c]={signature(row) for row in pending}
        if len(allpending[c])!=len(pending):raise ValueError('Duplicado na fila original')
    decisions,selected_count=validate_choices(read(choices),allpending)
    counts=Counter();bybook={}; used=set()
    for c in codes:
        original=read(base/'json-consultivos'/f'{c}.json')
        pending=read(base/'auditoria-privada'/f'{c}-pendentes.json')
        units=read(base/'auditoria-privada'/f'{c}-decisoes-por-registro.json')
        byhash={r['sha256_registro']:r for r in units}
        if len(byhash)!=len(units):raise ValueError('Dossie anterior com hash duplicado')
        book,index=source_index(srcs[c],c)
        strings=exact_index(original)
        existing={signature(row) for row in original}
        added=[];linked=[];remain=[];audit=[]
        for row in pending:
            h=signature(row)
            unit=byhash[h]
            if unit.get('status')!='revisao_pendente':raise ValueError('Status de origem inesperado')
            anchors=source_confirmed(row,unit,book,index,c)
            selected=decisions.get((c,h))
            raw=row.get('regra')
            matching=strings.get(raw,set()) if isinstance(raw,str) else set()
            if selected:
                if matching:raise ValueError('Tentativa de promover copia literal existente')
                if h in existing:raise ValueError('Candidato ja existe')
                added.append(row);existing.add(h);used.add((c,h));status='promovido_com_evidencia'
                audit.append({'hash':h,'status':status,'localizadores':anchors,
                              'justificativa':selected['justificativa'],'escopo':selected['escopo'],
                              'validacao_semantica_integral':False})
            elif len(matching)==1:
                target=next(iter(matching))
                linked.append({'hash':h,'candidato_destino_sha256':target,
                               'registro_original':row,'localizadores':anchors,
                               'criterio':'igualdade_integral_texto_no_mesmo_livro'})
                status='conteudo_exato_ja_incorporado'
                audit.append({'hash':h,'status':status,'localizadores':anchors,
                              'alvo':target,'validacao_semantica_integral':False})
            else:
                remain.append(row);status='pendente'
                audit.append({'hash':h,'status':status,'localizadores':anchors,
                              'motivo':'sem_prova_de_duplicacao_unica_ou_promocao',
                              'validacao_semantica_integral':False})
        if len(pending)!=len(added)+len(linked)+len(remain):raise ValueError('Conservacao local')
        if len(existing)!=len(original)+len(added):raise ValueError('Candidatos duplicados')
        dest=out/'json-consultivos'/f'{c}.json'
        write(dest,original+added)
        private=out/'auditoria-privada'
        write(private/f'{c}-pendentes.json',remain)
        write(private/f'{c}-vinculos-integrais.json',linked)
        write(private/f'{c}-decisoes-lote.json',audit)
        result={'candidatos_anteriores':len(original),'promovidos':len(added),
                'vinculados':len(linked),'pendentes_anteriores':len(pending),
                'pendentes_atuais':len(remain),'candidatos_atuais':len(original)+len(added)}
        bybook[c]=result
        counts.update({k:v for k,v in result.items() if k in ('promovidos','vinculados','pendentes_atuais','candidatos_atuais')})
    if used!=set(decisions):raise ValueError('Decisao sem uso')
    if counts['pendentes_atuais']+counts['vinculados']+counts['promovidos']!=sum(ck['por_livro'][c]['pendentes_v9'] for c in codes):
        raise ValueError('Multiconjunto sem conservacao')
    cknew={'formato':'hub-rpg-regras/lote-reconciliacao-conservador-1',
           'antecessor_commit':ck['commit_verificado'],
           'base_sha256':ck['biblioteca_jsons_sha256'],
           'fontes_sha256':ck['fontes_privadas_sha256'],
           'totais':dict(counts),'por_livro':bybook,
           'sha256_json':{c:hash_file(out/'json-consultivos'/f'{c}.json') for c in codes},
           'estado':'consultivo_nao_homologado',
           'gates':{'extracao_estrutural':True,'conservacao':True,'homologacao_semantica_integral':False,
                    'completude_editorial':False,'importacao_hub':False,'merge':False,'deploy':False}}
    write(out/'checkpoint-lote.json',cknew)
    return cknew


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--v9',required=True,type=Path)
    parser.add_argument('--checkpoint',required=True,type=Path)
    parser.add_argument('--zip-dir',required=True,type=Path)
    parser.add_argument('--decisoes',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    print(json.dumps(run(args.v9,args.checkpoint,args.zip_dir,args.decisoes,args.output)['totais'],ensure_ascii=False))