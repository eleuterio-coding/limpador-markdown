#!/usr/bin/env python3
"""Auditoria de TODOS os candidatos e pendentes, sem aprovação semântica fictícia.

Entradas privadas: seis ZIPs fornecidos e resultados do extrator existente.
Para cada linha de rastreabilidade, verifica correspondência com o JSON original,
compatibilidade de fonte, sanitização do payload e riscos de omissão mecânica.
NÃO converte automaticamente narrativa em regra nem certifica D&D editorial.
"""
from __future__ import annotations
import argparse
import collections
import hashlib
import json
from pathlib import Path
import re
import zipfile
from extrair_exaustivo_privado import CODES, clean, render_string, classify_record

META_FORBIDDEN=frozenset(['source','page','originalPage','referenceSources','otherSources','additionalSources','srd','srd52','basicRules','basicRules2024','url','href','_copy','_versions'])
STRONG_RULE = re.compile(r'(?i)(?:\b(?:\d+d\d+|DC\s*\d+|(?:\d+)\s*(?:feet|minutes|hours|days)|saving throw|ability check|attack roll|bonus action|short rest|long rest|resistance to|immune to|prerequisite|(?:you|creature|target|it)\s+(?:can|must|may|gain|regain|takes?|rolls?|is|becomes?|has|loses?)|\b(?:deals?|takes?|regains?|loses?)\s+\d+)\b|\{@(?:dice|damage|dc|hit|atk)\b|\{=(?:[^{}]+)\})')
TAG = re.compile(r'\{@[^}]*\}')
DYNAMIC = re.compile(r'\{\{[^}]+\}\}|\{=[^}]+\}|\$\{[^}]+\}|#\$prompt_')


def canon(item):
    return json.dumps(item,ensure_ascii=False,sort_keys=True,separators=(',',':'))


def old_canon(item):
    return json.dumps(item,ensure_ascii=False,sort_keys=True)


def sha(item):
    return hashlib.sha256(old_canon(item).encode()).hexdigest()


def iter_fields(data,key):
    if isinstance(data,dict):
        for k,v in data.items():
            if k==key:yield v
            yield from iter_fields(v,key)
    elif isinstance(data,list):
        for v in data:yield from iter_fields(v,key)


def all_strings(data):
    if isinstance(data,str):yield data
    elif isinstance(data,list):
        for x in data:yield from all_strings(x)
    elif isinstance(data,dict):
        for k,v in data.items():
            if k not in ('name','caption'):yield from all_strings(v)


def check_clean_fields(x,trail=''):
    if isinstance(x,list):
        for i,v in enumerate(x):yield from check_clean_fields(v,trail+f'/{i}')
    elif isinstance(x,dict):
        for key,value in x.items():
            if key in META_FORBIDDEN or key.startswith('_') or key.lower().endswith('source') or key.lower().endswith('page'):
                yield trail+'/'+key
            yield from check_clean_fields(value,trail+'/'+key)


def classify_pending(item):
    """Decisão funcional conservadora, NÃO homologação semântica de texto."""
    cat=item.get('categoria') or ''
    value=item.get('regra')
    if isinstance(value,dict) and set(value) <= {'name','caption','type','shortName'}:
        return 'sem_corpo_de_regra','metadados_sem_texto_funcional'
    if cat in ('table','tableGroup','tabela_de_capitulo'):
        return 'tabela_a_avaliar','estruturacao_da_tabela_exige_conferencia'
    if cat in ('deck','card','magicvariant','itemProperty','itemEntry','monster','status'):
        return 'mecanica_possivel','categoria_com_efeitos_ou_parametros'
    texts=' '.join(all_strings(value))
    if DYNAMIC.search(texts):
        return 'mecanica_possivel','template_dinamico_nao_resolvido'
    if STRONG_RULE.search(texts):
        return 'mecanica_possivel','indicadores_mecanicos_explicitos'
    if cat.endswith('Fluff') or cat in ('deity','regra_de_capitulo'):
        return 'conteudo_misto_ou_narrativo','sem_indicador_suficiente_para_excluir_regras'
    return 'conteudo_sem_classificacao','criterio_conservador'


