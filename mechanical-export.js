/* Strict mechanical projection. Never copy source objects, labels or free text.
 * Omitted or contextual rules are not promoted. This is not a full rules engine. */
(function(root){'use strict';
const V='2.2.0-beta.2',bad=Symbol('unsupported');
const categories=new Set('monster spell item baseitem magicvariant itemGroup class subclass classFeature subclassFeature feat optionalfeature race subrace raceFeature background backgroundFeature action condition disease status variantrule table tableGroup object trap hazard vehicle reward boon facility bastion skill sense itemProperty itemMastery'.split(' '));
const attributes='str dex con int wis cha'.split(' '),skills='acrobatics|animal handling|arcana|athletics|deception|history|insight|intimidation|investigation|medicine|nature|perception|performance|persuasion|religion|sleight of hand|stealth|survival'.split('|'),damage='acid bludgeoning cold fire force lightning necrotic piercing poison psychic radiant slashing thunder'.split(' '),conditions='blinded charmed deafened exhaustion frightened grappled incapacitated invisible paralyzed petrified poisoned prone restrained stunned unconscious'.split(' '),creatures='aberration beast celestial construct dragon elemental fey fiend giant humanoid monstrosity ooze plant undead'.split(' ');
const num=x=>typeof x==='number'&&Number.isFinite(x)&&Math.abs(x)<=1e9?x:bad;
const integer=x=>Number.isInteger(x)&&Math.abs(x)<=1e9?x:bad;
const nonnegative=x=>typeof x==='number'&&Number.isFinite(x)&&x>=0&&x<=1e9?x:bad;
const nonnegInt=x=>Number.isInteger(x)&&x>=0&&x<=1e9?x:bad;
const bool=x=>typeof x==='boolean'?x:bad;
const one=values=>x=>values.includes(x)?x:bad;
const arr=f=>x=>{if(!Array.isArray(x)||x.length>10000)return bad;const out=x.map(f);return out.includes(bad)?bad:out;};
const obj=spec=>x=>{if(!x||typeof x!=='object'||Array.isArray(x)||!Object.keys(x).length)return bad;const out={};for(const k of Object.keys(x)){if(!Object.hasOwn(spec,k))return bad;const v=spec[k](x[k]);if(v===bad)return bad;out[k]=v;}return out;};
const alt=(...fs)=>x=>{for(const f of fs){const v=f(x);if(v!==bad)return v;}return bad;};
const exact=(spec,required)=>x=>{const v=obj(spec)(x);return v!==bad&&required.every(k=>Object.hasOwn(v,k))?v:bad;};
const enumArray=a=>arr(one(a));
const signed=x=>typeof x==='string'&&/^[+-]?\d{1,6}$/.test(x)?Number(x):integer(x);
const attrValues=f=>obj(Object.fromEntries(attributes.map(k=>[k,f])));
const skillValues=f=>obj(Object.fromEntries(skills.map(k=>[k,f])));
const distanceValue=exact({type:one(['self','touch','sight','unlimited','plane','feet','miles','special']),amount:nonnegative},['type']);
const range=alt(x=>{if(typeof x!=='string'||!/^\d{1,6}\/\d{1,6}$/.test(x))return bad;const [normal,long]=x.split('/').map(Number);return normal<=long?{normal,long,unit:'feet'}:bad;},exact({type:one(['point','line','cone','radius','sphere','hemisphere','cylinder','cube','special']),distance:distanceValue},['type']));
const time=arr(exact({number:nonnegative,unit:one(['action','bonus','reaction','round','minute','hour','day','special'])},['number','unit']));
const duration=arr(exact({type:one(['instant','timed','permanent','special']),duration:exact({type:one(['round','minute','hour','day','week','month','year']),amount:nonnegative,upTo:bool},['type','amount']),concentration:bool,ends:enumArray(['dispel','trigger','discharge'])},['type']));
const speed=alt(nonnegative,obj({walk:nonnegative,fly:nonnegative,swim:nonnegative,climb:nonnegative,burrow:nonnegative,canHover:bool}));
const ac=alt(nonnegative,arr(alt(nonnegative,exact({ac:nonnegative},['ac']))));
const hp=exact({average:nonnegative,formula:x=>typeof x==='string'&&/^\d{1,4}d\d{1,4}(?:\s*[+-]\s*\d{1,6})?$/i.test(x)?x.toLowerCase().replace(/\s/g,''):bad},['average']);
const cr=alt(nonnegative,x=>typeof x==='string'&&/^(?:\d{1,2}|1\/[248])$/.test(x)?(x.includes('/')?1/Number(x.slice(2)):Number(x)):bad);
const componentMaterial=alt(bool,exact({cost:nonnegative,consume:alt(bool,one(['optional']))},['cost']));
const components=obj({v:bool,s:bool,m:componentMaterial,r:bool});
const choose=exact({from:enumArray(attributes),count:nonnegInt,amount:integer},['from']);
const weighted=exact({from:enumArray(attributes),weights:arr(integer)},['from','weights']);
const ability=arr(obj({...Object.fromEntries(attributes.map(k=>[k,integer])),choose:alt(choose,exact({weighted},['weighted']))}));
const prerequisite=arr(obj({level:nonnegInt,ability:arr(attrValues(nonnegInt)),spellcasting:bool,spellcasting2020:bool,spellcastingFeature:bool,spellcastingPrepared:bool,proficiency:arr(obj({armor:one(['light','medium','heavy','shield']),weapon:one(['simple','martial'])}))}));
const property=enumArray('A AF BF F H L LD R RLD S T TH V 2H'.split(' '));
const spec={...Object.fromEntries(attributes.map(k=>[k,nonnegInt])),level:nonnegInt,passive:nonnegInt,weight:nonnegative,value:nonnegative,charges:nonnegInt,uses:nonnegInt,recharge:one(['dawn','dusk','midnight','restShort','restLong','short','long']),repeatable:bool,ac,hp,speed,cr,range,time,duration,components,ability,prerequisite,size:enumArray(['T','S','M','L','H','G','V']),school:one(['A','C','D','E','I','N','T','V']),dmgType:one(['A','B','C','F','O','L','N','P','I','Y','R','S','T']),damageInflict:enumArray(damage),conditionInflict:enumArray(conditions),conditionImmune:enumArray(conditions),resist:enumArray(damage),immune:enumArray(damage),vulnerable:enumArray(damage),savingThrow:enumArray(attributes),abilityCheck:enumArray(attributes),spellAttack:enumArray(['M','R','O']),affectsCreatureType:enumArray(creatures),weaponCategory:one(['simple','martial']),property,skill:skillValues(signed),save:attrValues(signed),proficiency:enumArray(attributes),primaryAbility:arr(obj({choose})),hd:exact({number:nonnegInt,faces:nonnegInt},['number','faces']),meta:obj({ritual:bool,technomagic:bool})};
// Formula AST: rebuild each node; reject arbitrary operations or variables.
function ast(x){
 if(!x||x.version!=='1.6.0'||!Array.isArray(x.nodes)||!x.nodes.length||x.nodes.length>96||!Array.isArray(x.variables)||x.variables.some(v=>v!=='summonSpellLevel')||new Set(x.variables).size!==x.variables.length)return bad;
 let depth=0;const used=new Set(),nodes=[];
 for(const n of x.nodes){if(!n||typeof n!=='object')return bad;const op=n.op;
 if(op==='const'){if(Object.keys(n).length!==2||num(n.value)===bad)return bad;nodes.push({op:'const',value:n.value});depth++;}
 else if(op==='var'){if(Object.keys(n).length!==2||n.name!=='summonSpellLevel')return bad;nodes.push({op:'var',name:'summonSpellLevel'});used.add(n.name);depth++;}
 else if(op==='dice'){if(Object.keys(n).length!==2||!Number.isInteger(n.sides)||n.sides<2||n.sides>1000||depth<1)return bad;nodes.push({op:'dice',sides:n.sides});}
 else if(['neg','floor','ceil'].includes(op)){if(Object.keys(n).length!==1||depth<1)return bad;nodes.push({op});}
 else if(['add','sub','mul','div'].includes(op)){if(Object.keys(n).length!==1||depth<2)return bad;nodes.push({op});depth--;}
 else return bad;}
 if(depth!==1||used.size!==x.variables.length||x.variables.some(v=>!used.has(v)))return bad;
 return {nodes,variables:[...used]};
}
const tags=new Set(['damage','dice','dc','hit','dmg1','dmg2','hp.formula','scalingLevelDice']);
const ftypes=new Set(Object.keys(spec));
const contexts=new Set(['dmg1','dmg2','hp.formula','scalingLevelDice']);
const rounded=x=>Math.round(x*1000)/1000;
function metric(field,value){
 if(field==='weight')return {unit:'kg',value:rounded(value*.45359237)};
 if(field==='speed'){if(typeof value==='number')return {unit:'m',value:rounded(value*.3)};const out={unit:'m'};for(const k of ['walk','fly','swim','climb','burrow'])if(Object.hasOwn(value,k))out[k]=rounded(value[k]*.3);return out;}
 if(field==='range'){if(value.unit==='feet')return {unit:'m',normal:rounded(value.normal*.3),long:rounded(value.long*.3)};const d=value.distance;if(d&&typeof d.amount==='number'){if(d.type==='feet')return {unit:'m',value:rounded(d.amount*.3)};if(d.type==='miles')return {unit:'km',value:rounded(d.amount*1.609344)};}}
 return null;
}
function edition(x){return x==='2024'||x==='one'?'2024':x==='2014'||x==='classic'?'2014':null;}
// Neutral IDs are assigned from stable ordered source identities, never copied to output.
function project(input){
 const {records,dependencies,semantic,engine,inspection,namespace}=input;
 if(!/^[a-f0-9]{16,64}$/.test(namespace)||!semantic?.report?.valid||!engine?.report?.valid)throw Error('Auditoria semântica ou mecânica não aprovada');
 const all=new Map(),audit={factsAccepted:0,factsOmitted:0,formulasAccepted:0,formulasOmitted:0,recordsOmitted:0,relationsAccepted:0,relationsOmitted:0,documentFragmentsOmitted:0,identity:[],omissions:[]};
 for(const [list,part] of [[records,'principal'],[dependencies,'dependencia']])for(const r of list){
 if(!r||typeof r.id!=='string'||all.has(r.id))continue;
 if(!categories.has(r.category)||(part==='principal'&&r.partition!=='entidade_candidata')){audit.recordsOmitted++;continue;}
 all.set(r.id,{source:r,part,facts:[],formulas:[],links:[]});}
 const ordered=[...all.keys()].sort();ordered.forEach((id,i)=>all.get(id).id=namespace+'-'+String(i+1).padStart(6,'0'));
 function omit(kind,e,reason){audit.omissions.push({kind,record:e?.evidence?.record||null,pointer:e?.evidence?.pointer||null,reason});}
 for(const f of semantic.facts||[]){const target=all.get(f.evidence?.record);
 if(!target||!ftypes.has(f.field)){audit.factsOmitted++;omit('fact',f,'campo_nao_modelado');continue;}
 let value=spec[f.field](f.value);if(value===bad){audit.factsOmitted++;omit('fact',f,'valor_ou_condicao_nao_modelada');continue;}
 // Only emit exact, validated structured fields. No source path or name in payload.
 const fact={field:f.field,value},m=metric(f.field,value);if(m)fact.metric=m;
 target.facts.push(fact);audit.factsAccepted++;}
 const groups=new Map();
 for(const c of engine.components||[]){const target=all.get(c.evidence?.record),formula=ast(c.ast);
 if(!target||!tags.has(c.tag)||formula===bad){audit.formulasOmitted++;omit('formula',c,'componente_nao_modelado');continue;}
 const standalone=contexts.has(c.tag);
 // A formula occurring in narrative is a fragment, not a complete attack or effect.
 const key=JSON.stringify([target.id,c.evidence.pointer]);if(!groups.has(key))groups.set(key,groups.size+1);
 target.formulas.push({kind:c.tag,scope:standalone?'campo_estruturado':'fragmento_sem_condicoes',group:groups.get(key),ast:formula});audit.formulasAccepted++;}
 for(const c of semantic.consultations||[])if(c.kind==='trecho_documental')audit.documentFragmentsOmitted++;
 const active=new Set([...all.entries()].filter(([,r])=>r.facts.length||r.formulas.length).map(([id])=>id));
 const seen=new Set();
 for(const link of [...(inspection?.relations||[]),...(inspection?.dependencyRelations||[])]){
 if(link.kind!=='progressao'||!['alvo_local_candidato','dependencia_materializada'].includes(link.status)||!Array.isArray(link.targets)||link.targets.length!==1||!active.has(link.record)||!active.has(link.targets[0])){audit.relationsOmitted++;continue;}
 const a=all.get(link.record),b=all.get(link.targets[0]),key=a.id+'|'+b.id;if(seen.has(key))continue;seen.add(key);a.links.push({kind:'progressao',target:b.id});audit.relationsAccepted++;}
 const rules=[];
 for(const [id,r] of [...all.entries()].sort(([a],[b])=>a<b?-1:a>b?1:0)){
 if(!active.has(id)){audit.recordsOmitted++;continue;}
 // Local audit contains the reversible correspondence. It is NOT exported.
 audit.identity.push({id:r.id,sourceRecord:id,source:r.source.data?.source||null,path:r.source.path||null,pointer:r.source.pointer||null});
 rules.push({id:r.id,category:r.source.category,partition:r.part,edition:edition(r.source.data?.edition),facts:r.facts,formulas:r.formulas,links:r.links});}
 if(!rules.length)throw Error('Nenhuma regra estruturada no subconjunto validado; exportação bloqueada');
 const packageData={version:V,scope:'mecanica_estruturada_parcial',bloquear_importacao:true,rules};
 // Strict single-file package by construction; never add source data, license text,
 // narrative, diagnostic artifacts or a localization view to this export.
 return {audit,packageData};
}
// Closed contextual vocabulary: unknown keys/values never pass through.
const mapa=pairs=>Object.freeze(Object.fromEntries(pairs.split('|').map(p=>{const i=p.indexOf(':');if(i<1)throw Error('Dicionario invalido');return [p.slice(0,i),p.slice(i+1)];})));
const A=mapa('str:forca|dex:destreza|con:constituicao|int:inteligencia|wis:sabedoria|cha:carisma');
const K=mapa('acrobatics:acrobacia|animal handling:lidar_com_animais|arcana:arcanismo|athletics:atletismo|deception:enganacao|history:historia|insight:intuicao|intimidation:intimidacao|investigation:investigacao|medicine:medicina|nature:natureza|perception:percepcao|performance:atuacao|persuasion:persuasao|religion:religiao|sleight of hand:prestidigitacao|stealth:furtividade|survival:sobrevivencia');
const D=mapa('acid:acido|bludgeoning:contundente|cold:frio|fire:fogo|force:energia|lightning:eletrico|necrotic:necrotico|piercing:perfurante|poison:veneno|psychic:psiquico|radiant:radiante|slashing:cortante|thunder:trovejante');
const C=mapa('blinded:cego|charmed:enfeiticado|deafened:surdo|exhaustion:exaustao|frightened:amedrontado|grappled:agarrado|incapacitated:incapacitado|invisible:invisivel|paralyzed:paralisado|petrified:petrificado|poisoned:envenenado|prone:caido|restrained:impedido|stunned:atordoado|unconscious:inconsciente');
const B=mapa('aberration:aberracao|beast:fera|celestial:celestial|construct:constructo|dragon:dragao|elemental:elemental|fey:fada|fiend:corruptor|giant:gigante|humanoid:humanoide|monstrosity:monstruosidade|ooze:limo|plant:planta|undead:morto_vivo');
const CAT=mapa('monster:criatura|spell:magia|item:item|baseitem:item_base|magicvariant:variante_magica|itemGroup:grupo_de_itens|class:classe|subclass:subclasse|classFeature:caracteristica_de_classe|subclassFeature:caracteristica_de_subclasse|feat:talento|optionalfeature:caracteristica_opcional|race:raca_ou_especie|subrace:subraca_ou_subespecie|raceFeature:caracteristica_de_raca_ou_especie|background:antecedente|backgroundFeature:caracteristica_de_antecedente|action:acao|condition:condicao|disease:doenca|status:estado|variantrule:regra_variante|table:tabela|tableGroup:grupo_de_tabelas|object:objeto|trap:armadilha|hazard:perigo|vehicle:veiculo|reward:recompensa|boon:dadiva|facility:instalacao|bastion:bastiao|skill:pericia|sense:sentido|itemProperty:propriedade_de_item|itemMastery:maestria_de_item');
const F=Object.freeze({...A,...mapa('level:nivel|passive:percepcao_passiva|weight:peso|value:valor|charges:cargas|uses:usos|recharge:recarga|repeatable:repetivel|ac:classe_de_armadura|hp:pontos_de_vida|speed:deslocamento|cr:nivel_de_desafio|range:alcance|time:tempo|duration:duracao|components:componentes|ability:atributos|prerequisite:pre_requisitos|size:tamanho|school:escola_de_magia|dmgType:tipo_de_dano|damageInflict:tipos_de_dano_infligidos|conditionInflict:condicoes_infligidas|conditionImmune:imunidades_a_condicoes|resist:resistencias|immune:imunidades|vulnerable:vulnerabilidades|savingThrow:salvaguardas|abilityCheck:testes_de_atributo|spellAttack:ataques_magicos|affectsCreatureType:tipos_de_criatura_afetados|weaponCategory:categoria_de_arma|property:propriedades|skill:pericias|save:bonus_de_salvaguarda|proficiency:proficiencias|primaryAbility:atributos_primarios|hd:dados_de_vida|meta:metadados_mecanicos')});
const KEYS=Object.freeze({...F,...K,...mapa('type:tipo|amount:quantidade|normal:normal|long:longo|unit:unidade|distance:distancia|number:numero|concentration:concentracao|ends:termina_por|upTo:ate|walk:caminhada|fly:voo|swim:natacao|climb:escalada|burrow:escavacao|canHover:pode_pairar|average:media|formula:formula|cost:custo|consume:consome|v:verbal|s:somatico|m:material|r:componente_tecnico_r|choose:escolher|from:entre|count:numero_de_escolhas|weighted:ponderado|weights:pesos|spellcasting:conjuracao|spellcasting2020:conjuracao_2020|spellcastingFeature:caracteristica_de_conjuracao|spellcastingPrepared:conjuracao_preparada|armor:armadura|weapon:arma|faces:faces|ritual:ritual|technomagic:tecnomagia')});
const E=Object.freeze({
 recharge:mapa('dawn:amanhecer|dusk:anoitecer|midnight:meia_noite|restShort:descanso_curto|restLong:descanso_longo|short:curto|long:longo'),
 size:mapa('T:minusculo|S:pequeno|M:medio|L:grande|H:enorme|G:imenso|V:variavel'),
 school:mapa('A:abjuracao|C:conjuracao|D:adivinhacao|E:encantamento|I:ilusao|N:necromancia|T:transmutacao|V:evocacao'),
 dmgType:mapa('A:acido|B:contundente|C:frio|F:fogo|O:energia|L:eletrico|N:necrotico|P:perfurante|I:veneno|Y:psiquico|R:radiante|S:cortante|T:trovejante'),
 spellAttack:mapa('M:corpo_a_corpo|R:a_distancia|O:outro'),
 property:mapa('A:municao|AF:municao_de_arma_de_fogo|BF:fogo_em_rajada|F:acuidade|H:pesada|L:leve|LD:recarga_de_disparo|R:alcance|RLD:recarregar|S:especial|T:arremesso|TH:propriedade_tecnica_th|V:versatil|2H:duas_maos'),
 weaponCategory:mapa('simple:simples|martial:marcial'),armor:mapa('light:leve|medium:media|heavy:pesada|shield:escudo'),weapon:mapa('simple:simples|martial:marcial'),
 type:mapa('self:pessoal|touch:toque|sight:visao|unlimited:ilimitado|plane:plano|feet:pes|miles:milhas|special:especial|point:ponto|line:linha|cone:cone|radius:raio|sphere:esfera|hemisphere:hemisferio|cylinder:cilindro|cube:cubo|instant:instantanea|timed:temporizada|permanent:permanente|round:rodada|minute:minuto|hour:hora|day:dia|week:semana|month:mes|year:ano'),
 unit:mapa('feet:pes|miles:milhas|m:m|km:km|kg:kg|action:acao|bonus:acao_bonus|reaction:reacao|round:rodada|minute:minuto|hour:hora|day:dia|special:especial'),
 ends:mapa('dispel:dissipacao|trigger:gatilho|discharge:descarga'),consume:mapa('optional:opcional'),from:A,savingThrow:A,abilityCheck:A,proficiency:A,damageInflict:D,resist:D,immune:D,vulnerable:D,conditionInflict:C,conditionImmune:C,affectsCreatureType:B
});
const TAG=mapa('damage:dano|dice:dados|dc:classe_de_dificuldade|hit:bonus_de_ataque|dmg1:dano_primario|dmg2:dano_secundario|hp.formula:formula_de_pontos_de_vida|scalingLevelDice:dados_por_nivel');
const OP=mapa('const:constante|var:variavel|dice:rolar_dados|neg:negar|floor:arredondar_para_baixo|ceil:arredondar_para_cima|add:somar|sub:subtrair|mul:multiplicar|div:dividir');
const VAR=mapa('summonSpellLevel:nivel_da_magia_de_invocacao');
function word(dict,key){if(!dict||!Object.hasOwn(dict,key))throw Error('Vocabulário técnico não mapeado: '+String(key).slice(0,80));return dict[key];}
function valuePT(x,key){
 if(x===null||typeof x==='boolean'||typeof x==='number'&&Number.isFinite(x))return x;
 if(Array.isArray(x))return x.map(v=>valuePT(v,key));
 if(typeof x==='string'){if(key==='formula'&&/^\d{1,4}d\d{1,4}(?:[+-]\d{1,6})?$/.test(x))return x;return word(E[key],x);}
 if(x&&typeof x==='object'){const out={};for(const [k,v] of Object.entries(x)){const dest=word(KEYS,k);if(Object.hasOwn(out,dest))throw Error('Colisão no dicionário técnico');out[dest]=valuePT(v,k);}return out;}
 throw Error('Valor mecânico inválido na localização');
}
function astPT(x){return {notacao:'posfixa',nos:x.nodes.map(n=>{const operacao=word(OP,n.op);if(n.op==='const')return {operacao,valor:n.value};if(n.op==='var')return {operacao,variavel:word(VAR,n.name)};if(n.op==='dice')return {operacao,faces:n.sides};return {operacao};}),variaveis:x.variables.map(v=>word(VAR,v))};}
function checkDictionary(){
 for(const [values,dict] of [[categories,CAT],[ftypes,F],[attributes,A],[skills,K],[damage,D],[conditions,C],[creatures,B],[tags,TAG]])for(const v of values)word(dict,v);
 for(const dict of [A,K,D,C,B,CAT,F,TAG,OP,VAR,...Object.values(E)])if(new Set(Object.values(dict)).size!==Object.keys(dict).length)throw Error('Dicionário não reversível');
}
checkDictionary();
function localizePackage(p){
 const ids=new Set(p.rules.map(r=>r.id));if(ids.size!==p.rules.length)throw Error('Identidades mecânicas duplicadas');
 const regras=p.rules.map(r=>{
 if(!/^[a-f0-9]{16,64}-\d{6,}$/.test(r.id))throw Error('Identidade mecânica inválida');
 return {id:r.id,categoria:word(CAT,r.category),particao:word({principal:'principal',dependencia:'dependencia'},r.partition),edicao:r.edition===null?null:Number(r.edition),
 fatos:r.facts.map(f=>{const campo=word(F,f.field),valor=valuePT(f.value,f.field);
 if(!f.metric)return {campo,valor};
 return {campo,valor_base:valor,unidade_base:f.field==='weight'?'libras':f.field==='speed'?'pes':f.value?.unit==='feet'||f.value?.distance?.type==='feet'?'pes':'milhas',metrico:valuePT(f.metric,'metric')};}),
 formulas:r.formulas.map(f=>({tipo:word(TAG,f.kind),escopo:word({campo_estruturado:'campo_estruturado',fragmento_sem_condicoes:'fragmento_sem_condicoes'},f.scope),grupo:f.group,expressao:astPT(f.ast)})),
 relacoes:r.links.map(l=>{if(!ids.has(l.target)||l.kind!=='progressao')throw Error('Relação mecânica inválida');return {tipo:'progressao',alvo:l.target};})};
 });
 return {versao:V,idioma:'pt-BR',sistema_de_medidas:'metrico',escopo:'mecanica_estruturada_parcial',bloquear_importacao:true,regras};
}
function build(input){const {audit,packageData:neutral}=project(input),packageData=localizePackage(neutral);
 if(packageData.regras.length!==neutral.rules.length||packageData.regras.reduce((n,r)=>n+r.fatos.length,0)!==audit.factsAccepted||packageData.regras.reduce((n,r)=>n+r.formulas.length,0)!==audit.formulasAccepted||packageData.regras.reduce((n,r)=>n+r.relacoes.length,0)!==audit.relationsAccepted)throw Error('Localização alterou a cobertura mecânica');
 return {files:[['regras.json',JSON.stringify(packageData,null,2)+'\n']],audit,packageData};
}
root.RPGMechanicalExport=Object.freeze({version:V,build});
})(globalThis);
