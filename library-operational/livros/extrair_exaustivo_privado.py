#!/usr/bin/env python3
"""Auditoria integral dos registros dos seis ZIPs privados do RPG Extractor.

Nenhum dado de livro é enviado para redes ou repositórios. A extração diferencia
regra candidata de bloco que requer revisão. A cobertura estrutural de 100% dos
registros NÃO equivale à certificação de todas as regras do livro.
"""
from __future__ import annotations
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import re
import zipfile

CODES = ('XPHB', 'XDMG', 'XMM', 'TCE', 'MTF', 'XGE')
MECHANICAL = frozenset(('action', 'condition', 'disease', 'sense', 'skill', 'variantrule',
    'feat', 'class', 'subclass', 'classFeature', 'subclassFeature', 'optionalfeature',
    'race', 'subrace', 'background', 'spell', 'monster', 'legendaryGroup', 'item',
    'itemGroup', 'baseitem', 'itemType', 'itemProperty', 'itemMastery', 'magicvariant',
    'reward', 'vehicle', 'object', 'trap', 'hazard', 'facility', 'boon', 'cult',
    'psionic', 'language', 'table', 'tableGroup', 'itemTypeAdditionalEntries', 'charoption'))
METADATA_KEYS = frozenset(('source','page','originalPage','pageOriginal','pageNumber',
    'additionalSources','otherSources','referenceSources','reprintedAs','srd','srd52',
    'basicRules','basicRules2024','citation','credits','credit','authors','author',
    'url','href','img','image','images','tokenUrl','tokenCredit','hasToken',
    'hasFluff','hasFluffImages','sourceJson','sourceId','id','uid','_id',
    '_version','_prop','_edition','_displayName','_versions','_copy',
    'colStyles','style','styles','classNameSource','classSource','subclassSource'))
MEDIA_TYPES = frozenset(('image','gallery','galleryRow','inlineImage','video','audio',
    'flowchart','galleryImage','map','section-divider'))
CONTENT_KEYS = frozenset(('entries','entry','items','rows','footnotes','colLabels',
    'headerEntries','footerEntries','text','caption','description','data',
    'tables','sections','entriesHigherLevel','nestedEntries','rules','cells','result','effect','formula'))
RULE_WORDS = re.compile(r'(?i)(?:\b(?:can|may|must|cannot|can.t|only|never|always|'
    r'when|whenever|until|unless|if|as long as|require[ds]?|prerequisite|'
    r'action|reaction|attack|damage|saving throw|ability check|skill check|'
    r'advantage|disadvantage|proficien(?:t|cy)|spell|roll|dice|die|'
    r'hit points?|temporary hit points?|armor class|AC|initiative|'
    r'rest|concentration|resistance|immune|speed|movement|'
    r'distance|radius|range|level|turn|round|target|creature|'
    r'exhaustion|condition|duration|weapon|armor|light|darkness|'
    r'charge[ds]?|regain|recover|use|cost|slot|short rest|long rest)\b|'
    r'\b\d+d\d+\b|\bDC\s*\d+\b|\+\d+\b)')
RULE_TAG = re.compile(r'\{@(?:dice|damage|hit|dc|condition|action|spell|chance|recharge|'
                      r'variantrule|skill|status|atk|h|hom|item|filter)\b')
TAG = re.compile(r'\{@([a-zA-Z0-9][\w-]*)\s*([^{}]*?)\}')
NONRULE_HEADINGS = re.compile(r'(?i)^(credits?|acknowledg(?:e)?ments?|copyright|index|contents|'
    r'foreword|preface)$')


def render_string(value):
    """Converte tags de apresentação preservando semântica mecânica explícita.

    Não apaga tokens 5e.tools como Hit, Saving Throw, DC ou rolagem de ataque.
    Links internos conservam apenas o rótulo visível, sem páginas/publicações.
    Regras não declaradas na origem jamais são completadas por inferência.
    """
    if not isinstance(value, str):return value
    def repl(m):
        kind,body=m.group(1),m.group(2)
        first=body.split('|',1)[0].strip()
        fixed={
            'h':'Hit:', 'hom':'Hit or Miss:',
            'actSaveFail':'Failed Save:', 'actSaveSuccess':'Successful Save:',
            'actSaveSuccessOrFail':'Successful or Failed Save:',
            'actTrigger':'Trigger:', 'actResponse':'Response:',
            'hitYourSpellAttack':'spell attack bonus',
        }
        if kind in fixed:return fixed[kind]
        if kind=='actSaveFailBy':
            return 'Failed Save by '+first+':' if first else 'Failed Save by:'
        if kind=='dc':return 'DC '+first
        if kind=='hit' and re.fullmatch(r'-?\d+',first):
            return first if first.startswith('-') else '+'+first
        if kind=='actSave':return 'Saving Throw ('+first.upper()+'):' if first else 'Saving Throw:'
        if kind in ('atk','atkr'):
            return 'Attack Roll ('+first+'):' if first else 'Attack Roll:'
        if kind=='chance':return first+'% chance' if first else 'chance (unspecified)'
        if kind=='recharge':return 'Recharge '+first if first else 'Recharge (unspecified)'
        if kind in ('scaledamage','scaledice'):
            fields=body.split('|')
            return kind+'('+'; '.join(fields)+')'
        return first if first else '[tag:'+kind+']'
    for _ in range(12):
        newer=TAG.sub(repl,value)
        if newer==value:break
        value=newer
    return value


