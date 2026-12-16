#!/usr/bin/env python3
"""Inventário semântico unitário e rastreável dos seis livros privados.

Confronta TODOS os candidatos e pendentes com suas evidências de auditoria,
extrai sinais de regras de cada bloco e gera um registro de decisões por item.
A classificação automatizada nunca é homologação funcional; somente decisões
objetivas de 'bloco apenas identificador' podem ser concluídas automaticamente.
"""
from __future__ import annotations
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import argparse
import json
import re
from extrair_exaustivo_privado import CODES

# Esta gramática é indicativa: os metadados estruturados continuam íntegros.
DICE=re.compile(r'(?<![\w])(?:\d{1,3})?d(?:4|6|8|10|12|20|100|\d{1,3})(?:\s*[-+]\s*\d+)?\b',re.I)
SAVE=re.compile(r'(?i)\b(?:saving throws?|successful saves?|failed saves?|spell save|(?:DC|CD)\s*\d+|\b(?:STR|DEX|CON|INT|WIS|CHA)\b[^\n]{0,24}\bsave)\b')
ACTION=re.compile(r'(?i)\b(?:bonus action|reaction|legendary action|lair action|on your turn|when you hit|on a hit|when it hits|attack roll|melee(?: weapon| spell)? attack|ranged(?: weapon| spell)? attack|multiattack)\b')
DAMAGE=re.compile(r'(?i)\b(?:\d+\s+(?:fire|cold|poison|force|necrotic|radiant|psychic|thunder|lightning|acid|bludgeoning|piercing|slashing)\s+damage|damage rolls?|deal(?:s|t)?\s+(?:\d+d\d+\s+)?damage|take(?:s|n)?\s+(?:\d+d\d+\s+)?damage|hit points?|temporary hit points?|armor class|AC\s*\d+|resistan(?:t|ce) to|immun(?:e|ity) to)\b')
RESOURCE=re.compile(r'(?i)\b(?:spell slots?|charges?|proficiency bonus|skill checks?|ability checks?|attunement|short rest|long rest|recharge|expended uses|once per (?:turn|round|day|rest)|prerequisite|spellcasting modifier)\b')
TRIGGER=re.compile(r'(?i)\b(?:if|when|whenever|unless|until|while|each time|on a hit|as a reaction|at the start of|at the end of|when you|when a creature)\b')
EXCEPT=re.compile(r'(?i)\b(?:except|unless|instead|otherwise|even if|regardless|only if|cannot|can\'t|does not|do not|without|but not|rather than|in addition|no more than|at most|at least)\b')
PROCEDURAL=re.compile(r'(?i)\b(?:the DM|dungeon master|you can choose|choose one|choose a|roll on|roll a|make a check|make a saving throw|players? should|DM should|create an?|determine|select|you must|you can use|must decide|allow a|use the table)\b')
NORMATIVE=re.compile(r'(?i)\b(?:you|a creature|the creature|the target|a character|the character|the DM|a player|the player|each creature|the monster)\s+(?:can|must|may|gains?|takes?|deals?|loses?|regains?|makes?|rolls?|spends?|has|is|becomes?)\b')
HEAD_ONLY=re.compile(r'^[\w\s\-\.,:;()’\'/]{1,85}$')
DYNAMIC=re.compile(r'(?:\{=[^}]+\}|\{\{[^}]+\}\}|#\$prompt_|\$\{[^}]+\})')
SCALE=re.compile(r'(?i)\b(?:each|a|one)\s+(?:square|hex)\b[^.!?]{0,70}\b(?:represents?|equals?|corresponds to)\s+\d+\s*(?:feet|ft\.|meters?)\b')
CURRENCY=re.compile(r'(?i)\b(?:background|character|equipment|tool|weapon|armor|item|price|cost|spend|buy|pay|purchase|training)\b[^.!?]{0,115}\b\d+\s*(?:gp|sp|cp|pp|ep)\b')
GAME_TERMS=re.compile(r'(?i)\b(?:difficult terrain|advantage|disadvantage|initiative|spellcasting modifier|proficiency|saving throw|ability score|attunement|armor class|resistance|immunity)\b')
IMPERATIVE=re.compile(r'(?i)^(?:choose|select|roll|determine|assign|spend|add|subtract|divide|multiply|compare|apply|make)\b')
TRAINING=re.compile(r'(?i)\b(?:reduced?|increased?|modified?|rounded?|multiplied|divided)\s+by\b[^.!?]{0,70}\b(?:number|modifier|weeks?|days?|hours?|level|half)\b')
FIELDS_RULE={'level','cr','ac','hp','speed','str','dex','con','int','wis','cha','skill','save','senses',
             'range','time','duration','components','school','damage','damageTags','damageType','charges',
             'recharge','rechargeAmount','reqAttune','rarity','weight','cost','value','bonus','bonusWeapon',
             'bonusAc','bonusSavingThrow','bonusSpellAttack','bonusSpellSaveDc','prerequisite',
             'additionalSpells','trait','action','bonusAction','reaction','legendary','spellcasting',
             'lairActions','regionalEffects','resist','immune','vulnerable','conditionImmune',
             'itemMastery','uses','entriesHigherLevel','scalingLevelDice','roll','formula','rows','colLabels'}
ONLY_NAME={'name','caption','type','shortName','chapter'}


def serialize(x):return json.dumps(x,ensure_ascii=False,sort_keys=True)
def digest(x):return sha256(serialize(x).encode()).hexdigest()


