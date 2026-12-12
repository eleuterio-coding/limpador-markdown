"""Auditoria estrutural de marcadores de páginas de seis ZIPs privados, somente-leitura."""
import json
import zipfile
from pathlib import Path

CODES=frozenset(("XPHB","XDMG","XMM","XGE","TCE","MTF"))

def auditar_um(code,arquivo):
    if code not in CODES:raise ValueError("codigo_invalido")
    path=Path(arquivo)
    if not path.is_file() or path.suffix.lower()!=".zip":raise ValueError("arquivo_invalido")
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        if len(names)!=len(set(names)) or "entidades-candidatas.jsonl" not in names:
            raise ValueError("manifesto_ausente_ou_duplicado")
        if any(name.lower().endswith(".pdf") for name in names):raise ValueError("pdf_inesperado")
        total,com,sem,ids=0,0,0,set()
        for raw in z.read("entidades-candidatas.jsonl").splitlines():
            if not raw.strip():continue
            try:row=json.loads(raw)
            except (UnicodeDecodeError,json.JSONDecodeError) as exc:raise ValueError("jsonl_invalido") from exc
            if not isinstance(row,dict) or not isinstance(row.get("data"),dict):raise ValueError("dados_invalidos")
            d=row["data"]
            if (d.get("source")!=code or not isinstance(row.get("path"),str)
                or not row["path"].startswith("data/") or not row["path"].endswith(".json")
                or not isinstance(row.get("pointer"),str) or not row["pointer"].startswith("/")
                or row.get("id")!=row["path"]+"#"+row["pointer"]):
                raise ValueError("fonte_ou_identidade_invalida")
            if row["id"] in ids:raise ValueError("identidade_duplicada")
            ids.add(row["id"])
            if d.get("page") is None:sem+=1
            elif type(d["page"]) is int and d["page"]>0:com+=1
            else:raise ValueError("pagina_malformada")
            total+=1
        if not total:raise ValueError("lote_vazio")
    return {"codigo":code,"entidades":total,"com_pagina":com,"sem_pagina":sem,
            "pdfs_embutidos":0,"conteudo_fiel_comprovado":False,"homologado":False,
            "importacao":False}

def auditar_seis(arquivos):
    if not isinstance(arquivos,dict) or set(arquivos)!=CODES:
        raise ValueError("seis_fontes_obrigatorias")
    linhas=[auditar_um(c,arquivos[c]) for c in sorted(CODES)]
    return {"formato":"hub-cobertura-paginas-privadas/1.0","fontes":len(linhas),
            "entidades":sum(x["entidades"] for x in linhas),
            "com_pagina":sum(x["com_pagina"] for x in linhas),
            "sem_pagina":sum(x["sem_pagina"] for x in linhas),
            "pdfs_embutidos":0,"por_fonte":linhas,"fidelidade_validada_pdf":False,
            "homologado":False,"importacao":False,"publicacao":False}