def clean(node):
    """Remove campos documentais também nas subestruturas, sem remover números."""
    if isinstance(node,dict):
        if isinstance(node.get('type'),str) and node['type'] in MEDIA_TYPES:return None
        result={}
        for k,v in node.items():
            # _copy/_versions podem guardar operações mecânicas e exceções.
            # Preserva as operações, sem promover a regra-base não resolvida.
            if k == '_copy' and isinstance(v,dict):
                content={}
                for attr in ('name','shortName','className','subclassName'):
                    if isinstance(v.get(attr),str):content[attr]=render_string(v[attr])
                if '_mod' in v:content['operacoes']=clean(v['_mod'])
                if '_templates' in v:
                    # Modelos podem conter parâmetros mecânicos além do nome.
                    content['modelos']=[clean(t) for t in v['_templates'] if isinstance(t,dict)]
                for attr,value in v.items():
                    if attr not in ('name','shortName','className','subclassName','_mod','_templates',
                                    'source','page','_preserve') and not attr.startswith('_'):
                        kept=clean(value)
                        if kept is not None:content[attr]=kept
                if content:result['heranca_de_regra_nao_resolvida']=content
                continue
            if k == '_versions' and isinstance(v,list):
                versions=[]
                for child in v:
                    if not isinstance(child,dict):continue
                    version={}
                    for attr in ('name','shortName'):
                        if isinstance(child.get(attr),str):version[attr]=render_string(child[attr])
                    if '_mod' in child:version['operacoes']=clean(child['_mod'])
                    # Não descartar parâmetros de variantes não previstos numa lista fixa.
                    for attr,value in child.items():
                        if attr in ('name','shortName','_mod','source','page','_preserve') or attr.startswith('_'):
                            continue
                        kept=clean(value)
                        if kept is not None:version[attr]=kept
                    if version:versions.append(version)
                if versions:result['variantes_de_regra_nao_aplicadas']=versions
                continue
            if (k in METADATA_KEYS or k.startswith('_') or k.lower() in ('id','uid')
                or k.lower().endswith('source') or k.lower().endswith('page')
                or 'credit' in k.lower()): continue
            item=clean(v)
            if item is not None:result[k]=item
        return result
    if isinstance(node,list):return [v for x in node if (v:=clean(x)) is not None]
    return render_string(node)


def has_rule_text(text):
    return bool(RULE_WORDS.search(text) or RULE_TAG.search(text))


def text_from(node):
    if isinstance(node,str):return node
    if isinstance(node,list):return ' '.join(map(text_from,node))
    if isinstance(node,dict):
        return ' '.join(text_from(v) for k,v in node.items()
                        if k in CONTENT_KEYS or k in ('name','roll','formula','effect','duration','prerequisite'))
    return ''


def is_meaningful(value):
    return isinstance(value,str) and bool(value.strip())