def text_leaves(node,path='$',context=()):
    if isinstance(node,str):
        if node.strip():yield path,node,context
    elif isinstance(node,list):
        for i,v in enumerate(node):yield from text_leaves(v,path+'/'+str(i),context)
    elif isinstance(node,dict):
        context2=context+((node.get('type'),) if isinstance(node.get('type'),str) else ())
        for k,v in node.items():
            if k in {'name','caption','shortName','type','tag','source','page','id','uid','url','href'} or k.startswith('_'):continue
            yield from text_leaves(v,path+'/'+k,context2)


def indicators(value):
    checks={'dados':DICE,'salvaguarda':SAVE,'acao':ACTION,'dano_pv':DAMAGE,
            'recurso':RESOURCE,'gatilho':TRIGGER,'excecao':EXCEPT,
            'procedimento':PROCEDURAL,'norma_textual':NORMATIVE,'parametro_dinamico':DYNAMIC,
            'escala_mapa':SCALE,'moeda_equipamento':CURRENCY,'termo_mecanico':GAME_TERMS,
            'comando_procedural':IMPERATIVE,'ajuste_progressivo':TRAINING}
    return [key for key,rx in checks.items() if rx.search(value)]


def summarize(item):
    cat=item.get('categoria','')
    raw=item.get('regra')
    fragments=[];counts=Counter();flagged=[]
    for pointer,txt,context in text_leaves(raw):
        sig=indicators(txt)
        if sig:flagged.append({'campo':pointer,'sinais':sig,'hash_texto':sha256(txt.encode()).hexdigest()})
        counts['folhas_textuais']+=1
        for m in sig:counts[m]+=1
        if 'quote' in context:counts['citacoes_ou_falas']+=1
        if len(txt.strip())>5:counts['folhas_com_conteudo']+=1
    if isinstance(raw,dict):
        mechanical_fields=sorted(set(raw).intersection(FIELDS_RULE))
        dynamic=any('parametro_dinamico' in r['sinais'] for r in flagged)
        structure={'campos_mecanicos_explicitos':mechanical_fields,
                   'possui_heranca_pendente':'heranca_de_regra_nao_resolvida' in raw,
                   'possui_variantes_pendentes':'variantes_de_regra_nao_aplicadas' in raw,
                   'possui_parametros_dinamicos':dynamic}
    else:structure={'campos_mecanicos_explicitos':[],'possui_parametros_dinamicos':bool(DYNAMIC.search(raw)) if isinstance(raw,str) else False}
    risk={'dados','salvaguarda','acao','dano_pv','recurso','norma_textual',
          'escala_mapa','moeda_equipamento','termo_mecanico','ajuste_progressivo'}
    if cat in ('tabela_de_capitulo','table','tableGroup'):
        nature='tabela_consultiva_ou_mecanica'; certainty='estrutura_comprovada'
    elif isinstance(raw,dict) and set(raw)<=ONLY_NAME:
        nature='somente_identificador';certainty='estrutura_comprovada'
    elif cat in ('deity',) and isinstance(raw,dict) and not (set(raw)&FIELDS_RULE) and not any(set(f['sinais'])&risk for f in flagged):
        nature='contexto_de_cenario';certainty='indicativa'
    elif structure['campos_mecanicos_explicitos'] or any(set(f['sinais'])&risk for f in flagged):
        nature='mecanica_candidata';certainty='evidencia_sintatica'
    elif counts['procedimento'] or counts['comando_procedural']:
        nature='procedimento_candidato';certainty='evidencia_sintatica'
    elif cat.endswith('Fluff'):
        nature='contexto_ou_exemplo_a_distinguir';certainty='indicativa'
    elif isinstance(raw,str) and len(raw.split())<=8 and HEAD_ONLY.match(raw):
        nature='rotulo_ou_cabecalho';certainty='indicativa'
    else:
        nature='conteudo_sem_sinal_mecanico_explicito';certainty='indicativa'
    return {'natureza_detectada':nature,'grau_da_decisao':certainty,'contagens':dict(counts),
            'estrutura':structure,'evidencias_sintaticas':flagged,
            'homologacao_semantica':False}


def process(output,review,results,codes=CODES):
    output,review,results=map(Path,(output,review,results))
    if results.resolve() in (output.resolve(),review.resolve()):raise ValueError('Isolar a auditoria das saídas')
    results.mkdir(parents=True,exist_ok=True)
    summaries={}
    for code in codes:
        stats=Counter();classified={};all_ids=set();out=[]
        for origin,folder,suffix in (('candidata',output,'.json'),('pendente',review,'-revisar.json')):
            rows=json.loads((folder/(code+suffix)).read_text(encoding='utf8'))
            analyzed=[]
            for item in rows:
                decision=summarize(item)
                key=digest(item)
                if (origin,key) in all_ids:raise ValueError('Registro duplicado com status igual')
                all_ids.add((origin,key))
                record={'digest':key,'categoria':item.get('categoria'),'nome':item.get('nome'),
                        'origem':origin,'decisao':decision}
                analyzed.append(record)
                stats['total_'+origin]+=1
                stats[origin+'_'+decision['natureza_detectada']]+=1
                if origin=='pendente' and decision['natureza_detectada']=='somente_identificador':
                    stats['pendentes_sem_corpo_para_conferencia']+=1
                stats['folhas_textuais']=stats['folhas_textuais']+decision['contagens'].get('folhas_textuais',0)
            (results/(code+'-'+origin+'-analise.json')).write_text(
                json.dumps(analyzed,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        summaries[code]={**dict(stats),'itens_homologados_semanticamente':0,
            'revisao_semantica_integral_concluida':False}
    (results/'resumo-revisao-semanticamente-cautelosa.json').write_text(
        json.dumps(summaries,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return summaries


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--review-dir',type=Path,required=True)
    p.add_argument('--result',type=Path,required=True)
    args=p.parse_args()
    print(json.dumps(process(args.output,args.review_dir,args.result),ensure_ascii=False,indent=2))