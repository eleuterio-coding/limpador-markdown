"""Diagnóstico RC4 com verificação do ZIP inteiro, estritamente somente-leitura.

Os seis caminhos e o relatório de preflight ficam FORA do GitHub. Este módulo
não admite, importa, executa ou homologa fontes e não altera selos/snapshots.
"""
import hashlib
import json
import re
import stat
import zipfile
from pathlib import Path

CODES = ("XPHB", "XDMG", "XMM", "XGE", "TCE", "MTF")
REQUIRED = frozenset(("rc4/diagnostico.json", "rc4/selo.json", "manifesto.json"))
DIGEST = re.compile(r"^[0-9a-f]{64}$")


def _json_fechado(data):
    def pares_sem_duplicidade(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("json_com_chaves_duplicadas")
            result[key] = value
        return result
    return json.loads(data, object_pairs_hook=pares_sem_duplicidade)


def _nome_seguro(name):
    return (isinstance(name, str) and bool(name) and not name.startswith("/")
            and "\\" not in name and all(p not in ("", ".", "..") for p in name.split("/"))
            and not re.match(r"^[A-Za-z]:", name))


def _sha256_arquivo(path):
    h = hashlib.sha256()
    with path.open("rb") as fp:
        for chunk in iter(lambda: fp.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def auditar_rc4_lote_privado(arquivos, relatorio, *, diretorio_privado="/mnt/data"):
    """Exige os seis ZIPs autenticados e o preflight original; recusa qualquer divergência.

    Retorno é exclusivamente agregado, sem hashes, caminhos, textos ou IDs editoriais.
    Os diagnósticos dos ZIPs continuam BLOQUEADOS independentemente do resultado.
    """
    if not isinstance(arquivos, dict) or set(arquivos) != set(CODES):
        raise ValueError("seis_codigos_obrigatorios")
    if not isinstance(relatorio, dict):
        raise ValueError("relatorio_invalido")
    body = relatorio.get("resultado", relatorio)
    if (relatorio.get("exit_code", 0) != 0
            or not isinstance(body, dict)
            or body.get("formato") != "hub-resultado-triagem/1.0"
            or body.get("bloquear_importacao") is not True
            or body.get("homologado") is not False or body.get("admitidos") != 0):
        raise ValueError("preflight_sem_bloqueio_confirmado")
    rows = body.get("resultados")
    if (not isinstance(rows, list) or len(rows) != len(CODES)
            or any(not isinstance(r, dict) for r in rows)
            or {r.get("codigo") for r in rows} != set(CODES)):
        raise ValueError("preflight_incompleto_ou_duplicado")
    by_code = {r["codigo"]: r for r in rows}
    paths = [Path(arquivos[c]).resolve(strict=True) for c in CODES]
    root = Path(diretorio_privado).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("diretorio_privado_invalido")
    if (len(set(paths)) != len(CODES) or any(
            not p.is_file() or p.suffix.lower() != ".zip" or
            not p.is_relative_to(root) for p in paths)):
        raise ValueError("zip_fora_da_area_privada_ou_duplicado")

    total_files = 0
    for code, path in zip(CODES, paths):
        r = by_code[code]
        if (r.get("digest_esperado_conferido") is not True
                or r.get("bloquear_importacao") is not True
                or r.get("admitido") is not False or r.get("homologado") is not False
                or not isinstance(r.get("sha256"), str)
                or not DIGEST.fullmatch(r["sha256"])
                or type(r.get("bytes")) is not int or r["bytes"] <= 0
                or type(r.get("arquivos_zip")) is not int or r["arquivos_zip"] <= 0):
            raise ValueError("preflight_livro_invalido")
        if path.stat().st_size != r["bytes"] or _sha256_arquivo(path) != r["sha256"]:
            raise ValueError("sha256_ou_tamanho_zip_divergente")
        with zipfile.ZipFile(path) as z:
            members = z.infolist()
            names = [m.filename for m in members if not m.is_dir()]
            if (len(names) != r["arquivos_zip"] or len(names) != len(set(names))
                    or len({n.casefold() for n in names}) != len(names)
                    or any(not _nome_seguro(m.filename.rstrip("/")) or
                           stat.S_ISLNK((m.external_attr >> 16) & 0xffff)
                           for m in members)):
                raise ValueError("arquivo_zip_interno_invalido")
            if not REQUIRED.issubset(set(names)):
                raise ValueError("rc4_arquivos_obrigatorios_ausentes")
            diagnostic = _json_fechado(z.read("rc4/diagnostico.json"))
            seal = _json_fechado(z.read("rc4/selo.json"))
            meta = _json_fechado(z.read("manifesto.json"))
            if (not isinstance(diagnostic, dict) or not isinstance(meta, dict)
                    or not isinstance(seal, dict) or diagnostic != meta.get("rc4")
                    or diagnostic.get("scope", {}).get("publication") != code
                    or diagnostic.get("planStatus") != "bloqueado"
                    or diagnostic.get("snapshotInput") != "ausente"
                    or diagnostic.get("releaseIntegrity") != "divergente"
                    or diagnostic.get("bloquear_importacao") is not True):
                raise ValueError("rc4_diagnostico_ou_manifesto_invalido")
            files = seal.get("files")
            if (seal.get("algorithm") != "SHA-256"
                    or not isinstance(files, dict) or not files
                    or "rc4/selo.json" in files):
                raise ValueError("rc4_selo_invalido")
            for name, expected in files.items():
                if (not _nome_seguro(name) or name not in names
                        or not isinstance(expected, str) or not DIGEST.fullmatch(expected)
                        or hashlib.sha256(z.read(name)).hexdigest() != expected):
                    raise ValueError("rc4_digest_interno_divergente")
            total_files += len(names)

    return {"formato":"hub-rc4-integridade-conservadora/1.0",
            "fontes_examinadas":len(CODES),"arquivos_zip_verificados":total_files,
            "sha256_preflight_conferidos":len(CODES),
            "selos_rc4_internos_validos":len(CODES),
            "snapshots_ausentes":len(CODES),"pacotes_rc4_bloqueados":len(CODES),
            "habilita_importacao":False,"homologado":False,
            "persistencia":False,"publicacao":False,
            "diagnostico_apenas":True}