def walk_book(node,context=(),pointer=''):
    """TODA folha textual funcional vira regra candidata ou revisão explícita.

    Tabelas são unidades atômicas (mantêm colunas, linhas e observações).
    Entradas comuns são segmentadas por parágrafo e bloco de opções.
    Retorna (categoria, titulo, conteudo, ponteiro, situacao).
    """
    if isinstance(node,str):
        if is_meaningful(node):
            txt=render_string(node)
            flag='candidata' if has_rule_text(node) else 'revisar'
            yield ('paragrafo',context[-1] if context else 'Regra',txt,pointer,flag)
        return
    if isinstance(node,list):
        for i,v in enumerate(node):yield from walk_book(v,context,pointer+'/'+str(i))
        return
    if not isinstance(node,dict):return
    if isinstance(node.get('type'),str) and node['type'] in MEDIA_TYPES:return
    name=node.get('name') or node.get('caption')
    title=render_string(name) if isinstance(name,str) and name.strip() else (context[-1] if context else 'Regra')
    next_context=context+((render_string(name),) if isinstance(name,str) and name.strip() else ())
    if node.get('type')=='table' or ('rows' in node and ('colLabels' in node or 'caption' in node)):
        table=clean({k:v for k,v in node.items() if k not in ('name','source','page','id')})
        if table:
            txt=text_from(node)
            flag='candidata' if has_rule_text(txt) else 'revisar'
            yield ('tabela',title,table,pointer,flag)
        # Não percorrer a tabela uma segunda vez.
        return
    for key in ('entries','entry','items','rows','footnotes','headerEntries','footerEntries','text','description','data',
                'tables','sections','entriesHigherLevel','nestedEntries','rules','cells','result','effect','formula'):
        value=node.get(key)
        if value is None:continue
        yield from walk_book(value,next_context,pointer+'/'+key)
    # Parte dos blocos de regra contém exclusivamente parâmetros e nenhum texto.
    if not any(k in node for k in CONTENT_KEYS) and (node.get('type') in ('inset','options','abilityDc','abilityAttackMod','bonus','dice') or any(k in node for k in ('dc','formula','roll','damage','recharge','dice','charges','cost'))):
        payload=clean(node)
        if payload:yield ('bloco',title,payload,pointer,'revisar')


def books(record):
    data=record.get('data') or {}
    for i, book in enumerate(data.get('bookData',[])):
        for j,chapter in enumerate(book.get('data',[])):
            yield from walk_book(chapter,(),f'/bookData/{i}/data/{j}')


def classify_record(r):
    """Regras estruturadas da fonte têm precedência; derivados nunca são oráculos."""
    part,cat,data=r.get('partition'),r.get('category'),r.get('data')
    if part=='entidade_candidata' and isinstance(data,dict):
        if cat in MECHANICAL and data.get('name'):
            return 'candidata','entidade'
        return 'revisar','categoria_nao_mapeada'
    if part=='derivado_ou_demonstracao' and cat in ('table','tableGroup','variantrule'):
        if isinstance(data,dict):
            return ('candidata' if has_rule_text(text_from(data)) else 'revisar'),'tabela_ou_variante'
    if part in ('contexto_nao_classificado','fragmento_copia','complemento'):
        if cat in MECHANICAL or cat.endswith('Fluff') or cat in ('magicItems','itemEntry'):
            if isinstance(data,dict) and has_rule_text(text_from(data)):
                return 'revisar','conteudo_mecanico_em_contexto_secundario'
    # Cartas e baralhos contêm efeitos mecânicos próprios; não são metadados.
    if part=='contexto_nao_classificado' and cat in ('card','deck') and isinstance(data,dict):
        return ('candidata' if has_rule_text(text_from(data)) else 'revisar'),'baralho_efeito_a_conferir'
    # Quickrefs derivadas podem conter efeitos; conferir antes de descartar.
    if part=='derivado_ou_demonstracao' and cat=='data' and isinstance(data,dict):
        if has_rule_text(text_from(data)):
            return 'revisar','regra_em_quickref_derivado'
    # Conteúdos auxiliares podem guardar exceções dentro de _copy e templates.
    # Não excluir antes de auditar, mesmo que sejam narrativos ou gerados.
    if part in ('complemento','contexto_nao_classificado','fragmento_copia','derivado_ou_demonstracao') and isinstance(data,dict):
        if any(key in data for key in ('entries','entry','trait','action','spellcasting',
                                       'entriesTemplate','rows','_versions','_copy',
                                       'lairActions','regionalEffects')):
            return 'revisar','conteudo_auxiliar_com_heranca_ou_corpo'
    if part=='adaptador_foundry':return 'excluido','adaptador_derivado'
    if part=='indice_magias':return 'excluido','indice_sem_texto_de_regra'
    if part=='fragmento_fonte_secundaria':return 'excluido','referencia_externa'
    if part in ('metadados','fragmento_criterio'):return 'excluido','metadados'
    return 'excluido','sem_regra_comprovada'


