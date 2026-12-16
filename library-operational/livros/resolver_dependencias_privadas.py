#!/usr/bin/env python3
"""Materialização sintática conservadora de _copy/_versions dos seis ZIPs.

Fontes exclusivamente locais; nenhuma regra é homologada só por composição.
Toda falha ou ambiguidade recebe um registro verificável. Não descarta as
operações originais nem mistura fontes/edições para completar lacunas.
"""
from __future__ import annotations
import argparse
from collections import Counter,defaultdict
from copy import deepcopy
import hashlib
import json
import re
from pathlib import Path
from zipfile import ZipFile
from extrair_exaustivo_privado import CODES,clean

ID_KEYS=('shortName','className','classSource','subclassShortName','subclassSource','level','abbreviation','school')
IGNORED_PARTITIONS={'adaptador_foundry','indice_magias','fragmento_fonte_secundaria','metadados','livro_composto','fragmento_criterio'}
MEDIA_KEYS={'images','image','img','tokenUrl','altArt','foundryTokenScale','hasToken'}


def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True).encode()).hexdigest()


def read_records(path):
    with ZipFile(path) as z:
        if z.testzip() is not None:raise ValueError('CRC da fonte inválido')
        return [json.loads(line) for line in z.open('registros.jsonl')]


def select_base(target, index):
    cp=target['data']['_copy']
    key=(target['category'],cp.get('name'),cp.get('source'))
    candidates=[r for r in index.get(key,[]) if r.get('id')!=target['id']]
    # Algumas copias de itemType identificam a base por abreviacao e fonte.
    # Nao interpretar abreviacao sem correspondencia unica, categoria e source.
    if not candidates and not cp.get('name') and cp.get('abbreviation') and cp.get('source'):
        candidates=[r for matches in index.values() for r in matches
                    if r.get('id')!=target['id'] and r.get('category')==target['category']
                    and isinstance(r.get('data'),dict)
                    and r['data'].get('source')==cp['source']
                    and r['data'].get('abbreviation')==cp['abbreviation']]
    for attr in ID_KEYS:
        if attr in cp:
            candidates=[r for r in candidates if r['data'].get(attr)==cp[attr]]
    # Nunca usar um adaptador de VTT como fonte autoritativa.
    candidates=[r for r in candidates if r.get('partition') not in IGNORED_PARTITIONS]
    if len(candidates)==1:return candidates[0],'unica'
    if len(candidates)==0:return None,'base_ausente_ou_externa'
    # Sem categoria discriminante, não selecionar registro arbitrário.
    return None,'base_ambigua'


def mod_one(data,prop,mod):
    if not isinstance(mod,dict):raise ValueError('operacao_invalida')
    mode=mod.get('mode')
    if mode in ('prependArr','appendArr'):
        values=mod.get('items')
        items=deepcopy(values if isinstance(values,list) else [values])
        base=data.get(prop,[])
        if not isinstance(base,list):raise ValueError('campo_nao_lista:'+prop)
        data[prop]=items+base if mode=='prependArr' else base+items
        return
    if mode=='setProp':
        data[prop]=deepcopy(mod['value'])
        return
    if mode=='replaceTxt':
        pattern=mod.get('replace')
        replacement=mod.get('with')
        if not isinstance(pattern,str) or not isinstance(replacement,str):
            raise ValueError('padrao_replaceTxt_invalido')
        if len(pattern)>300:raise ValueError('regex_de_tamanho_inseguro')
        regex=re.compile(pattern)
        def sub(obj):
            if isinstance(obj,str):return regex.sub(lambda m:replacement,obj)
            if isinstance(obj,list):return [sub(x) for x in obj]
            if isinstance(obj,dict):
                return {k:sub(v) if k not in ('source','page','id','uid','href','url') else v for k,v in obj.items()}
            return obj
        if prop=='*':
            for k in list(data):
                if k not in ('source','page','id','uid','_copy','_versions','href'):
                    data[k]=sub(data[k])
        elif prop in data:
            data[prop]=sub(data[prop])
        else:raise ValueError('campo_replaceTxt_ausente:'+prop)
        return
    current=data.get(prop)
    if not isinstance(current,list):raise ValueError('campo_nao_lista:'+prop)
    if mode=='removeArr':
        names=mod.get('names',[])
        if isinstance(names,str):names=[names]
        if not isinstance(names,list) or not names:raise ValueError('nomes_removeArr_invalidos')
        for name in names:
            indexes=[i for i,row in enumerate(current) if isinstance(row,dict) and row.get('name')==name]
            if len(indexes)!=1:raise ValueError('removeArr_nome_ausente_ou_duplicado:'+str(name))
            current.pop(indexes[0])
        return
    if mode=='renameArr':
        rename=mod.get('renames')
        pairs=rename if isinstance(rename,list) else [rename]
        for item in pairs:
            if not isinstance(item,dict):raise ValueError('renameArr_config_invalido')
            old,new=item.get('rename'),item.get('with')
            matches=[x for x in current if isinstance(x,dict) and x.get('name')==old]
            if len(matches)!=1:raise ValueError('renameArr_nome_ausente_ou_duplicado:'+str(old))
            matches[0]['name']=new
        return
    if mode=='replaceArr':
        replace=mod.get('replace'); payload=mod.get('items')
        replacement=deepcopy(payload if isinstance(payload,list) else [payload])
        if isinstance(replace,dict) and type(replace.get('index'))==int:
            idx=replace['index']
            if not 0<=idx<len(current):raise ValueError('replaceArr_indice_invalido')
        elif isinstance(replace,str):
            hits=[i for i,x in enumerate(current) if isinstance(x,dict) and x.get('name')==replace]
            if len(hits)!=1:raise ValueError('replaceArr_nome_ausente_ou_duplicado:'+replace)
            idx=hits[0]
        else:raise ValueError('replaceArr_localizador_desconhecido')
        current[idx:idx+1]=replacement
        return
    raise ValueError('modo_nao_suportado:'+str(mode))


