"""Ponte de fontes ZIP personalizadas -> contrato consultivo, sem PDF fabricado.

Somente metadados do ZIP e identidade por (caminho JSON, JSON Pointer).
Confronta preflight SHA/CRC/RC4 e contagens antes de reconhecer um candidato.
Nunca gera snapshot, texto editorial, admissão normativa ou pacote importável.
"""
from pathlib import Path
import json
import zipfile

from auditar_rc4_integridade_privada import auditar_rc4_lote_privado, CODES
from auditar_localizadores_privados import auditar_um


def preparar_fontes_zip(caminhos, preflight, *, diretorio_privado="/mnt/data"):
    check=auditar_rc4_lote_privado(caminhos,preflight,diretorio_privado=diretorio_privado)
    if check["sha256_preflight_conferidos"]!=len(CODES) or check["snapshots_ausentes"]!=len(CODES):
        raise ValueError("integridade_ou_bloqueios_insuficientes")
    livros=[]
    for code in CODES:
        row=auditar_um(code,caminhos[code])
        with zipfile.ZipFile(Path(caminhos[code])) as z:
            diagnostic=json.loads(z.read("rc4/diagnostico.json"))
            meta=json.loads(z.read("manifesto.json"))
            if diagnostic!=meta.get("rc4") or diagnostic.get("scope",{}).get("publication")!=code:
                raise ValueError("proveniencia_rc4_invalida")
            edition=diagnostic["scope"]["edition"]
            if edition not in ("5e-2024-revisada","nao_confirmada"):
                raise ValueError("edicao_fora_do_escopo")
        livros.append({
          "codigo":code,
          "formato_fonte":"zip_jsonl_personalizado",
          "identidade_localizador":"caminho_relativo_zip_e_json_pointer",
          "entidades_com_ancora":row["entidades"],
          "paginas_declaradas":row["com_pagina"],
          "paginas_nao_declaradas":row["sem_pagina"],
          "edicao_legada":edition,
          "mapeamento_nativo_2014_2024":"nao_homologado",
          "snapshot_rc4":"ausente",
          "admissao_normativa":False,
          "importacao":False,
          "execucao_regras":False,
        })
    total=sum(x["entidades_com_ancora"] for x in livros)
    return {
      "formato":"hub-ponte-zip-consultiva-privada/1.0",
      "origem":"seis_ZIPs_personalizados_fornecidos",
      "livros":livros,
      "total_fontes":len(livros),
      "entidades_com_ancora":total,
      "paginas_nao_declaradas":sum(x["paginas_nao_declaradas"] for x in livros),
      "edicoes_nao_confirmadas":sum(x["edicao_legada"]=="nao_confirmada" for x in livros),
      "hashes_originais_verificados":check["sha256_preflight_conferidos"],
      "snapshots_ausentes":check["snapshots_ausentes"],
      "schema_pdf_equivalente":False,
      "schema_zip_jsonl_candidato":True,
      "homologacao_documental":False,
      "homologacao_mecanica":False,
      "importacao":False,"persistencia":False,"publicacao":False
    }
