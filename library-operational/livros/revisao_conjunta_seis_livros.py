"""Revisão conjunta auditável dos seis ZIPs privados, SEM homologação automática.

Reutiliza a auditoria de fidelidade e a separação conservadora de itens sem corpo.
Todos os detalhes documentais ficam exclusivamente no diretório privado indicado.
"""
import argparse
import json
import zipfile
from collections import Counter
from pathlib import Path

from extrair_exaustivo_privado import CODES, process
from auditar_todos_candidatos_privados import audit_book
from fechar_pendencias_sem_corpo import run as reconciliar


def localizar(codigo, diretorio):
    caminhos = list(Path(diretorio).glob(codigo + '-*.zip'))
    if len(caminhos) != 1:
        raise ValueError(f'Fonte {codigo}: esperado exatamente um ZIP privado')
    return caminhos[0]


def herancas(caminho):
    indice = set()
    registros = []
    with zipfile.ZipFile(caminho) as arquivo:
        for linha in arquivo.open('registros.jsonl'):
            registro = json.loads(linha)
            dados = registro.get('data')
            if not isinstance(dados, dict) or registro.get('partition') == 'livro_composto':
                continue
            registros.append(registro)
            if dados.get('name') and dados.get('source'):
                indice.add((registro.get('category'), dados['name'], dados['source']))
    resumo = Counter()
    for registro in registros:
        dados = registro.get('data', {})
        if isinstance(dados.get('_copy'), dict):
            base = dados['_copy']
            chave = (registro.get('category'), base.get('name'), base.get('source'))
            resumo['bases_localizaveis'] += int(chave in indice)
            resumo['bases_ausentes_ou_externas'] += int(chave not in indice)
        if isinstance(dados.get('_versions'), list):
            resumo['registros_com_variantes'] += 1
    return dict(resumo)


def executar(diretorio_zip, saida_privada):
    origem = Path(diretorio_zip).resolve()
    destino = Path(saida_privada).resolve()
    if destino == origem:
        raise ValueError('Saída privada precisa ser uma subpasta própria')
    fontes = {c: localizar(c, origem) for c in CODES}
    regras = destino / 'candidatos'
    pendencias = destino / 'auditoria'
    fechamentos = destino / 'pendencias_reconciliadas'
    process(fontes, regras, pendencias)
    separacao = reconciliar(pendencias, fechamentos)
    resumo = {}
    for codigo, zip_path in fontes.items():
        resultado = audit_book(codigo, zip_path, regras, pendencias)
        dados = resultado['totais']
        if resultado['falhas_estruturais']:
            raise ValueError('Divergências estruturais impedem o encerramento de '+codigo)
        (destino / 'auditoria').mkdir(parents=True, exist_ok=True)
        (pendencias / (codigo + '-diagnostico-individual.json')).write_text(
            json.dumps({k:v for k,v in resultado.items() if k != 'avisos'},
                       ensure_ascii=False,indent=2) + '\n', encoding='utf8')
        resumo[codigo] = {
            'candidatos_conferidos':dados['candidata_itens_conferidos'],
            'pendencias_iniciais_conferidas':dados['revisar_itens_conferidos'],
            'pendencias_estritamente_encerradas':separacao[codigo]['sem_corpo'],
            'pendencias_semanticas_restantes':separacao[codigo]['pendentes'],
            'alertas_e_defeitos':dados['avisos_e_falhas'],
            'herancas':herancas(zip_path),
            'homologacoes_semanticas':0,
            'integracao_ao_hub_autorizada':False,
        }
    (destino / 'resumo-privado.json').write_text(
        json.dumps(resumo,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return resumo


if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--zip-dir',type=Path,required=True)
    p.add_argument('--private-out',type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(executar(a.zip_dir,a.private_out),ensure_ascii=False))
