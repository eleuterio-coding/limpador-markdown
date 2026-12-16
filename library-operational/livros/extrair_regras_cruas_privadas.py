#!/usr/bin/env python3
"""Exporta regras consultivas de pacotes privados já processados pelo RPG Extractor.

Não faz download, não altera a política de fontes e não importa regras no Hub.
Os JSONs entregues não incluem citações, páginas ou localizadores. A auditoria
pode ser gravada em local privado separado, se explicitamente solicitada.
"""
import argparse
import hashlib
import json
import re
import zipfile
from collections import Counter
from pathlib import Path

CODES = ('XPHB', 'XDMG', 'XMM', 'TCE', 'MTF', 'XGE')
RULE_CATEGORIES = frozenset('action condition disease sense skill variantrule feat class subclass classFeature subclassFeature optionalfeature race subrace background spell monster legendaryGroup item itemGroup baseitem itemType itemProperty magicvariant reward vehicle object trap hazard facility cult boon charoption psionic language table card deck deckCard recipe'.split())
EXCLUDED_KEYS = frozenset('source page originalPage pageOriginal pageNumber referenceSources otherSources reprintedAs srd srd52 basicRules basicRules2024 hasFluff hasFluffImages hasToken tokenUrl image images img href url credit credits author authors license citation displayPage sourceJson sourceId sourceCategory sourceSubCategory additionalSources tokenCredit uid _copy _isCopy _versions _prop _edition'.split())
MEDIA_TYPES = frozenset('image gallery galleryRow inlineImage flowchart video audio')
META_SECTIONS = re.compile(r'^(credits?|acknowledg(?:e)?ments?|copyright|index|contents|introduction|preface|foreword|using this book|about this book)$', re.I)
MECHANICAL = re.compile(r'\b(?:can|must|may|cannot|can.t|should|require[ds]?|if|when|whenever|while|until|after|before|bonus action|reaction|action|attack|damage|hit points?|temporary hit points?|saving throw|skill check|ability check|proficien(?:t|cy)|spell|casting|armor class|speed|movement|initiative|level|dice|die|roll|rest|duration|range|target|creature|d\d+|DC\s*\d+|resistan(?:ce|t)|immune|condition|advantage|disadvantage|concentration|exhaustion|gold pieces|gp|silver|feet|ft\.|meters?|weapon|armor|cover|prerequisite|charges?|cost|slot|feature|use|recover|regain)\b',re.I)
TAG = re.compile(r'\{@([a-zA-Z0-9][\w-]*)\s*([^{}]*?)\}')


def plain(text):
    """Converte tags de exibição 5etools sem apagar números e dados."""
    if not isinstance(text, str):
        return text
    def sub(m):
        kind, body = m.groups()
        first = body.split('|', 1)[0]
        if kind == 'hit' and first.strip().lstrip('-').isdigit():
            return ('+' if not first.startswith('-') else '') + first
        if kind in ('h', 'hitTag'): return ''
        if kind == 'recharge': return 'recharge ' + first
        return first
    for _ in range(6):
        next_value = TAG.sub(sub, text)
        if next_value == text: break
        text = next_value
    return re.sub(r'\|(XPHB|XDMG|XMM|TCE|MTF|XGE|PHB|DMG|MM)(?=\b|$)', '', text)


def scrub(node):
    """Remove metadados de proveniência e mídia em qualquer profundidade."""
    if isinstance(node, list):
        return [value for part in node if (value := scrub(part)) is not None]
    if isinstance(node, dict):
        if isinstance(node.get('type'), str) and node['type'] in MEDIA_TYPES: return None
        out = {}
        for key, value in node.items():
            if key in EXCLUDED_KEYS or key.lower() in ('id','uid') or 'credit' in key.lower() or key.startswith('_') or key.endswith('Source') or key.endswith('Page'):
                continue
            if key == 'id' and isinstance(value, str) and re.fullmatch(r'\d{3,}', value):
                continue
            cleaned = scrub(value)
            if cleaned is not None:
                out[key] = cleaned
        return out
    return plain(node)


