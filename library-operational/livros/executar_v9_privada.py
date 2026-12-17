#!/usr/bin/env python3
"""Extensão incremental do RPG Extractor: conciliação privada, sem redes.

Consulta a biblioteca v7 recuperada com o pipeline original. Decisões editoriais
privadas entram somente por arquivo assinado localmente; nem o código público nem
seus testes contêm regras dos livros. Não homologa automaticamente registros.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import json
import re
import zipfile

from resolver_pendencias_com_evidencias_v7 import CODES, signature
from verificar_tabelas_formulas_privadas import run as test_mechanics

ALLOWED_EDITIONS = {'classic', 'one'}
WEIGHT = re.compile(r'^\s*(\d+(?:[.,]\d+)?)\s*lb\.?\s*$', re.I)
COST_SUFFIX = re.compile(r'\s+\([\d,.]+\s+(?:GP|SP|CP|EP|PP)\)$', re.I)
EDITORIAL_KEYS = {'page','source','referenceSources','otherSources','srd','srd52','credits','authors', 'originalPage'}


def read(path): return json.loads(Path(path).read_text(encoding='utf-8'))

def save(path, data):
    path = Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def digest(path):
    h=sha256()
    with open(path,'rb') as f:
        for buf in iter(lambda:f.read(1024*1024), b''):h.update(buf)
    return h.hexdigest()

def audit_digest(row):
    # O extrator v5 calcula o hash com separadores padrão (não compactos).
    return sha256(json.dumps(row,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def prune_editions(node,recorded,path='$'):
    if isinstance(node,dict):
        result={}
        for key,value in node.items():
            if key=='edition':
                if value not in ALLOWED_EDITIONS:raise ValueError('Edição desconhecida no payload')
                recorded.append({'ponteiro':path+'/edition','valor_original':value})
                continue
            if key in EDITORIAL_KEYS:raise ValueError('Metadado editorial na biblioteca: '+key)
            result[key]=prune_editions(value,recorded,path+'/'+key)
        return result
    if isinstance(node,list):return [prune_editions(v,recorded,path+'/'+str(i)) for i,v in enumerate(node)]
    return node

def index_anchors(v5,code):
    data=read(Path(v5)/'revisao-bruta'/f'{code}-auditoria-interna.json')
    byhash=defaultdict(set)
    for r in data:
        if r.get('hash') and r.get('anchor'):byhash[r['hash']].add(r['anchor'])
    return byhash

def book_payload(zip_path,code):
    with zipfile.ZipFile(zip_path) as z:
        if z.testzip():raise ValueError('CRC inválido para '+code)
        manifest=json.loads(z.read('manifesto.json'))
        if manifest.get('code')!=code or manifest.get('bloquear_importacao') is not True:
            raise ValueError('Escopo do ZIP inválido: '+code)
        for line in z.open('registros.jsonl'):
            r=json.loads(line)
            if r.get('partition')=='livro_composto':return r['data']
    raise ValueError('Livro composto ausente: '+code)

def parent_name_at(book,anchor,expected_file):
    filename,sep,pointer=anchor.partition('#')
    if not sep or filename!=expected_file:raise ValueError('Localizador fora do livro')
    node=book;names=[]
    for key in pointer.strip('/').split('/'):
        if isinstance(node,dict) and isinstance(node.get('name'),str):names.append(node['name'])
        node=node[int(key)] if isinstance(node,list) else node[key]
    return node,names

def ability_in_node(node,value):
    if isinstance(node,dict):
        if node.get('name')=='Ability:' and node.get('entries')==[value]:return True
        return any(ability_in_node(v,value) for v in node.values())
    if isinstance(node,list):return any(ability_in_node(v,value) for v in node)
    return False

def verified_equipment_mirror(code,row,anchors,book,candidates):
    # Somente enunciados órfãos com todos os seus localizadores reconciliados.
    if code!='XPHB' or row.get('categoria')!='regra_de_capitulo' or row.get('nome') not in ('Weight:','Ability:'):
        return None
    if not anchors:return None
    matches=[]
    byname=defaultdict(list)
    for r in candidates:
        if r['categoria'] in ('item','baseitem'):
            byname[r['nome'].casefold()].append(r)
    for anchor in sorted(anchors):
        node,names=parent_name_at(book,anchor,'data/book/book-xphb.json')
        if node!=row['regra']:return None
        parent=next((x for x in reversed(names) if x not in ('Weight:','Ability:')),None)
        if not parent:return None
        candidate_name=COST_SUFFIX.sub('',parent)
        options=byname[candidate_name.casefold()]
        if len(options)!=1:return None
        target=options[0];value=row['regra'];d=target['regra']
        if row['nome']=='Weight:':
            mt=WEIGHT.fullmatch(value)
            if not mt or not isinstance(d,dict) or d.get('weight')!=float(mt.group(1).replace(',','.')):
                return None
            motive='peso_no_item_canonico'
        else:
            if not isinstance(d,dict) or not ability_in_node(d,value):return None
            motive='habilidade_no_item_canonico'
        matches.append({'localizador':anchor,'entidade':target['nome'],'candidato_sha256':signature(target),
                        'criterio':motive})
    if len(matches)!=len(anchors):raise ValueError('Vínculos não conservados')
    return matches

def scan_signals(row):
    data=row['regra']
    words=data if isinstance(data,str) else json.dumps(data,ensure_ascii=False)
    flags=[]
    for key,expr in (
        ('condicao',r'(?i)\b(?:if|when|unless|until|provided that|only if)\b'),
        ('quantidade',r'\d'),
        ('procedimento',r'(?i)\b(?:choose|determine|record|describe|calculate|set|roll|assign|decide)\b'),
        ('dado_aleatorio',r'(?i)\b\d+d(?:4|6|8|10|12|20|100)\b'),
        ('referencia_editorial',r'(?i)\b(?:this book|chapter|appendix|edition|see page)\b'),
        ('texto_narrativo',r'(?i)\b(?:lore|legend|history|story|tale|appearance|personality)\b')
    ):
        if re.search(expr,words):flags.append(key)
    return flags

def lookup_legacy(zip_dir,v6,output,codes=CODES):
    # APENAS LOCALIZA; dados antigos com marca de SRD não são usados como regras.
    allzips={}
    for c in codes:
        m=list(Path(zip_dir).glob(c+'-*.zip'))
        if len(m)!=1:raise ValueError('ZIP não único: '+c)
        allzips[c]=m[0]
    archive_refs=defaultdict(list);original={}
    for c,path in allzips.items():
        with zipfile.ZipFile(path) as z:
            original[c]={r['id']:r for line in z.open('registros.jsonl') if (r:=json.loads(line)).get('partition')!='livro_composto'}
            for line in z.open('dependencias/materializadas.jsonl'):
                r=json.loads(line);d=r.get('data') or {}
                k=(r.get('category'),str(d.get('name','')).casefold(),str(d.get('source','')).upper())
                archive_refs[k].append({'pacote':c,'id_origem':r['id'],'marcador_srd':bool(d.get('srd') or d.get('basicRules'))})
    out={};stat=Counter()
    for c in codes:
        original_deps=read(Path(v6)/'auditoria-privada/dependencias'/f'{c}-herancas.json')
        refs=[]
        for d in original_deps:
            if d.get('status')!='base_ausente_ou_externa':continue
            row=original[c].get(d['identificador_privado'])
            if not row:raise ValueError('Dependência sem origem local')
            cp=row.get('data',{}).get('_copy')
            if not isinstance(cp,dict):raise ValueError('Dependência sem _copy')
            key=(d['categoria'],str(cp.get('name','')).casefold(),str(cp.get('source','')).upper())
            matches=archive_refs.get(key,[])
            status='copia_de_legado_presente_mas_nao_normativa' if matches else 'base_legada_ausente'
            stat[status]+=1
            refs.append({'id_origem':d['identificador_privado'],'nome':d['nome'],
                         'base_requerida':{'nome':cp.get('name'),'edicao':cp.get('source')},
                         'correspondencias_diagnosticas':matches,
                         'status':status,'materializacao_semantica':False,
                         'substituicao_por_2024':False})
        out[c]=refs
        save(output/(c+'-herancas-pendentes.json'),refs)
    return dict(stat),{c:len(x) for c,x in out.items()}

def run(v7,v5,v6,zip_dir,decisions_file,out,codes=CODES):
    v7,v5,v6,zip_dir,out=map(Path,(v7,v5,v6,zip_dir,out))
    if out.resolve() in (v7.resolve(),v5.resolve(),v6.resolve(),zip_dir.resolve()) or out.resolve().is_relative_to(v7.resolve()):
        raise ValueError('Saída separada obrigatória')
    if out.exists() and any(out.iterdir()):raise ValueError('Não sobrescrever entrega existente')
    check=read(v7/'checkpoint-v7.json')
    if check.get('format')!='hub-rpg-regras/7.0':raise ValueError('Checkpoint v7 inválido')
    ck6=read(v6/'checkpoint-privado-v6.json')
    if ck6.get('format')!='hub-rpg-regras/6.0':raise ValueError('Checkpoint v6 inválido')
    ck5=read(v5/'checkpoint-privado.json')
    if ck5.get('format')!='hub-rpg-regras/5.0':raise ValueError('Checkpoint v5 inválido')
    integrity=read(v5/'auditoria/integridade-editorial.json')
    for bookcode in codes:
        zips=list(zip_dir.glob(bookcode+'-*.zip'))
        if len(zips)!=1 or digest(zips[0])!=integrity[bookcode]['sha256_zip']:
            raise ValueError('Fonte privada divergente: '+bookcode)
        if digest(v6/'json-consultivos'/f'{bookcode}.json')!=ck6['sha256_json'][bookcode+'.json']:
            raise ValueError('Biblioteca v6 divergente: '+bookcode)
        before=read(v6/'json-consultivos'/f'{bookcode}.json')
        after=read(v7/'json-consultivos'/f'{bookcode}.json')
        if after[:len(before)]!=before:raise ValueError('Conservação v6-v7 falhou: '+bookcode)
    selected=read(decisions_file)
    if not isinstance(selected,list):raise ValueError('Decisões inválidas')
    decisions=defaultdict(dict)
    for d in selected:
        if set(d)!= {'livro','hash_original','nome','regra_normalizada','tipo','justificativa'}:raise ValueError('Formato de decisão inadequado')
        if d['livro'] not in codes or d['hash_original'] in decisions[d['livro']]:raise ValueError('Decisão repetida/inválida')
        if not isinstance(d['regra_normalizada'],str) or len(d['regra_normalizada'].strip())<8:raise ValueError('Regra normalizada vazia')
        if re.search(r'(?i)\b(?:see chapter|see page|in this book|chapter \d+|appendix [A-Z])\b',d['regra_normalizada']):
            raise ValueError('Regra mantém referências editoriais')
        decisions[d['livro']][d['hash_original']]=d
    out.mkdir(parents=True,exist_ok=True)
    private=out/'auditoria-privada';(out/'json-consultivos').mkdir(exist_ok=True);private.mkdir(exist_ok=True)
    stats={};allcounts=Counter();chosen=set()
    for c in codes:
        before=v7/'json-consultivos'/f'{c}.json'
        if digest(before)!=check['sha256_json'][c+'.json']:raise ValueError('Hash v7 divergente: '+c)
        base=read(before);pending=read(v7/'auditoria-privada'/f'{c}-pendentes.json')
        if len(base)!=check['por_livro'][c]['candidatos'] or len(pending)!=check['por_livro'][c]['pendentes']:
            raise ValueError('Contagem v7 divergente: '+c)
        if len({signature(x) for x in base})!=len(base):raise ValueError('Duplicado v7')
        byhash=index_anchors(v5,c)
        unique_anchors=[{**r,'localizadores':sorted(byhash[audit_digest(r)])} for r in pending]
        if any(not x['localizadores'] for x in unique_anchors):raise ValueError('Rastro pendente sem origem')
        zips=list(zip_dir.glob(c+'-*.zip'))
        if len(zips)!=1:raise ValueError('ZIP ausente: '+c)
        book=book_payload(zips[0],c) if c=='XPHB' else None
        new=[];linked=[];remaining=[];unit=[];transforms=[]
        index={signature(row) for row in base}
        for i,r in enumerate(base):
            edits=[]
            normalized=prune_editions(r,edits)
            if edits:transforms.append({'indice_original':i,'sha256_original':signature(r),
                                       'sha256_normalizado':signature(normalized),'edicoes_retiradas':edits})
            if set(normalized)!={'categoria','nome','regra'}:raise ValueError('Envelope inesperado')
            new.append(normalized)
        for r in pending:
            h=signature(r);a=sorted(byhash[audit_digest(r)])
            selected=decisions[c].get(h)
            mirror=verified_equipment_mirror(c,r,a,book,base) if book is not None else None
            if selected and mirror:raise ValueError('Decisão incompatível: promoção e vínculo')
            if selected:
                if selected['nome']!=r['nome'] or r['categoria']!='regra_de_capitulo':raise ValueError('Identidade de promoção divergente')
                if not isinstance(r['regra'],str):raise ValueError('Tipo da fonte divergente')
                outrow={'categoria':r['categoria'],'nome':r['nome'],'regra':selected['regra_normalizada']}
                if signature(outrow) in index:raise ValueError('Novo candidato duplicado')
                new.append(outrow);index.add(signature(outrow));chosen.add((c,h))
                state='promovido_para_consulta';allcounts['promovidos']+=1
            elif mirror is not None:
                state='vinculado_equipamento_existente';linked.append({'hash':h,'registro_original':r,'vinculos':mirror});allcounts['vinculados']+=1
            else:
                state='revisao_pendente';remaining.append(r);allcounts['pendentes']+=1
            unit.append({'sha256_registro':h,'sha256_fonte_original':audit_digest(r),'nome':r['nome'],
                         'categoria':r['categoria'],'localizadores':a,'status':state,
                         'sinais_indicativos':scan_signals(r),
                         'semantica_homologada':False,
                         'justificativa':selected['justificativa'] if selected else ('espelho_integral_comprovado' if mirror is not None else None)})
        if len(base)+len(pending)!=len(new)+len(remaining)+len(linked):raise ValueError('Conservação v9 falhou '+c)
        if len({signature(x) for x in new})!=len(new):raise ValueError('Duplicatas após exportação')
        save(out/'json-consultivos'/f'{c}.json',new)
        save(private/f'{c}-pendentes.json',remaining)
        save(private/f'{c}-decisoes-por-registro.json',unit)
        save(private/f'{c}-vinculos-duplicacoes.json',linked)
        save(private/f'{c}-transformacoes-editoriais.json',transforms)
        stats[c]={'candidatos_v7':len(base),'novos_semanticos_consultivos':len(new)-len(base),
                  'candidatos_v9':len(new),'vinculos_sem_duplicacao':len(linked),
                  'pendentes_v7':len(pending),'pendentes_v9':len(remaining),
                  'transformacoes_de_edition':len(transforms),
                  'rastreabilidade_pendencias':len(unit),
                  'localizadores_multiplos':sum(len(x['localizadores'])>1 for x in unit)}
    expected={(c,h) for c,subset in decisions.items() for h in subset}
    if expected!=chosen:raise ValueError('Decisões sem correspondência')
    legacy_dir=private/'bases-legadas';legacy_dir.mkdir(exist_ok=True)
    old_bases,old_per_book=lookup_legacy(zip_dir,v6,legacy_dir,codes)
    allcounts['sem_base_legada_resolvida']=0
    mechanical=test_mechanics(out/'json-consultivos',private/'testes-mecanicos',codes=codes)
    checksum={f'{c}.json':digest(out/'json-consultivos'/f'{c}.json') for c in codes}
    source_digest={c:digest(next(zip_dir.glob(c+'-*.zip'))) for c in codes}
    checkpoint={'formato':'hub-rpg-regras/9.0-reconstruido-incremental','gerado_utc':datetime.now(timezone.utc).isoformat(),
        'origem':'pipeline existente v5->v6->v7 e decisões incrementais privadas',
        'por_livro':stats,'totais':{k:sum(x.get(k,0) for x in stats.values()) for k in next(iter(stats.values()))},
        'contagem_operacoes':dict(allcounts),'base_legacy':old_bases,'herancas_por_livro':old_per_book,
        'sha256_v7':check['sha256_json'],'sha256_v9':checksum,'sha256_zips':source_digest,
        'auditoria_mecanica':mechanical,
        'gates':{'reconciliacao_estrutural':True,'auditoria_documental_independente':False,
                 'homologacao_semantica_integral':False,'completude_editorial':False,
                 'importacao_hub':False,'deploy':False}}
    save(out/'checkpoint-privado-v9.json',checkpoint)
    return checkpoint

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--v7',type=Path,required=True);p.add_argument('--v6',type=Path,required=True)
    p.add_argument('--v5',type=Path,required=True);p.add_argument('--zip-dir',type=Path,required=True)
    p.add_argument('--decisions',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    c=run(a.v7,a.v5,a.v6,a.zip_dir,a.decisions,a.output)
    print(json.dumps({'totais':c['totais'],'herancas':c['base_legacy']},ensure_ascii=False,indent=2))