def export_book(zip_path,code,output,review,counts):
    with zipfile.ZipFile(zip_path) as z:
        bad=z.testzip()
        if bad:raise ValueError('CRC inválido: '+bad)
        manifest=json.loads(z.read('manifesto.json'))
        if manifest.get('code')!=code or manifest.get('bloquear_importacao') is not True:
            raise ValueError('Origem ou gate incompatível: '+code)
        diag=json.loads(z.read('rc4/diagnostico.json'))
        if diag.get('scope',{}).get('publication')!=code:raise ValueError('Escopo divergente: '+code)
        rules=[];pending=[]; internal=[]; seen=set()
        rowcounts=Counter();classifications=Counter();source_anchors=set()
        for n,line in enumerate(z.open('registros.jsonl'),1):
            r=json.loads(line)
            rowcounts['registros']+=1
            source_anchors.add((r.get('path'),r.get('pointer'),r.get('partition')))
            part=r.get('partition');cat=r.get('category');data=r.get('data')
            if part=='livro_composto':
                rowcounts['livros_compostos']+=1
                if cat!='book-'+code.lower():raise ValueError('Livro composto divergente')
                for kind,title,content,ptr,status in books(r):
                    rowcounts['fragmentos_livro']+=1
                    item={'categoria':'regra_de_capitulo','nome':title,'regra':content}
                    if kind=='tabela':item['categoria']='tabela_de_capitulo'
                    payload=json.dumps(item,sort_keys=True,ensure_ascii=False)
                    dest=rules if status=='candidata' else pending
                    if payload not in seen:
                        seen.add(payload);dest.append(item)
                    classifications['livro_'+status]+=1
                    internal.append({'tipo':'livro','anchor':r.get('path','')+'#'+ptr,'status':status,'hash':sha256(payload.encode()).hexdigest()})
                continue
            status,why=classify_record(r)
            classifications[status+'_'+why]+=1
            if status=='excluido':continue
            if not isinstance(data,dict):
                internal.append({'tipo':'invalido','anchor':r.get('id'),'status':'revisar'})
                pending.append({'categoria':cat or 'desconhecido','nome':'Sem nome','regra':'Registro estrutural inválido'})
                continue
            payload={'categoria':cat,'nome':render_string(data.get('name') or data.get('caption') or 'Sem nome'),'regra':clean(data)}
            canonical=json.dumps(payload,sort_keys=True,ensure_ascii=False)
            dest=rules if status=='candidata' else pending
            if canonical not in seen:
                seen.add(canonical);dest.append(payload)
            internal.append({'tipo':'registro','anchor':r.get('id'),'status':status,'motivo':why,'hash':sha256(canonical.encode()).hexdigest()})
        if rowcounts['livros_compostos']!=1:raise ValueError('Livro composto ausente ou duplicado: '+code)
        if not rules or not internal:raise ValueError('Sem registros auditáveis: '+code)
        (output/f'{code}.json').write_text(json.dumps(rules,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        (review/f'{code}-revisar.json').write_text(json.dumps(pending,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        counts[code]={
            'registros_inspecionados':rowcounts['registros'],
            'fragmentos_livro_inspecionados':rowcounts['fragmentos_livro'],
            'regras_candidatas':len(rules),'fragmentos_a_revisar':len(pending),
            'classificacoes':dict(classifications),
            'registros_sem_classificacao':0,
            'livro_composto_unico':True,
            'integridade_crc_zip':'ok',
            'sha256_zip':sha256(Path(zip_path).read_bytes()).hexdigest(),
            'status':'cobertura_estrutural_com_pendencias_nao_homologada',
            'homologacao_integral':False,'importacao_liberada':False,
            'execucao_mecanica_liberada':False,
        }
        (review/f'{code}-auditoria-interna.json').write_text(json.dumps(internal,ensure_ascii=False)+'\n',encoding='utf8')
        return counts[code]


def process(sources,output,review):
    output,review=Path(output).resolve(),Path(review).resolve()
    if output==review or output.is_relative_to(review) or review.is_relative_to(output):
        raise ValueError('Pasta de auditoria deve ser separada da saída final')
    if len(sources)!=len(set(sources)) or any(x not in CODES for x in sources):
        raise ValueError('Livros inválidos')
    for code,p in sources.items():
        if not Path(p).is_file():raise ValueError('Arquivo ausente: '+code)
    output.mkdir(parents=True,exist_ok=True);review.mkdir(parents=True,exist_ok=True)
    report={}
    for code,p in sources.items():export_book(p,code,output,review,report)
    (review/'relatorio-auditoria.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return report


def main():
    parser=argparse.ArgumentParser(description='Varrer todas as partições de seis ZIPs privados')
    parser.add_argument('--zip-dir',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--review-dir',type=Path,required=True)
    parser.add_argument('--book',action='append',choices=CODES)
    args=parser.parse_args()
    sources={}
    for code in args.book or CODES:
        found=list(args.zip_dir.glob(code+'-*.zip'))
        if len(found)!=1:parser.error(f'{code}: esperado 1 ZIP; encontrados {len(found)}')
        sources[code]=found[0]
    report=process(sources,args.output,args.review_dir)
    print(json.dumps({k:{a:r[a] for a in ('registros_inspecionados','fragmentos_livro_inspecionados','regras_candidatas','fragmentos_a_revisar')} for k,r in report.items()},ensure_ascii=False))

if __name__=='__main__':main()