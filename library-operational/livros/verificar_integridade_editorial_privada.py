#!/usr/bin/env python3
"""Prova o que os seis ZIPs de fato contêm, sem supor livro editorial completo."""
from __future__ import annotations
import argparse
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
from collections import Counter
import json
from extrair_exaustivo_privado import CODES


def check(code,filename):
    with ZipFile(filename) as z:
        corrupted=z.testzip()
        if corrupted:raise ValueError(f'ZIP corrompido {code}: {corrupted}')
        m=json.loads(z.read('manifesto.json'))
        a=json.loads(z.read('auditoria.json'))
        d=json.loads(z.read('rc4/diagnostico.json'))
        if m.get('code')!=code or d.get('scope',{}).get('publication')!=code:
            raise ValueError('Livro cruzado com outra publicação: '+code)
        cnt=Counter();all_ids=set();unknown_paths=set();all_paths=set();composite=None
        declared={x['path'] for x in m.get('files',[]) if isinstance(x,dict) and isinstance(x.get('path'),str)}
        for line in z.open('registros.jsonl'):
            row=json.loads(line)
            cnt['registros_total']+=1
            cnt['part_'+row.get('partition','indefinida')]+=1
            rid=row.get('id')
            if rid in all_ids:raise ValueError('ID de origem duplicado')
            all_ids.add(rid)
            path=row.get('path')
            if path:
                all_paths.add(path)
                if path not in declared:unknown_paths.add(path)
            if row.get('partition')=='livro_composto':
                if composite is not None:raise ValueError('livro_composto duplicado')
                composite=row
        if composite is None:raise ValueError('livro_composto ausente')
        chapters=sum(len(b.get('data',[])) for b in composite['data'].get('bookData',[]) if isinstance(b,dict))
        content_payload=sum(bool(b.get('data')) for b in composite['data'].get('bookData',[]) if isinstance(b,dict))
        return {
            'codigo':code,'sha256_zip':sha256(Path(filename).read_bytes()).hexdigest(),
            'crc_zip':'aprovado','membros_zip':len(z.namelist()),
            'registros_total':cnt['registros_total'],'livros_compostos':cnt['part_livro_composto'],
            'capitulos_ou_secoes_nos_dados':chapters,'blocos_bookData':content_payload,
            'caminhos_origem_distintos':len(all_paths),'fora_do_inventario_declarado':len(unknown_paths),
            'arquivos_fonte_catalogados_no_manifesto':len(declared),
            'arquivos_fontes_embutidos':bool(m.get('rawIncluded')),
            'livro_original_integralmente_comprovado':False,
            'status_homologacao_do_pacote':str(m.get('homologationStatus')),
            'bloquear_importacao':bool(m.get('bloquear_importacao')),
            'escopo_do_pacote':m.get('scope'),
            'edicao_declarada_no_RC4':d.get('scope',{}).get('edition'),
            'dependencias_externas_permitidas_pelo_pacote':m.get('allowedDependencySources'),
            'inventario_declarado_engloba_toda_publicacao':False,
            'fonte_editorial_validada_independentemente':False,
        }


def run(zipdir,output):
    results={}
    for code in CODES:
        matches=list(Path(zipdir).glob(code+'-*.zip'))
        if len(matches)!=1:raise ValueError('Esperado exatamente 1 ZIP: '+code)
        results[code]=check(code,matches[0])
    Path(output).parent.mkdir(parents=True,exist_ok=True)
    Path(output).write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return results

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--zip-dir',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();print(json.dumps(run(a.zip_dir,a.out),ensure_ascii=False,indent=2))