def nodes_from_book(book):
    """Produz unidades sem repetir texto descendente de capítulos compostos."""
    if not isinstance(book, dict): return
    for volume in book.get('bookData', []):
        if not isinstance(volume, dict): continue
        for chapter in volume.get('data', []):
            yield from walk_book(chapter)


def walk_book(node, trail=()):
    """Percorre TODOS os textos de conteúdo de capítulos; sem descarte silencioso."""
    if isinstance(node, list):
        for part in node:
            yield from walk_book(part, trail)
        return
    if isinstance(node, str):
        if node.strip():
            yield (trail[-1] if trail else 'Regra', {'texto':plain(node)}, trail,
                   bool(MECHANICAL.search(node)))
        return
    if not isinstance(node,dict):return
    kind=node.get('type')
    if isinstance(kind,str) and kind in MEDIA_TYPES:return
    name=node.get('name') or node.get('caption')
    heading=plain(name) if isinstance(name,str) else None
    path=trail+((heading,) if heading else ())
    if kind=='table' or ('rows' in node and 'colLabels' in node):
        item=scrub({k:v for k,v in node.items() if k not in ('name','source','page','id')})
        if item:
            text=json.dumps(item,ensure_ascii=False)
            yield (heading or (trail[-1] if trail else 'Tabela'),item,path,
                   bool(MECHANICAL.search(text)))
        return
    for field in ('entries','entry','items','rows','sections','data','footnotes',
                  'headerEntries','footerEntries','text','description'):
        if field in node:
            yield from walk_book(node[field],path)
    if not any(k in node for k in ('entries','entry','items','rows','sections','data','footnotes',
                                  'headerEntries','footerEntries','text','description')):
        if kind in ('inset','options','abilityDc','abilityAttackMod','bonus','dice'):
            item=scrub(node)
            if item:
                yield (heading or (trail[-1] if trail else 'Bloco'),item,path,False)

def is_rule_entity(record):
    if record.get('partition') != 'entidade_candidata': return False
    category = record.get('category')
    data = record.get('data')
    return category in RULE_CATEGORIES and isinstance(data,dict) and bool(data.get('name'))


