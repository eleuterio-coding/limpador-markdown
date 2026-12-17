#!/usr/bin/env python3
"""Revisão aritmética incremental dos ZIPs privados, sem homologação automática.

Executável isolado acoplável ao pipeline existente do Extrator. Não baixa dados,
não usa SRD, não publica payloads e não substitui os JSONs consultivos da v7.
"""
from __future__ import annotations

import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import zipfile

BOOKS = ("XPHB", "XDMG", "XMM", "TCE", "MTF", "XGE")
BASELINE_V7 = {"XPHB": (3011, 220), "XDMG": (3194, 745),
               "XMM": (2350, 108), "TCE": (1426, 266),
               "MTF": (1251, 484), "XGE": (1229, 93)}
DICE = re.compile(r"^\s*(\d{1,4})\s*d\s*(\d{1,6})\s*(?:([+-])\s*(\d{1,8}))?\s*$", re.I)
FIXED_DAMAGE = re.compile(r"(?<!\d)(?P<fixed>\d{1,6})\s*\(\s*\{@damage\s+(?P<dice>\d+d\d+(?:\s*[+-]\s*\d+)?)\}\s*\)", re.I)
MECHANICAL = ("action", "bonus", "reaction", "legendary", "mythic", "trait")
TRAP_CATEGORIES = ("trap", "hazard", "disease", "object")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def formula_mean(formula: str) -> Fraction | None:
    m = DICE.fullmatch(formula)
    if m is None:
        return None
    n, sides = int(m[1]), int(m[2])
    if not (1 <= n <= 1000 and 2 <= sides <= 1000000):
        return None
    mod = int(m[4] or 0) * (-1 if m[3] == "-" else 1)
    return Fraction(n * (sides + 1), 2) + mod


