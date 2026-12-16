"""Valida contratos MECÂNICOS LOCAIS, não o significado integral da regra.

Inspeciona todos os candidatos e pendentes exportados; nunca promove regras à
homologação. Os registros e seus localizadores não entram no GitHub público.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

CODES=('XPHB','XDMG','XMM','TCE','MTF','XGE')
DICE=re.compile(r'(?i)(?<!\w)\d+d\d+\b')
DC=re.compile(r'(?i)\b(?:DC|CD)\s*\d+\b')
CONDITIONS=re.compile(r"(?i)\b(?:if|unless|except|instead|cannot|can't|until|while|when|whenever|only if)\b")
DYNAMIC=re.compile(r'\{=[^}]+\}|\{\{[^}]+\}\}|#\$prompt_')

def strings(value):
    if isinstance(value,str):yield value
    elif isinstance(value,list):
        for x in value:yield from strings(x)
    elif isinstance(value,dict):
        for key,x in value.items():
            if key not in ('name','nome','caption'):yield from strings(x)

def inspect(item):
    """O resultado é uma verificação sintática pontual, não uma regra validada."""
    category=item.get('categoria')
    raw=item.get('regra')
    text=' '.join(strings(raw))
    checks=[];issues=[];risks=[]
    if isinstance(raw,dict):
        if 'heranca_de_regra_nao_resolvida' in raw:risks.append('heranca_pendente')
        if 'variantes_de_regra_nao_aplicadas' in raw:risks.append('variantes_pendentes')
        if 'entriesTemplate' in raw:risks.append('modelo_pendente')
        if category=='spell':
            lvl=raw.get('level')
            if type(lvl)==int and 0<=lvl<=9:checks.append('nivel_magia_0_9')
            else:issues.append('nivel_de_magia_ausente_ou_invalido')
            for field in ('time','duration'):
                if isinstance(raw.get(field),list) and raw[field]:checks.append('campo_'+field)
                else:issues.append('campo_'+field+'_ausente')
            if raw.get('range') is None:issues.append('alcance_ausente')
        if category in ('classFeature','subclassFeature') and raw.get('level') is not None:
            if type(raw['level'])==int and 1<=raw['level']<=20:checks.append('nivel_caracteristica_1_20')
            else:issues.append('nivel_caracteristica_invalido')
        if category=='monster':
            for attr in ('str','dex','con','int','wis','cha'):
                if attr in raw:
                    value=raw[attr]
                    if type(value)==int and 1<=value<=30:checks.append('atributo_'+attr)
                    else:issues.append('atributo_invalido_'+attr)
            hp=raw.get('hp')
            if isinstance(hp,dict) and 'average' in hp:
                if type(hp['average'])==int and hp['average']>=0:checks.append('pv_numerico_valido')
                else:issues.append('pv_invalido')
        if category in ('table','tabela_de_capitulo'):
            if isinstance(raw.get('rows'),list):checks.append('linhas_tabela_preservadas')
            elif 'rows' in raw:issues.append('linhas_tabela_invalidas')
    if DYNAMIC.search(text):risks.append('expressao_dinamica')
    if CONDITIONS.search(text):risks.append('condicao_ou_excecao_a_conferir')
    return {
        'hash':hashlib.sha256(json.dumps(item,ensure_ascii=False,sort_keys=True).encode()).hexdigest(),
        'categoria':category,'nome':item.get('nome'),
        'contratos_verificados':sorted(set(checks)),
        'anomalias':sorted(set(issues)),
        'risco':sorted(set(risks)),
        'dados':{'ocorrencias_de_dados':len(DICE.findall(text)),
                 'cds_explicitas':len(DC.findall(text))},
        'homologacao_semantica':False
    }

def run(output,review,private_audit,codes=CODES):
    private_audit=Path(private_audit).resolve()
    output=Path(output).resolve()
    review=Path(review).resolve()
    if private_audit in (output,review):
        raise ValueError('Relatório privado deve ficar separado das saídas')
    private_audit.mkdir(parents=True,exist_ok=True)
    summary={}
    for code in codes:
        records={}
        counts=Counter()
        for category,folder,suffix in [('candidatos',output,'.json'),
                                       ('pendentes',review,'-revisar.json')]:
            items=json.loads((folder/(code+suffix)).read_text(encoding='utf8'))
            records[category]=[inspect(item) for item in items]
            counts[category+'_inspecionados']+=len(items)
            for obj in records[category]:
                counts['contratos_locais_aprovados']+=len(obj['contratos_verificados'])
                counts['alertas_de_anomalia']+=len(obj['anomalias'])
                counts['avisos_de_risco']+=len(obj['risco'])
        (private_audit/(code+'-verificacoes-individuais.json')).write_text(
            json.dumps(records,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        summary[code]={'totais':dict(counts),'homologacao_semantica_integral':False}
    (private_audit/'resumo-sem-conteudo-editorial.json').write_text(
        json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return summary

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--review-dir',type=Path,required=True)
    p.add_argument('--private-audit',type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(run(a.output,a.review_dir,a.private_audit),ensure_ascii=False))
