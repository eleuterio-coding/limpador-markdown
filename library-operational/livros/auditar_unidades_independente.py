"""Auditoria independente de folhas textuais por endereço e conteúdo.

Varre a fonte sem reutilizar o walker do extrator. Cada folha relevante deve
estar no bloco indicado no inventário privado, seja regra candidata ou revisão.
Não certifica equivalência semântica nem a integridade editorial do livro.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import zipfile

SOURCE_FIELDS=frozenset(('entries','entry','items','rows','footnotes','headerEntries',
  'footerEntries','text','description','data','tables','sections','entriesHigherLevel',
  'nestedEntries','rules','cells','row','result','effect','formula','roll','caption',
  'colLabels','lairActions','regionalEffects','spellcasting','properties','options','details'))
SKIP_FIELDS=frozenset(('name','type','id','uid','source','page','originalPage','credit',
  'credits','href','url','img','image','images','style','styles','colStyles','display',
  'width','height','tag','prop','shortName','className','classSource','subclassName',
  'subclassSource','sourceJson','sourceId','dataSources','by','columns','rowStyles',
  'font','color','_copy','help','title','label','edition','notes','editionId',
  'referenceSources','otherSources','ruleType','fauxGroupSource','fauxGroupPage',
  'quickref','start'))
SKIP_MEDIA=frozenset(('image','gallery','galleryRow','inlineImage','video','audio',
  'flowchart','galleryImage','map','section-divider'))

def _escape(segment):
    return str(segment).replace('~','~0').replace('/','~1')

def source_leaves(node,pointer='',active=False):
    if isinstance(node,str):
        if active and node.strip():yield pointer,node
    elif type(node) in (int,float):
        if active:yield pointer,node
    elif isinstance(node,list):
        for i,value in enumerate(node):
            yield from source_leaves(value,pointer+'/'+str(i),active)
    elif isinstance(node,dict):
        if node.get('type') in SKIP_MEDIA:return
        for k,v in node.items():
            if k in SKIP_FIELDS or k.startswith('_'):continue
            if active or k in SOURCE_FIELDS:
                yield from source_leaves(v,pointer+'/'+_escape(k),active or k in SOURCE_FIELDS)

def output_leaves(node):
    if isinstance(node,(str,int,float)) and not isinstance(node,bool):
        yield node
    elif isinstance(node,list):
        for v in node:yield from output_leaves(v)
    elif isinstance(node,dict):
        for k,v in node.items():
            if k not in ('nome','categoria'):yield from output_leaves(v)

def _normalized(value):
    if not isinstance(value,str):return value
    from extrair_exaustivo_privado import render_string
    return render_string(value)

def audit_one(code,zip_path,output,review_dir):
    with zipfile.ZipFile(zip_path) as z:
        composite=[]
        for line in z.open('registros.jsonl'):
            r=json.loads(line)
            if r.get('partition')=='livro_composto':composite.append(r)
        if len(composite)!=1:raise ValueError('livro composto ausente/duplicado')
    src=composite[0]
    out=json.loads((Path(output)/(code+'.json')).read_text(encoding='utf8'))
    rev=json.loads((Path(review_dir)/(code+'-revisar.json')).read_text(encoding='utf8'))
    log=json.loads((Path(review_dir)/(code+'-auditoria-interna.json')).read_text(encoding='utf8'))
    known={status:{} for status in ('candidata','revisar')}
    for status,items in (('candidata',out),('revisar',rev)):
        for item in items:
            canonical=json.dumps(item,ensure_ascii=False,sort_keys=True)
            key=hashlib.sha256(canonical.encode('utf8')).hexdigest()
            known[status][key]=set(output_leaves(item['regra']))
    anchors={}
    for row in log:
        if row.get('tipo')!='livro':continue
        status=row['status']
        if row['hash'] not in known.get(status,{}):
            raise ValueError('Auditoria interna aponta para saída ausente')
        if row['anchor'] in anchors:raise ValueError('Âncora documental duplicada')
        anchors[row['anchor']]=(status,row['hash'])
    base=src.get('path','')+'#'
    by_pointer={p[len(base):]:v for p,v in anchors.items() if p.startswith(base)}
    counts=Counter();uncovered=[];missing_fields=Counter()
    for pointer,value in source_leaves(src['data']['bookData'],'/bookData'):
        counts['folhas_de_conteudo']+=1
        parent=pointer
        match=None
        while parent:
            if parent in by_pointer:
                match=by_pointer[parent]
                break
            parent=parent.rpartition('/')[0]
        if match is None:reason='sem_ancora'
        else:
            status,hash_item=match
            reason=None if _normalized(value) in known[status][hash_item] else 'sem_valor_no_bloco'
        if reason:
            uncovered.append({'ponteiro':pointer,'tipo':reason,
              'hash_conteudo':hashlib.sha256(str(value).encode('utf8')).hexdigest()})
            missing_fields[pointer.rpartition('/')[0].rpartition('/')[2]]+=1
        else:
            counts['folhas_reconciliadas']+=1
    counts['falhas_de_reconciliacao']=len(uncovered)
    counts['ancoras_documentais']=len(by_pointer)
    return {'codigo':code,'contagem':dict(counts),'campos_em_falha':dict(missing_fields),
            'pendencias':uncovered,'cobertura_estrutural_conferida':not uncovered,
            'certificacao_semantica':False,'integridade_editorial_certificada':False}

def audit(sources,output,review_dir):
    return {code:audit_one(code,path,output,review_dir) for code,path in sources.items()}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--zip-dir',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--review-dir',type=Path,required=True)
    a=parser.parse_args()
    codes=('XPHB','XDMG','XMM','TCE','MTF','XGE')
    paths={}
    for code in codes:
        found=list(a.zip_dir.glob(code+'-*.zip'))
        if len(found)!=1:raise ValueError('ZIP ausente ou ambiguo: '+code)
        paths[code]=found[0]
    result=audit(paths,a.output,a.review_dir)
    (a.review_dir/'auditoria-unidades-independente.json').write_text(
        json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({code:r['contagem'] for code,r in result.items()},ensure_ascii=False))

if __name__=='__main__':
    main()