def apply_mod(data,mods):
    if not isinstance(mods,dict):raise ValueError('estrutura_de_modificacao_invalida')
    receipts=[]
    for prop,steps in mods.items():
        commands=steps if isinstance(steps,list) else [steps]
        for operation in commands:
            before=digest(data.get(prop) if prop!='*' else data)
            mod_one(data,prop,operation)
            after=digest(data.get(prop) if prop!='*' else data)
            receipts.append({'campo':prop,'modo':operation.get('mode') if isinstance(operation,dict) else '?',
                             'antes':before,'depois':after})
    return receipts


def apply_copy(target,base):
    data=deepcopy(base)
    cp=target['_copy']
    ops=apply_mod(data,cp.get('_mod',{}))
    # Campos próprios da entrada-filha têm precedência; exceções nunca são fundidas implicitamente.
    for k,v in target.items():
        if k!='_copy':data[k]=deepcopy(v)
    return data,ops


def resolve_record(r,index,stack=()):
    if not isinstance(r.get('data'),dict):return None,[], 'sem_dados'
    if r.get('id') in stack:return None,[], 'ciclo_de_heranca'
    if '_copy' not in r['data']:
        return deepcopy(r['data']),[], 'base_explicita'
    base,status=select_base(r,index)
    if base is None:return None,[],status
    parent,parent_log,parent_status=resolve_record(base,index,stack+(r['id'],))
    if parent is None:return None,parent_log,'base_dependente:'+parent_status
    try:
        composed,log=apply_copy(r['data'],parent)
        return composed,parent_log+log,'composicao_sintatica'
    except (ValueError,KeyError,TypeError,IndexError,re.error) as ex:
        return None,parent_log,'operacao_nao_resolvida:'+str(ex)


def variants_of(r,resolved_base):
    versions=r['data'].get('_versions',[])
    for i,v in enumerate(versions):
        if not isinstance(v,dict):
            yield {'indice':i,'status':'variante_invalida'};continue
        if resolved_base is None:
            yield {'indice':i,'status':'base_da_variante_ausente','nome':v.get('name')};continue
        base=deepcopy(resolved_base)
        base.pop('_versions',None)
        try:
            log=apply_mod(base,v.get('_mod',{}))
            for k,value in v.items():
                if k not in ('_mod','_preserve'):
                    base[k]=deepcopy(value)
            yield {'indice':i,'status':'variante_materializada_sintaticamente',
                   'nome':v.get('name'),'regra':clean(base),'operacoes':log,
                   'digest_original':digest(v)}
        except (ValueError,KeyError,TypeError,IndexError,re.error) as err:
            yield {'indice':i,'status':'variante_com_operacao_nao_resolvida',
                   'nome':v.get('name'),'erro':str(err),'digest_original':digest(v)}


def analyze_book(code,path,outdir):
    outdir=Path(outdir);outdir.mkdir(parents=True,exist_ok=True)
    records=read_records(path);index=defaultdict(list)
    for rec in records:
        d=rec.get('data')
        if (isinstance(d,dict) and d.get('name') and d.get('source')
                and rec.get('partition')!='livro_composto'):
            index[(rec.get('category'),d['name'],d['source'])].append(rec)
    copies=[];versions=[];counts=Counter()
    for r in records:
        d=r.get('data')
        if not isinstance(d,dict) or r.get('partition')=='livro_composto':continue
        if '_copy' in d:
            resolved,log,status=resolve_record(r,index)
            counts['copy_'+status.split(':')[0]]+=1
            copies.append({'categoria':r['category'],'nome':d.get('name'),
                           'identificador_privado':r['id'],'status':status,
                           'regra_materializada':clean(resolved) if resolved is not None else None,
                           'operacoes':log,
                           'homologacao_semantica':False})
        if isinstance(d.get('_versions'),list):
            base,_,base_status=resolve_record(r,index)
            for variant in variants_of(r,base):
                counts['version_'+variant['status']]+=1
                versions.append({'categoria':r['category'],'nome_base':d.get('name'),
                                 'identificador_privado':r['id'],**variant,
                                 'homologacao_semantica':False})
    (outdir/f'{code}-herancas.json').write_text(json.dumps(copies,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    (outdir/f'{code}-variantes.json').write_text(json.dumps(versions,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return {'codigo':code,'herancas_total':len(copies),'variantes_total':len(versions),**dict(counts),
            'estado':'materializacao_sintatica_nao_e_homologacao','bloquear_importacao':True}


def run(zipdir,outdir):
    stats={}
    for code in CODES:
        paths=list(Path(zipdir).glob(code+'-*.zip'))
        if len(paths)!=1:raise ValueError('ZIP ausente ou ambiguo: '+code)
        stats[code]=analyze_book(code,paths[0],outdir)
    (Path(outdir)/'relatorio-dependencias.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return stats


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--zip-dir',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(run(args.zip_dir,args.output),ensure_ascii=False,indent=2))