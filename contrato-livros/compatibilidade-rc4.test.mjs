import test from 'node:test';
import assert from 'node:assert/strict';
import {avaliarPonteRC4,avaliarLoteRC4,FONTES_RC4} from './compatibilidade-rc4.mjs';
const clone=x=>structuredClone(x);
const sint=code=>({
 version:'2.0.0-rc.4',
 scope:{adapter:'dnd5e-5etools',system:'dnd5e',
  edition:['XPHB','XDMG','XMM'].includes(code)?'5e-2024-revisada':'nao_confirmada',
  publication:code},
 planStatus:'bloqueado',snapshotInput:'ausente',releaseIntegrity:'divergente',
 certification:'pendente_auditoria_externa',official:false,bloquear_importacao:true,
 projection:false,reversal:false,
 errors:['Revisão 1.9 bloqueada'],
 operations:{criar:0,inalterado:0,nova_revisao:0,conflito:0,bloqueado:1}
});
const legado=s=>({
 id:'local-xphb-1.9.0',version:'1.9.0',scope:clone(s.scope),
 official:false,mode:'simulacao_local',
 allowedKinds:['registro_consultivo','componente_isolado'],bloquear_importacao:true
});
test('Seis fontes e contrato local exato ainda nao autorizam qualquer operacao',()=>{
 const ds=FONTES_RC4.map(sint);
 const p=avaliarLoteRC4(ds,{XPHB:legado(ds[0])});
 assert.equal(p.total,6);
 assert.equal(p.contratosLegadosExatos,1);
 assert.equal(p.snapshotsAusentes,6);
 assert.equal(p.edicoesNaoConfirmadas,3);
 assert.equal(p.fontesNativasHomologadas,0);
 for(const row of p.fontes){
   assert.equal(row.homologacaoNativa,false);
   assert.equal(row.snapshotOriginalValidado,false);
   assert.equal(row.importacaoAutorizada,false);
   assert.equal(row.execucaoMecanicaAutorizada,false);
   assert.equal(row.publicacaoAutorizada,false);
   assert.ok(row.pendencias.includes('documento_pdf_e_paginas_exigidos_pelo_contrato_nativo_sem_comprovacao'));
 }
});
test('Contrato local exato no XPHB nao constitui snapshot nem homologacao',()=>{
 const d=sint('XPHB');
 const result=avaliarPonteRC4('XPHB',d,legado(d));
 assert.equal(result.contratoLocal,'exato_mas_somente_simulacao');
 assert.ok(result.pendencias.includes('contrato_local_legado_nao_e_contrato_nativo'));
});
test('Edicao legada revisada nao vira 2024 normativa por inferencia',()=>{
 const r=avaliarPonteRC4('XDMG',sint('XDMG'));
 assert.equal(r.edicaoLegadaConfirmada,true);
 assert.ok(r.pendencias.includes('mapa_semantico_entre_escopo_legado_e_edicao_nativa_nao_homologado'));
});
test('Escopo nao confirmado bloqueia explicitamente',()=>{
 const r=avaliarPonteRC4('XGE',sint('XGE'));
 assert.equal(r.edicaoLegadaConfirmada,false);
 assert.ok(r.pendencias.includes('edicao_legada_nao_confirmada'));
});
test('Snapshot ou release aparentemente validos nao sao aceitos por atalho',()=>{
 const valid=sint('XPHB');
 for(const [field,value] of [['snapshotInput','valido'],['releaseIntegrity','conferida'],
     ['planStatus','simulado'],['projection',true],['reversal',true],
     ['official',true],['bloquear_importacao',false]]){
   const altered=clone(valid);altered[field]=value;
   assert.throws(()=>avaliarPonteRC4('XPHB',altered),/estado_rc4_nao_conservador/,field);
 }
});
test('Operacoes de revisao ou gravacao imprevistas sao rejeitadas',()=>{
 const d=sint('XPHB');d.operations.criar=1;
 assert.throws(()=>avaliarPonteRC4('XPHB',d),/operacoes_rc4_nao_bloqueadas/);
});
test('Contrato local divergente jamais é tratado como valido',()=>{
 const d=sint('XPHB'),contract=legado(d);
 contract.scope.publication='XDMG';
 assert.throws(()=>avaliarPonteRC4('XPHB',d,contract),/contrato_legado_fora_do_escopo/);
});
test('Codigo, fonte, edicao e duplicacoes incorretos sao recusados',()=>{
 const data=FONTES_RC4.map(sint);
 assert.throws(()=>avaliarPonteRC4('OUTRO',data[0]),/codigo_ou_diagnostico_invalido/);
 assert.throws(()=>avaliarPonteRC4('XGE',data[0]),/escopo_rc4_inesperado/);
 assert.throws(()=>avaliarLoteRC4([...data.slice(0,5),data[0]]),/fontes_rc4_ausentes_duplicadas_ou_desconhecidas/);
 assert.throws(()=>avaliarLoteRC4(data.slice(0,5)),/seis_diagnosticos_obrigatorios/);
 assert.throws(()=>avaliarLoteRC4(data,{OTHER:legado(data[0])}),/contratos_de_fonte_nao_admitida/);
});
test('Relatorio somente em contagens nao contem nomes de livros ou texto editorial',()=>{
 const d=sint('MTF');const r=avaliarPonteRC4('MTF',d);
 assert.equal(r.codigo,'MTF');
 assert.equal(JSON.stringify(r).includes('Revisão 1.9 bloqueada'),false);
 assert.equal(r.pendencias.length,7);
});