def extract_one(path, code, output, audit_rows, review_dir=None):
    rules, review, seen = [], [], set()
    stats=Counter()
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None:raise ValueError(f'{code}: CRC inválido')
        manifest=json.loads(z.read('manifesto.json'))
        if manifest.get('code')!=code or manifest.get('bloquear_importacao') is not True:
            raise ValueError(f'{code}: origem ou gate incompatível')
        diagnostic=json.loads(z.read('rc4/diagnostico.json'))
        if diagnostic.get('scope',{}).get('publication')!=code:
            raise ValueError(f'{code}: escopo divergente')
        for line in z.open('registros.jsonl'):
            record=json.loads(line)
            stats['registros_verificados']+=1
            part,cat,data=(record.get('partition'),record.get('category'),record.get('data'))
            if part=='livro_composto':
                if cat!='book-'+code.lower():raise ValueError('Livro composto divergente')
                stats['livros_compostos']+=1
                for name,content,trail,potential in nodes_from_book(data):
                    item={'categoria':'regra_de_capitulo','nome':name,'regra':content}
                    stats['fragmentos_livro']+=1
                    blob=json.dumps(item,ensure_ascii=False,sort_keys=True)
                    if blob in seen:continue
                    seen.add(blob)
                    if potential:rules.append(item)
                    else:review.append(item)
                continue
            if is_rule_entity(record):
                if data.get('source') not in (None,code):
                    stats['fontes_divergentes']+=1
                    review.append({'categoria':cat,'nome':plain(data.get('name','Sem nome')),'regra':scrub(data)})
                    continue
                item={'categoria':cat,'nome':plain(data['name']),'regra':scrub(data)}
                target=rules
                stats['entidades_mecanicas']+=1
            elif part=='derivado_ou_demonstracao' and cat in ('table','tableGroup','variantrule') and isinstance(data,dict):
                item={'categoria':cat,'nome':plain(data.get('name') or data.get('caption') or 'Tabela'),'regra':scrub(data)}
                target=rules if MECHANICAL.search(json.dumps(item,ensure_ascii=False)) else review
                stats['tabelas_variantes_examindas']+=1
            elif part in ('complemento','contexto_nao_classificado','fragmento_copia') and isinstance(data,dict):
                if cat in RULE_CATEGORIES or str(cat).endswith('Fluff') or cat in ('magicItems','itemEntry'):
                    if MECHANICAL.search(json.dumps(data,ensure_ascii=False)):
                        item={'categoria':cat,'nome':plain(data.get('name') or data.get('caption') or 'Sem nome'),'regra':scrub(data)}
                        target=review
                        stats['fragmentos_secundarios_mecanicos']+=1
                    else:
                        stats['outros_registros']+=1
                        continue
                else:
                    stats['outros_registros']+=1
                    continue
            else:
                stats['outros_registros']+=1
                continue
            blob=json.dumps(item,ensure_ascii=False,sort_keys=True)
            if blob not in seen:
                seen.add(blob);target.append(item)
    if stats['livros_compostos']!=1 or not rules:
        raise ValueError(f'{code}: sem livro composto único ou regras candidatas')
    (output/f'{code}.json').write_text(json.dumps(rules,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    if review_dir:
        review_dir.mkdir(parents=True,exist_ok=True)
        (review_dir/f'{code}-revisar.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    audit_rows[code]={'regras_candidatas':len(rules),'pendencias':len(review),**stats,
        'integralmente_auditado':False,'importacao_autorizada':False,
        'execucao_autorizada':False,'arquivo_sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest()}
    return len(rules)

def run(sources, output, audit=None, selected=None):
    selected=tuple(selected or CODES)
    if not selected or any(code not in CODES for code in selected) or len(set(selected))!=len(selected):
        raise ValueError('livro desconhecido ou repetido')
    output=Path(output).resolve()
    audit_dir=Path(audit).resolve() if audit else None
    if audit_dir and (audit_dir==output or audit_dir.is_relative_to(output) or output.is_relative_to(audit_dir)):
        raise ValueError('auditoria precisa estar separada da saída de regras')
    for code in selected:
        if code not in sources or not Path(sources[code]).is_file():
            raise ValueError('ZIP ausente: '+code)
        if output==Path(sources[code]).resolve().parent:raise ValueError('saída não pode ser pasta dos ZIPs')
    output.mkdir(parents=True,exist_ok=True)
    audit_rows={}
    for code in selected:extract_one(sources[code],code,output,audit_rows,audit_dir)
    if audit_dir:
        audit_dir.mkdir(parents=True,exist_ok=True)
        (audit_dir/'auditoria-extracao.json').write_text(json.dumps(audit_rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return {code:audit_rows[code]['regras_candidatas'] for code in selected}


def main():
    parser=argparse.ArgumentParser(description='Extração privada de regras cruas dos seis ZIPs do RPG Extractor')
    parser.add_argument('--zip-dir',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--audit-dir',type=Path)
    parser.add_argument('--book',choices=CODES,action='append',help='Repetir; padrão: seis livros')
    opts=parser.parse_args()
    sources={}
    for code in opts.book or CODES:
        found=list(opts.zip_dir.glob(code+'-*.zip'))
        if len(found)!=1:parser.error(f'esperado exatamente um ZIP para {code}; encontrados {len(found)}')
        sources[code]=found[0]
    print(json.dumps(run(sources,opts.output,opts.audit_dir,opts.book),ensure_ascii=False))


if __name__=='__main__':main()