def assess(code,zip_path,output,review):
    output,review=Path(output),Path(review)
    candidates=json.loads((output/f'{code}.json').read_text(encoding='utf8'))
    pending=json.loads((review/f'{code}-revisar.json').read_text(encoding='utf8'))
    log=json.loads((review/f'{code}-auditoria-interna.json').read_text(encoding='utf8'))
    ref_index={kind:{} for kind in ('candidata','revisar')}
    for kind,items in (('candidata',candidates),('revisar',pending)):
        for item in items:
            h=sha(item)
            if h in ref_index[kind]: raise ValueError('hash duplicate no output')
            ref_index[kind][h]=item
    counts=collections.Counter()
    defects=[];linked=collections.defaultdict(set)
    entities={}
    with zipfile.ZipFile(zip_path) as z:
        if z.testzip() is not None:raise ValueError(f'{code}: CRC ZIP invalido')
        manifest=json.loads(z.read('manifesto.json'))
        if manifest.get('code')!=code or manifest.get('bloquear_importacao') is not True:
            raise ValueError('politica de origem diferente')
        for line in z.open('registros.jsonl'):
            r=json.loads(line)
            if r.get('partition')!='livro_composto':
                key=r.get('id')
                if key in entities:raise ValueError(f'{code}: id repetido na origem')
                entities[key]=r
            counts['registros_fonte']+=1
    for row in log:
        kind=row.get('status')
        typ=row.get('tipo')
        if typ not in ('registro','livro'):
            counts['log_status_invalido']+=1;continue
        if kind not in ref_index or row.get('hash') not in ref_index[kind]:
            defects.append({'codigo':code,'motivo':'registro_de_log_sem_saida','ancora':row.get('anchor')});continue
        item=ref_index[kind][row['hash']]
        linked[kind].add(row['hash'])
        counts[f'{kind}_origens_rastreadas']+=1
        if typ=='livro':continue
        original=entities.get(row.get('anchor'))
        if original is None:
            defects.append({'codigo':code,'motivo':'ancora_de_registro_ausente','ancora':row.get('anchor')});continue
        if original.get('partition') not in ('livro_composto',):
            s=original.get('data')
            if isinstance(s,dict):
                expected={'categoria':original.get('category'),
                          'nome':render_string(s.get('name') or s.get('caption') or 'Sem nome'),
                          'regra':clean(s)}
                if canon(expected)!=canon(item):
                    defects.append({'codigo':code,'motivo':'divergencia_texto_ou_valor','ancora':row.get('anchor')})
                counts['registros_reconstruidos_e_comparados']+=1
                for special in ('_copy','_versions','inherits','entriesTemplate'):
                    if any(True for _ in iter_fields(s,special)):
                        counts[f'dependencia_{special}']+=1
                        defects.append({'codigo':code,'motivo':f'dependencia_nao_resolvida_{special}',
                                        'ancora':row.get('anchor'),'status':kind})
                source=s.get('source')
                if source and source!=code:
                    defects.append({'codigo':code,'motivo':'fonte_conflitante','ancora':row.get('anchor')})
    for kind, items in ref_index.items():
        for h,item in items.items():
            counts[f'{kind}_itens_individuais_examinados']+=1
            if h not in linked[kind]:
                defects.append({'codigo':code,'motivo':'item_sem_rastreabilidade','hash':h})
            leaking=list(check_clean_fields(item))
            if leaking:
                defects.append({'codigo':code,'motivo':'metadados_documentais_na_saida','hash':h,'campos':leaking[:8]})
            texts=' '.join(all_strings(item.get('regra')))
            if not texts.strip():counts[f'{kind}_sem_texto_livre']+=1
            if DYNAMIC.search(texts):
                counts[f'{kind}_templates_pendentes']+=1
                defects.append({'codigo':code,'motivo':'placeholder_dinamico_nao_resolvido',
                                'hash':h,'status':kind})
            if TAG.search(texts):
                counts[f'{kind}_tags_nao_renderizadas']+=1
                defects.append({'codigo':code,'motivo':'tag_de_marcacao_nao_renderizada',
                                'hash':h,'status':kind})
            if kind=='candidata' and not STRONG_RULE.search(texts):
                counts['candidatos_sem_sinal_mecanico_forte']+=1
            if kind=='revisar':
                decision,why=classify_pending(item)
                counts['pendente_'+decision]+=1
    classification=[]
    for item in pending:
        decision,why=classify_pending(item)
        classification.append({'hash':sha(item),'categoria':item['categoria'],
            'analise_automatica':decision,'motivo':why,
            'estado':'nao_validado_semanticamente','item_original':item})
    counts['defeitos_e_alertas']=len(defects)
    counts['distintos_candidatos']=len(candidates)
    counts['distintos_pendentes']=len(pending)
    # A auditoria de representacao verifica 100% dos registros, mas nao resolve automaticamente semantica.
    return {'livro':code,'contagens':dict(counts),
            'defeitos':defects,'classificacao_pendentes':classification,
            'auditoria_representacao_automatizada':True,
            'homologacao_semantica':False,'exportacao_nativa_hub':False,
            'integridade_editorial_livro':False}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--zip-dir',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--review-dir',type=Path,required=True)
    parser.add_argument('--audit-out',type=Path,required=True)
    args=parser.parse_args()
    audit_out=args.audit_out.resolve()
    if audit_out==args.output.resolve() or audit_out==args.review_dir.resolve():
        parser.error('separar diretorios')
    audit_out.mkdir(parents=True,exist_ok=True)
    summaries={}
    for code in CODES:
        sources=list(args.zip_dir.glob(code+'-*.zip'))
        if len(sources)!=1: raise ValueError(f'{code}: zip ausente ou ambiguo')
        report=assess(code,sources[0],args.output,args.review_dir)
        c=report['contagens']
        summaries[code]=c
        (audit_out/f'{code}-diagnostico.json').write_text(json.dumps({k:v for k,v in report.items() if k!='classificacao_pendentes'},ensure_ascii=False,indent=2)+'\n')
        (audit_out/f'{code}-pendentes-classificados.json').write_text(json.dumps(report['classificacao_pendentes'],ensure_ascii=False,indent=2)+'\n')
        print(code,'candidatos',c['distintos_candidatos'],'pendentes',c['distintos_pendentes'],'flags',c['defeitos_e_alertas'])
    (audit_out/'resumo.json').write_text(json.dumps(summaries,ensure_ascii=False,indent=2)+'\n')

if __name__=='__main__':main()