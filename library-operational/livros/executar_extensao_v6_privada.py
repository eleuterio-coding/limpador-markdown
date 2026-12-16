#!/usr/bin/env python3
"""Extensao privada v6 para seis livros; reusa v5 somente com hashes verificados.

Nunca publica payloads nem libera importacao no Hub.
"""
import argparse,json,zipfile
from collections import Counter
from datetime import datetime,timezone
from hashlib import sha256
from pathlib import Path
from extrair_exaustivo_privado import CODES
from reclassificar_contextos_verificaveis import process as reclassify
from detectar_operacoes_omitidas_privadas import run as recover
from resolver_dependencias_privadas import run as resolve
from verificar_tabelas_formulas_privadas import run as check_mechanics
from auditar_conservacao_v6 import run as verify_conservation

def file_hash(path):
    h=sha256()
    with open(path,'rb') as stream:
        for data in iter(lambda:stream.read(1024*1024),b''):
            h.update(data)
    return h.hexdigest()

def save(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

def pack(destination,root,paths):
    with zipfile.ZipFile(destination,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        for path in paths:
            if path.is_dir():
                for f in sorted(path.rglob('*')):
                    if f.is_file():z.write(f,arcname=f.relative_to(root))
            elif path.is_file():z.write(path,arcname=path.relative_to(root))
    with zipfile.ZipFile(destination) as z:
        if z.testzip() is not None:raise ValueError('ZIP de saida corrompido')

def execute(v5,zipdir,out):
    v5,zipdir,out=map(lambda x:Path(x).resolve(),(v5,zipdir,out))
    if len({str(v5),str(zipdir),str(out)})!=3:raise ValueError('Diretorios devem ser distintos')
    prev=json.loads((v5/'checkpoint-privado.json').read_text(encoding='utf8'))
    if prev.get('format')!='hub-rpg-regras/5.0':raise ValueError('Checkpoint v5 invalido')
    integrity=json.loads((v5/'auditoria/integridade-editorial.json').read_text(encoding='utf8'))
    for code in CODES:
        if file_hash(v5/'json-consultivos'/(code+'.json'))!=prev['integridade_sha256_json'][code+'.json']:
            raise ValueError('JSON v5 alterado: '+code)
        matches=list(zipdir.glob(code+'-*.zip'))
        if len(matches)!=1:raise ValueError('ZIP privado ausente ou ambiguo: '+code)
        if file_hash(matches[0])!=integrity[code]['sha256_zip']:
            raise ValueError('ZIP privado difere do checkpoint: '+code)
    audit=out/'auditoria-privada';final=out/'json-consultivos';audit.mkdir(parents=True,exist_ok=True)
    contexts=reclassify(v5/'json-consultivos',v5/'auditoria/triagem',audit/'contextos')
    additions=recover(v5/'json-consultivos',audit/'contextos',final,audit/'recuperacoes')
    deps=resolve(zipdir,audit/'dependencias')
    mechanics=check_mechanics(final,audit/'mecanica')
    sums={'candidatos_v5':prev['totais']['candidatos_consultivos'],
        'pendentes_v5':prev['totais']['restantes_sem_decisao_semantica'],
        'contextos_reclassificados':sum(x['reclassificados'] for x in contexts.values()),
        'candidatos_recuperados_v6':sum(x['recuperados'] for x in additions.values()),
        'candidatos_consultivos_v6':sum(x['candidatos_consultivos'] for x in additions.values()),
        'pendentes_semanticos_v6':sum(x['pendentes_ativos'] for x in additions.values()),
        'herancas_compostas_v6':sum(x.get('copy_composicao_sintatica',0) for x in deps.values()),
        'herancas_sem_base_v6':sum(x.get('copy_base_ausente_ou_externa',0) for x in deps.values()),
        'variantes_compostas_v6':sum(x.get('version_variante_materializada_sintaticamente',0) for x in deps.values()),
        'testes_componentes_v6':sum(x.get('checks_passados',0) for x in mechanics.values()),
        'anomalias_numericas_v6':sum(x.get('anomalias_numericas',0) for x in mechanics.values()),
        'fechamentos_sem_corpo_v5':prev['totais']['sem_corpo_estritamente_encerrados'],
        'homologacao_semantica_integral':False,'importacao_hub_autorizada':False}
    if sums['candidatos_v5']+sums['pendentes_v5']!=(sums['candidatos_consultivos_v6']+sums['pendentes_semanticos_v6']+sums['contextos_reclassificados']):
        raise ValueError('Falha na conservacao do inventario')
    if sums['candidatos_v5']+sums['pendentes_v5']+sums['fechamentos_sem_corpo_v5']!=(prev['totais']['candidatos_iniciais']+prev['totais']['fragmentos_iniciais']):
        raise ValueError('Checkpoint anterior nao conserva todos os registros')
    checkpoint={'format':'hub-rpg-regras/6.0','utc':datetime.now(timezone.utc).isoformat(),
        'escopo':list(CODES),'totais':sums,
        'por_livro':{c:{**additions[c],'contextos_reclassificados':contexts[c]['reclassificados'],
            'herancas_compostas':deps[c].get('copy_composicao_sintatica',0),
            'herancas_sem_base':deps[c].get('copy_base_ausente_ou_externa',0)} for c in CODES},
        'sha256_json':{c+'.json':file_hash(final/(c+'.json')) for c in CODES},
        'gates':{'integridade_seis_zips':True,'checksum_v5':True,'revisao_semantica_integral':False,
            'completude_editorial':False,'importacao':False,'deploy':False},
        'avisos':['O contexto reclassificado e conservado, nao descartado.',
                  'Composicao _copy/_versions ainda demanda verificacao funcional.',
                  'Faltam referencias das edicoes PHB/MM antigas; nao misturar XPHB/XMM.']}
    verify_conservation(v5,out,audit/'inventario-proveniencia-v6.json')
    save(out/'checkpoint-privado-v6.json',checkpoint)
    pack(out/'seis-livros-regras-consultivas-v6.zip',out,[final])
    pack(out/'auditoria-privada-v6.zip',out,[audit,out/'checkpoint-privado-v6.json'])
    return checkpoint

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--v5',type=Path,required=True)
    p.add_argument('--zip-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();print(json.dumps(execute(a.v5,a.zip_dir,a.output)['totais'],ensure_ascii=False,indent=2))
