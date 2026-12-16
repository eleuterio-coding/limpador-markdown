#!/usr/bin/env python3
"""Orquestra oito frentes nos seis ZIPs do projeto Hub de RPG.

Sem fontes externas, sem upload de livros, sem homologação inventada.
Arquivos finais desta execução são consultivos enquanto houver pendências.
"""
from __future__ import annotations
from collections import Counter
from pathlib import Path
from hashlib import sha256
from zipfile import ZIP_DEFLATED,ZipFile
from datetime import datetime,timezone
import argparse
import json

from extrair_exaustivo_privado import CODES,process
from auditar_unidades_independente import audit
from auditar_fidelidade_integral import assess
from verificar_integridade_editorial_privada import run as integrity
from resolver_dependencias_privadas import run as resolve_dependencies
from auditar_semantica_unitaria_privada import process as semantic
from consolidar_mais_regras_privadas import main_process as consolidate
from materializar_parametros_locais import run as interpolate
from verificar_tabelas_formulas_privadas import run as math_tests,tables


def save_json(path,value):
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    Path(path).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


def package(paths,destination,root):
    with ZipFile(destination,'w',compression=ZIP_DEFLATED,compresslevel=7) as zipout:
        for path in paths:
            if path.is_file():
                zipout.write(path,arcname=path.relative_to(root))
            elif path.is_dir():
                for item in sorted(path.rglob('*')):
                    if item.is_file():zipout.write(item,arcname=item.relative_to(root))
    with ZipFile(destination) as opened:
        if opened.testzip() is not None:raise ValueError('ZIP de entrega gerado com erro de CRC')


def execute(zipdir,result):
    zipdir,result=Path(zipdir).resolve(),Path(result).resolve()
    if not zipdir.exists():raise ValueError('Diretório das fontes ausente')
    if result==zipdir:raise ValueError('Não sobrescrever diretório das fontes')
    result.mkdir(parents=True,exist_ok=True)
    base=result/'baseline';review=result/'revisao-bruta';auditdir=result/'auditoria';final=result/'json-consultivos'
    for dir in [base,review,auditdir,final]:dir.mkdir(exist_ok=True)
    source={}
    for code in CODES:
        files=list(zipdir.glob(code+'-*.zip'))
        if len(files)!=1:raise ValueError('Fonte ausente/ambígua: '+code)
        source[code]=files[0]
    # Frente 5: inventário real do conteúdo dos pacotes (não supõe livro oficial).
    source_status=integrity(zipdir,auditdir/'integridade-editorial.json')
    # Frentes 1 e 2: extração-base, auditoria independente e fidelidade individual.
    base_report=process(source,base,review)
    source_coverage=audit(source,base,review)
    for code,r in source_coverage.items():
        if not r['cobertura_estrutural_conferida']:
            raise ValueError('Lacuna de folha documental: '+code)
    save_json(auditdir/'cobertura-independente.json',source_coverage)
    fidelity={}
    for code in CODES:
        individual=assess(code,source[code],base,review)
        counts=individual['contagens']
        fidelity[code]={k:v for k,v in individual.items() if k not in ('defeitos','classificacao_pendentes')}
        save_json(auditdir/(code+'-alertas-de-fidelidade.json'),individual['defeitos'])
        if (counts.get('candidata_itens_individuais_examinados')!=base_report[code]['regras_candidatas']
            or counts.get('revisar_itens_individuais_examinados')!=base_report[code]['fragmentos_a_revisar']):
            raise ValueError('Auditoria individual incompleta: '+code)
    save_json(auditdir/'fidelidade-individual.json',fidelity)
    # Frente 3: composição e variantes das fontes 5e.tools sem cruzar edições.
    dependencies=resolve_dependencies(zipdir,auditdir/'dependencias')
    # Frentes 1,2,4: inventário de sinais e decisões por candidato/pendente.
    classifications=semantic(base,review,auditdir/'decisoes')
    promotions=consolidate(base,review,auditdir/'decisoes',result/'pre-interpolacao',auditdir/'triagem')
    interpolation=interpolate(result/'pre-interpolacao',final,auditdir/'interpolacoes')
    # Frentes 6,7: checagens de fórmulas e mapeamento total das rolagens dN.
    math=math_tests(final,auditdir/'testes-mecanicos')
    # Frente 8: fechamento rastreável, garantindo a contabilidade integral.
    sums={
        'registros_origem':sum(source_status[c]['registros_total'] for c in CODES),
        'candidatos_iniciais':sum(base_report[c]['regras_candidatas'] for c in CODES),
        'fragmentos_iniciais':sum(base_report[c]['fragmentos_a_revisar'] for c in CODES),
        'novos_candidatos_semanticos':sum(promotions[c]['novos_candidatos'] for c in CODES),
        'candidatos_consultivos':sum(promotions[c]['total_candidatos_consultivos'] for c in CODES),
        'restantes_sem_decisao_semantica':sum(promotions[c]['pendentes_semanticos_restantes'] for c in CODES),
        'sem_corpo_estritamente_encerrados':sum(promotions[c]['identificadores_encerrados'] for c in CODES),
        'herancas_compostas_sintaticamente':sum(dependencies[c].get('copy_composicao_sintatica',0) for c in CODES),
        'herancas_ausentes_ou_externas':sum(dependencies[c].get('copy_base_ausente_ou_externa',0) for c in CODES),
        'variantes_compostas_sintaticamente':sum(dependencies[c].get('version_variante_materializada_sintaticamente',0) for c in CODES),
        'parametros_locais_interpolados':sum(interpolation[c].get('parametros_preenchidos',0) for c in CODES),
        'testes_de_componentes_aprovados':sum(math[c].get('checks_passados',0) for c in CODES),
        'anomalias_mecanicas_restantes':sum(math[c].get('anomalias_numericas',0) for c in CODES),
        'homologacao_semantica_integral':False,'importacao_hub_permitida':False,
        'completude_editorial_comprovada':False}
    if sums['candidatos_iniciais']+sums['fragmentos_iniciais']!= (
            sums['candidatos_consultivos']+sums['restantes_sem_decisao_semantica']+
            sums['sem_corpo_estritamente_encerrados']):
        raise ValueError('Conservação do inventário falhou')
    for code in CODES:
        if promotions[code]['total_candidatos_consultivos']!=len(json.loads((final/(code+'.json')).read_text())):
            raise ValueError('Saída com contagem divergente: '+code)
    digests={f.name:sha256(f.read_bytes()).hexdigest() for f in final.glob('*.json')}
    checkpoint={'format':'hub-rpg-regras/5.0','data_utc':datetime.now(timezone.utc).isoformat(),
        'publicacoes':list(CODES),'totais':sums,
        'integridade_sha256_json':digests,
        'gates':{'reconciliacao_estrutural':True,'auditoria_individual_executada':True,
            'regras_totalmente_homologadas':False,'importacao':False,'deploy':False},
        'notas':['A composição _copy/_versions é sintática, não homologação mecânica.',
            'Os ZIPs não contêm fontes brutas editoriais: rawIncluded=false.',
            'Nenhum dado privado dos livros deve ser enviado ao GitHub.']}
    save_json(result/'checkpoint-privado.json',checkpoint)
    package([final],result/'seis-livros-regras-consultivas.zip',result)
    package([auditdir,result/'checkpoint-privado.json'],result/'auditoria-privada-completa.zip',result)
    return checkpoint


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--zip-dir',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    checkpoint=execute(args.zip_dir,args.output)
    print(json.dumps(checkpoint['totais'],ensure_ascii=False,indent=2))