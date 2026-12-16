#!/usr/bin/env python3
"""Testes numéricos determinísticos de regras/tabelas dos seis ZIPs locais.

Testa coerência de fórmulas/intervalos explicitamente declarados; demais
componentes permanecem sem homologação. Não reescreve nenhum valor da fonte.
"""
from __future__ import annotations
import argparse
from collections import Counter
from decimal import Decimal
from fractions import Fraction
import json
from pathlib import Path
import re
from extrair_exaustivo_privado import CODES
from hashlib import sha256

FORMULA=re.compile(r'^\s*(\d+)d(\d+)\s*([+-]\s*\d+)?\s*$',re.I)
ROLL_COLUMN=re.compile(r'^d(\d{1,3})$',re.I)
INTERVAL=re.compile(r'^\s*(\d{1,3})\s*[-\u2013\u2014]\s*(\d{1,3})\s*$')
INTEGER=re.compile(r'^\s*(\d{1,3})\s*$')
TOKEN=re.compile(r'\{=([A-Za-z]\w*)\}')


def avg_dice(expr):
    if not isinstance(expr,str):return None
    match=FORMULA.fullmatch(expr)
    if not match:return None
    n,faces=map(int,match.group(1,2))
    modifier=int(match.group(3).replace(' ','')) if match.group(3) else 0
    if n<=0 or faces<=0:return None
    result=Fraction(n*(faces+1),2)+modifier
    return result.numerator//result.denominator


def table_audit(node):
    headers=node.get('colLabels')
    rows=node.get('rows')
    if not isinstance(headers,list) or not isinstance(rows,list) or not headers:return None
    roll=ROLL_COLUMN.fullmatch(str(headers[0]).strip())
    if not roll:return None
    faces=int(roll.group(1))
    if not 1<=faces<=100:return {'classe':'dados_de_tabela_invalidos','motivo':'faces_incoerentes'}
    covered=Counter()
    for row in rows:
        if not isinstance(row,(list,tuple)) or not row:
            return {'classe':'intervalos_nao_interpretaveis','motivo':'linha_sem_coluna'}
        cell=row[0]
        if isinstance(cell,dict) and cell.get('type')=='cell' and isinstance(cell.get('roll'),dict):
            roll=cell['roll']
            if type(roll.get('exact'))==int:
                low=high=roll['exact']
            elif type(roll.get('min'))==int and type(roll.get('max'))==int:
                low,high=roll['min'],roll['max']
            else:
                return {'classe':'intervalos_nao_interpretaveis','motivo':'celula_de_rolagem_invalida'}
        else:
            label=str(cell).strip(); it=INTERVAL.fullmatch(label)
            if it:
                low,high=map(int,it.groups())
                if faces==100 and it.group(2)=='00':high=100
            elif INTEGER.fullmatch(label):
                low=high=int(label)
                if faces==100 and label=='00':low=high=100
            else:
                return {'classe':'intervalos_nao_interpretaveis','motivo':'rotulo_nao_numerico',
                        'valor_hash':sha256(label.encode()).hexdigest()}
        if low>high or low<1 or high>faces:
            return {'classe':'dados_de_tabela_invalidos','motivo':'intervalo_fora_dos_limites'}
        for n in range(low,high+1):covered[n]+=1
    miss=[i for i in range(1,faces+1) if covered[i]==0]
    dup=[i for i,v in covered.items() if v>1]
    return {'classe':'cobertura_completa' if not miss and not dup else 'cobertura_dados_incompleta',
            'rolagens_com_resultado_unico_testadas':faces if not miss and not dup else faces-len(miss)-len(dup),
            'faces':faces,'quantidade_linhas':len(rows),
            'lacunas':miss[:25],'sobreposicoes':dup[:25],
            'quantidade_lacunas':len(miss),'quantidade_sobreposicoes':len(dup)}


def tables(node,path='$'):
    if isinstance(node,dict):
        test=table_audit(node)
        if test is not None:yield path,test
        for key,v in node.items():yield from tables(v,path+'/'+key)
    elif isinstance(node,list):
        for i,x in enumerate(node):yield from tables(x,path+'/'+str(i))


def simple_tests(item):
    typ=item.get('categoria'); rule=item.get('regra')
    successes=[];failures=[];limits=[]
    if not isinstance(rule,dict):return successes,failures,limits
    if typ=='monster':
        hp=rule.get('hp')
        if isinstance(hp,dict) and isinstance(hp.get('average'),int):
            expected=avg_dice(hp.get('formula'))
            if expected is not None:
                if expected==hp['average']:successes.append('pv_medio_consistente_com_formula')
                else:failures.append({'tipo':'pv_medio_diferente_da_formula','publicado':hp['average'],'calculado':expected})
            else:limits.append('formula_de_pv_nao_interpretavel')
        for att in ('str','dex','con','int','wis','cha'):
            if att in rule:
                v=rule[att]
                if type(v)==int and 1<=v<=30:successes.append('atributo_valido:'+att)
                else:failures.append({'tipo':'atributo_fora_limites','atributo':att})
    if typ=='spell':
        if type(rule.get('level'))==int and 0<=rule['level']<=9:successes.append('nivel_magia_0_a_9')
        else:failures.append({'tipo':'nivel_de_magia_invalido'})
        if isinstance(rule.get('time'),list) and rule['time']:successes.append('tempo_conjuracao_presente')
        else:failures.append({'tipo':'tempo_conjuracao_ausente'})
        if isinstance(rule.get('duration'),list) and rule['duration']:successes.append('duracao_presente')
        else:failures.append({'tipo':'duracao_ausente'})
    if typ in ('classFeature','subclassFeature') and 'level' in rule:
        lv=rule['level']
        if type(lv)==int and 1<=lv<=20:successes.append('nivel_de_caracteristica_valido')
        else:failures.append({'tipo':'nivel_de_caracteristica_invalido'})
    for pointer,t in tables(rule):
        if t['classe']=='cobertura_completa':successes.append('tabela_'+pointer+'_completa')
        elif t['classe']=='intervalos_nao_interpretaveis':limits.append('tabela_com_intervalos_nao_interpretaveis:'+pointer)
        else:failures.append({'tipo':'tabela:'+pointer,**t})
    return successes,failures,limits


def run(inputdir,audit,codes=CODES):
    inputdir,audit=Path(inputdir),Path(audit)
    if inputdir.resolve()==audit.resolve():raise ValueError('Auditoria e saída devem ser separadas')
    audit.mkdir(parents=True,exist_ok=True)
    summary={}
    for code in codes:
        records=json.loads((inputdir/(code+'.json')).read_text(encoding='utf8'))
        issues=[];limits=[];counts=Counter()
        for item in records:
            success,fail,lim=simple_tests(item)
            key=sha256(json.dumps(item,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
            counts['regras_candidatas_testadas']+=1
            counts['checks_passados']+=len(success)
            counts['anomalias_numericas']+=len(fail)
            counts['limitacoes_de_formato']+=len(lim)
            for x in fail:issues.append({'registro_hash':key,'categoria':item.get('categoria'),'nome':item.get('nome'),**x})
            for x in lim:limits.append({'registro_hash':key,'categoria':item.get('categoria'),'motivo':x})
        (audit/(code+'-anomalias-numericas.json')).write_text(json.dumps(issues,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        (audit/(code+'-limitacoes-mecanicas.json')).write_text(json.dumps(limits,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        summary[code]=dict(counts)
    (audit/'resumo-testes-mecanicos.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return summary


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--audit',type=Path,required=True)
    a=p.parse_args();print(json.dumps(run(a.input,a.audit),ensure_ascii=False,indent=2))