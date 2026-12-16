"""Diagnostico privado de bases antigas ausentes e formulas contraditorias.

Nao baixa fontes nem corrige o texto do livro: conserva o delta sem a base e
registra a formula original mais uma hipotese separada para auditoria.
"""
import argparse,json,re,zipfile
from pathlib import Path
from collections import defaultdict,Counter
from resolver_pendencias_com_evidencias_v7 import CODES,signature
def source_records(zipfile_path):
    with zipfile.ZipFile(zipfile_path) as z:
        for line in z.open('registros.jsonl'):
            r=json.loads(line)
            if r.get('partition')!='livro_composto' and isinstance(r.get('data'),dict):yield r
def diagnose(code,zip_path,v6):
    source={r.get('id'):r for r in source_records(zip_path)}
    p=Path(v6)
    depend=json.loads((p/'auditoria-privada/dependencias'/f'{code}-herancas.json').read_text())
    candidates=json.loads((p/'json-consultivos'/f'{code}.json').read_text())
    by_name=defaultdict(list)
    for r in candidates:by_name[r.get('nome')].append(r)
    records=[]
    for ref in depend:
        if ref.get('status')=='composicao_sintatica':continue
        original=source.get(ref.get('identificador_privado'))
        if not original:raise ValueError('Origem ausente: '+str(ref.get('identificador_privado')))
        data=original['data'];copy=data.get('_copy')
        if not isinstance(copy,dict):raise ValueError('Copia original ausente')
        rest={k:v for k,v in data.items() if k not in ('source','page','name','_copy')}
        records.append({'identificador_privado':ref['identificador_privado'],
            'nome':ref['nome'],'categoria':ref['categoria'],
            'base_externa':{'nome':copy.get('name'),'codigo':copy.get('source')},
            'parametros_locais':rest,'operacoes_adicionais':copy.get('_mod'),
            'modelos':copy.get('_templates'),
            'regras_com_mesmo_nome':[{'categoria':r['categoria'],'hash':signature(r)}
                                      for r in by_name.get(ref['nome'],[])],
            'materializacao_completa':False})
    return records
def stone_cursed(v6):
    rules=json.loads((Path(v6)/'json-consultivos/MTF.json').read_text())
    matches=[r for r in rules if r.get('categoria')=='monster' and r.get('nome')=='Stone Cursed']
    if len(matches)!=1:raise ValueError('Entidade ambigua')
    item=matches[0];hp=item['regra']['hp'];con=item['regra']['con']
    m=re.fullmatch(r'(\d+)d(\d+)\s*\+\s*(\d+)',hp['formula'])
    if not m:raise ValueError('Formula inesperada')
    dice,face,bonus=map(int,m.groups());conmod=(con-10)//2
    formula_mean=dice*(face+1)/2+bonus
    corrected=f'{dice}d{face} + {dice*conmod}'
    return {'nome':'Stone Cursed','pv_fixo':hp['average'],
            'formula_da_fonte':hp['formula'],'media_da_formula':formula_mean,
            'bonus_de_constituicao':conmod,'hipotese_documentada':corrected,
            'corrige_fonte':False,'homologacao_da_hipotese':False}
def run(zip_dir,v6,output):
    zip_dir,v6,output=map(Path,(zip_dir,v6,output))
    output.mkdir(parents=True,exist_ok=True);summary={}
    for code in CODES:
        matches=list(zip_dir.glob(code+'-*.zip'))
        if len(matches)!=1:raise ValueError('ZIP ambiguo ou ausente: '+code)
        rows=diagnose(code,matches[0],v6)
        (output/f'{code}-bases-externas.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
        summary[code]={'bases_ausentes':len(rows),'deltas_preservados':len(rows)}
    (output/'anomalia-PV-MTF.json').write_text(json.dumps(stone_cursed(v6),ensure_ascii=False,indent=2)+'\n')
    return summary
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--zip-dir',type=Path,required=True)
    p.add_argument('--v6',type=Path,required=True);p.add_argument('--private-out',type=Path,required=True)
    a=p.parse_args();print(json.dumps(run(a.zip_dir,a.v6,a.private_out),ensure_ascii=False))
