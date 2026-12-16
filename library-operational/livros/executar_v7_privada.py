#!/usr/bin/env python3
"""Pipeline privado v7 do extrator existente, com inventario e hashes.

Executa cinco passagens independentes por escopo e conserva cada registro,
sem homologar automaticamente regra nem importar no Hub.
"""
import argparse,hashlib,json,shutil,zipfile
from pathlib import Path
from collections import Counter
from resolver_pendencias_com_evidencias_v7 import CODES,signature,execute as pass1
from recuperar_capacidades_e_progressao_v7 import run as pass2
from vincular_contextos_mecanicos_v7 import run as pass3
from resolver_citacoes_subclasses_v7 import run as pass4
from recuperar_procedimentos_documentais_v7 import run as pass5
from auditar_dependencias_externas_v7 import run as dependencies
def read(path):return json.loads(Path(path).read_text(encoding='utf8'))
def hashfile(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()
def archive(path,root,paths):
    with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        for source in paths:
            for file in sorted(source.rglob('*')):
                if file.is_file():z.write(file,arcname=file.relative_to(root))
    with zipfile.ZipFile(path) as z:
        if z.testzip():raise ValueError('ZIP de saida corrompido')
def run(v6,output,zip_dir=None):
    v6,output=map(Path,(v6,output))
    output.mkdir(parents=True,exist_ok=True);private=output/'auditoria-privada'
    if v6.resolve()==output.resolve() or output.resolve().is_relative_to(v6.resolve()):
        raise ValueError('Separar pasta de entrada e saida')
    ck=read(v6/'checkpoint-privado-v6.json')
    if ck.get('format')!='hub-rpg-regras/6.0':raise ValueError('Checkpoint v6 ausente/invalido')
    for code in CODES:
        if hashfile(v6/'json-consultivos'/f'{code}.json')!=ck['sha256_json'][code+'.json']:
            raise ValueError('Hash da biblioteca v6 divergente: '+code)
    temp=output/'passagens'
    steps=[temp/('etapa-'+str(i)) for i in range(1,6)]
    pass1(v6,steps[0])
    pass2(steps[0],steps[1])
    pass3(steps[1],steps[2])
    pass4(steps[2],steps[3])
    pass5(steps[3],steps[4])
    rules_out=output/'json-consultivos';rules_out.mkdir(exist_ok=True)
    private.mkdir(exist_ok=True)
    counts=Counter();books={}
    for code in CODES:
        original=read(v6/'json-consultivos'/f'{code}.json')
        pending=read(v6/'auditoria-privada/recuperacoes'/f'{code}-pendentes.json')
        final=read(steps[4]/'json-consultivos'/f'{code}.json')
        if final[:len(original)]!=original:raise ValueError('Base alterada')
        new=final[len(original):]
        references=[r['registro_original'] for r in read(steps[0]/'auditoria-privada'/f'{code}-referencias-vinculadas.json')]
        contexts=[r['registro_fonte'] for r in read(steps[2]/'auditoria-privada'/f'{code}-contextos-associados.json')]
        quotes=[r['registro'] for r in read(steps[3]/'auditoria-privada'/f'{code}-citacoes.json')]
        remaining=read(steps[4]/'auditoria-privada'/f'{code}-pendentes.json')
        if Counter(map(signature,pending))!=Counter(map(signature,new+references+contexts+quotes+remaining)):
            raise ValueError('Registro omitido, duplicado ou alterado: '+code)
        if len({signature(r) for r in final})!=len(final):raise ValueError('Duplicado')
        shutil.copyfile(steps[4]/'json-consultivos'/f'{code}.json',rules_out/f'{code}.json')
        (private/f'{code}-pendentes.json').write_text(json.dumps(remaining,ensure_ascii=False,indent=2)+'\n')
        summary={'candidatos_v6':len(original),'novos':len(new),'candidatos':len(final),
                 'remissoes':len(references),'contextos':len(contexts),'citacoes':len(quotes),
                 'pendentes':len(remaining),'origens':len(pending),'perdas':0,'homologacao':False}
        books[code]=summary
        counts.update(summary)
    if zip_dir is not None:
        dependencies(zip_dir,v6,private/'dependencias-externas')
    checkpoint={'format':'hub-rpg-regras/7.0','totais':dict(counts),
        'por_livro':books,'sha256_json':{c+'.json':hashfile(rules_out/f'{c}.json') for c in CODES},
        'reconciliacao_integral_das_pendencias':True,
        'status':'consultivo_nao_homologado',
        'gates':{'importacao_hub':False,'deploy':False,'completude_editorial':False,
                 'homologacao_semantica_integral':False}}
    (output/'checkpoint-v7.json').write_text(json.dumps(checkpoint,ensure_ascii=False,indent=2)+'\n')
    archive(output/'seis-livros-consulta-v7.zip',output,[rules_out])
    archive(output/'auditoria-privada-v7.zip',output,[private])
    return checkpoint
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--v6',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--zip-dir',type=Path)
    a=p.parse_args();print(json.dumps(run(a.v6,a.output,a.zip_dir)['totais'],ensure_ascii=False))