def compare(fixed: int, formula: str) -> dict:
    mean = formula_mean(formula)
    if mean is None:
        return {"valor_fixo": fixed, "formula": formula, "status": "nao_executado"}
    lo = mean.numerator // mean.denominator
    hi = -(-mean.numerator // mean.denominator)
    return {"valor_fixo": fixed, "formula": formula,
            "media_exata": f"{mean.numerator}/{mean.denominator}",
            "status": "aritmeticamente_compativel" if fixed in (lo, hi) else "divergencia_aritmetica"}


def walk(value, pointer=""):
    if isinstance(value, str):
        yield pointer, value
    elif isinstance(value, dict):
        for k, v in value.items():
            yield from walk(v, pointer + "/" + k.replace("~", "~0").replace("/", "~1"))
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from walk(v, pointer + "/" + str(i))


def candidate_checks(book: str, record: dict):
    if record.get("partition") != "entidade_candidata":
        return
    data = record.get("data")
    if not isinstance(data, dict):
        return
    origin = record.get("id", "")
    hp = data.get("hp")
    if isinstance(hp, dict) and isinstance(hp.get("average"), int) and isinstance(hp.get("formula"), str):
        yield origin, "/hp", "pontos_vida", compare(hp["average"], hp["formula"]), data.get("name")
    for field in MECHANICAL + (("entries",) if record.get("category") in TRAP_CATEGORIES else ()):  # não comparar níveis com dano
        if field not in data:
            continue
        for pointer, txt in walk(data[field], "/" + field):
            for m in FIXED_DAMAGE.finditer(txt):
                # Número antes de uma fórmula nem sempre é dano: em tabelas de níveis pode ser nível.
                before = txt[max(0, m.start() - 80):m.start()].lower()
                if re.search(r"\b(?:level|levels|nível|níveis)\b", before):
                    continue
                yield origin, pointer + "/dano:" + str(m.start()), "dano_fixo", compare(int(m["fixed"]), m["dice"]), data.get("name")


def load_jsonl(raw: bytes):
    for i, line in enumerate(raw.splitlines(), 1):
        if line.strip():
            r = json.loads(line)
            if not isinstance(r, dict) or not isinstance(r.get("id"), str):
                raise ValueError(f"Registro inválido na linha {i}")
            yield r


def audited_file(zipfile_path: Path, code: str):
    with zipfile.ZipFile(zipfile_path) as z:
        bad = z.testzip()
        if bad:
            raise ValueError(f"CRC inválido no ZIP {code}: {bad}")
        names = z.namelist()
        if len(names) != len(set(names)):
            raise ValueError(f"Membros duplicados no ZIP {code}")
        if "registros.jsonl" not in names or "manifesto.json" not in names:
            raise ValueError(f"Arquivo obrigatório ausente em {code}")
        manifest = json.loads(z.read("manifesto.json"))
        if manifest.get("code") != code:
            raise ValueError(f"Código de publicação divergente em {code}")
        candidates = 0
        all_records = 0
        checks = []
        private = []
        status = Counter()
        for r in load_jsonl(z.read("registros.jsonl")):
            all_records += 1
            if r.get("partition") == "entidade_candidata":
                candidates += 1
            for origin, pointer, kind, chk, name in candidate_checks(code, r):
                marker = hashlib.sha256(f"{code}\0{origin}\0{pointer}\0{kind}".encode()).hexdigest()
                checks.append({"id": marker, "tipo": kind, **chk})
                private.append({"id": marker, "nome": name, "registro": origin, "campo": pointer,
                                "tipo": kind, **chk})
                status[chk["status"]] += 1
        if "entidades-candidatas.jsonl" in names:
            explicit = sum(1 for _ in load_jsonl(z.read("entidades-candidatas.jsonl")))
            if explicit != candidates:
                raise ValueError(f"Inventário de candidatos inconsistente: {code}: {explicit} != {candidates}")
        if len(set(x["id"] for x in checks)) != len(checks):
            raise ValueError(f"Checagens duplicadas em {code}")
        return {"registros": all_records, "entidades_fonte": candidates,
                "checagens": len(checks), "resultados": dict(status)}, checks, private


def find_sources(source_dir: Path) -> dict:
    found = {}
    for code in BOOKS:
        matches = [p for p in source_dir.glob(code + "-*.zip") if p.is_file()]
        if len(matches) != 1:
            raise ValueError(f"Esperado exatamente 1 ZIP do livro {code}, encontrados: {len(matches)}")
        found[code] = matches[0]
    return found


def validate_v7(v7_dir: Path | None):
    if v7_dir is None:
        return {"acesso": "checkpoint_publico_apenas", "reconciliacao_v7_privada": False}
    ckfile = v7_dir / "checkpoint-v7.json"
    if not ckfile.exists():
        raise ValueError("Pasta v7 informada sem checkpoint-v7.json")
    ck = json.loads(ckfile.read_text(encoding="utf-8"))
    if ck.get("format") != "hub-rpg-regras/7.0":
        raise ValueError("Formato do checkpoint v7 inválido")
    for code in BOOKS:
        f = v7_dir / "json-consultivos" / (code + ".json")
        p = v7_dir / "auditoria-privada" / (code + "-pendentes.json")
        if not f.is_file() or not p.is_file():
            raise ValueError("Biblioteca v7 não está íntegra: " + code)
        if sha256(f) != ck["sha256_json"][code + ".json"]:
            raise ValueError("SHA-256 dos candidatos v7 divergente: " + code)
        if len(json.loads(f.read_text(encoding="utf-8"))) != BASELINE_V7[code][0]:
            raise ValueError("Contagem de candidatos v7 divergente: " + code)
        if len(json.loads(p.read_text(encoding="utf-8"))) != BASELINE_V7[code][1]:
            raise ValueError("Contagem de pendências v7 divergente: " + code)
    return {"acesso": "dados_v7_integros_confirmados", "reconciliacao_v7_privada": True}


def write_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def execute(source_dir: Path, output: Path, v7_dir: Path | None = None):
    if output.exists() and any(output.iterdir()):
        raise ValueError("Não sobrescrever diretório de entrega existente")
    baseline = validate_v7(v7_dir)
    sources = find_sources(source_dir)
    source_hashes = {code: sha256(path) for code, path in sources.items()}
    summaries = {}
    for code, path in sources.items():
        summ, checks, private = audited_file(path, code)
        summaries[code] = summ
        write_json(output / "dados-mecanicos-incrementais" / (code + ".json"), {
            "formato": "rpg-extractor/8.0-diagnostico",
            "livro": code, "edicao": "2024" if code in ("XPHB", "XDMG", "XMM") else "anterior_a_2024",
            "escopo": "apenas_confronto_aritmetico_de_formulas_e_valores_fixos",
            "homologacao_semantica": False, "regras_finais_completas": False,
            "checagens": checks})
        write_json(output / "auditoria-privada" / (code + "-rastreabilidade.json"), private)
    all_checks = Counter()
    for val in summaries.values():
        all_checks.update(val["resultados"])
    checkpoint = {"formato": "hub-rpg-regras/8.0-incremental-aritmetico",
        "base_git": "2175255861aa9e3d81a00fe18fcf806f198d4552",
        "branch": "dev/srd-5.2.1", "fonte": "seis_ZIPs_privados_fornecidos",
        "integridade_v7": baseline,
        "contagens_v7_reportadas": {c: {"candidatos": v[0], "pendencias": v[1]}
                                      for c, v in BASELINE_V7.items()},
        "fila_v7_modificada": False,
        "herancas_externas_v7_modificadas": False,
        "stone_cursed_corrigido_na_fonte": False,
        "integracao_hub_autorizada": False,
        "homologacao_semantica": False,
        "completude_editorial": False,
        "por_livro": summaries, "resumo_checagens": dict(all_checks),
        "sha256_fontes_privadas": source_hashes}
    checkpoint["sha256_artefatos"] = {p.name: sha256(p) for p in sorted((output / "dados-mecanicos-incrementais").glob("*.json"))}
    write_json(output / "checkpoint-privado-v8.json", checkpoint)
    for zname, members in [("seis-jsons-incrementais-v8.zip", [output / "dados-mecanicos-incrementais"]),
                           ("auditoria-privada-v8.zip", [output / "auditoria-privada"])]:
        with zipfile.ZipFile(output / zname, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for folder in members:
                for file in sorted(folder.glob("*.json")):
                    archive.write(file, file.relative_to(output))
        with zipfile.ZipFile(output / zname) as check:
            if check.testzip():
                raise ValueError("Falha no ZIP de saída")
    return checkpoint


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--zip-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--v7", type=Path)
    args = parser.parse_args()
    ck = execute(args.zip_dir, args.output, args.v7)
    print(json.dumps({"por_livro": ck["por_livro"], "resumo": ck["resumo_checagens"]}, ensure_ascii=False))