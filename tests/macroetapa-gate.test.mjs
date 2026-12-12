import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {avaliarMacroetapa, IDS_O9, FRENTES} from '../macroetapa-gate.mjs';
const json = p => JSON.parse(readFileSync(new URL(p,import.meta.url),'utf8'));
const base={
 politica:json('../SOURCE-POLICY.json'),
 plano:json('../PLANO-PUBLICACAO.json'),
 taxonomia:json('../contrato-livros/taxonomia.json'),
 auditoria:json('../etapa19-7-19-9-auditoria-159-checkpoint.json'),
 prontidao:json('../prontidao-livros-checkpoint.json')
};
const copy=()=>structuredClone(base);
test('As 11 frentes possuem identidade unica, nenhum gate importa ou publica',()=>{
 const result=avaliarMacroetapa(base);
 assert.equal(result.totalFrentes,11);
 assert.equal(new Set(FRENTES.map(x=>x[0])).size,11);
 assert.equal(result.estruturaVersionadaCoerente,true,result.bloqueios.join(','));
 assert.equal(result.registrosAuditados,159);
 assert.equal(result.importacaoAutorizada,false);
 assert.equal(result.deployAutorizado,false);
 assert.equal(result.decisaoO8,'nao_aprovada');
 assert.equal(result.publicacaoO9,'nao_autorizada');
});
test('O9 tem nove requisitos ainda pendentes, nenhuma evidencia inventada',()=>{
 assert.deepEqual(base.plano.requisitos.map(x=>x.id),IDS_O9);
 assert.equal(avaliarMacroetapa(base).requisitosO9Pendentes,9);
 assert.ok(base.plano.requisitos.every(x=>x.estado==='pendente' && !x.evidencias.length));
});
test('Protecoes de fontes nao podem ser liberadas silenciosamente',()=>{
 for(const key of ['allowExternalDownloads','allowPublicBookPayload','importAllowed','homologated','productionAdapter']){
  const x=copy();x.politica[key]=true;
  assert.ok(avaliarMacroetapa(x).bloqueios.includes('politica_inalterada_e_bloqueios_de_producao'),key);
 }
});
test('Auditoria preserva 47 auxiliares, 44 refinamentos e 6 propostas anteriores',()=>{
 for(const [key,val] of [['definicoes_auxiliares_preservadas',0],['refinamentos_preexistentes_19_6',0],['propostas_M16_de_reimpressao_anteriores',0]]){
  const x=copy();x.auditoria.base[key]=val;
  assert.ok(avaliarMacroetapa(x).bloqueios.includes('particao_4403_4191_47_165_e_159'),key);
 }
});
test('Qualquer divergencia na particao 119 + 40 e recusada',()=>{
 for(const [key,val] of [['tesouros_valorados',101],['municoes',12],['explosivos',5],['promocao_modular_nesta_etapa',1]]){
  const x=copy();x.auditoria.auditoria_reconciliada[key]=val;
  assert.ok(avaliarMacroetapa(x).bloqueios.includes('particao_4403_4191_47_165_e_159'),key);
 }
 const x=copy();x.auditoria.auditoria_reconciliada.outros_40.recompensas_sobrenaturais=18;
 assert.ok(avaliarMacroetapa(x).bloqueios.includes('particao_4403_4191_47_165_e_159'));
});
test('Nao aceita declaracao falsa de preflight, RC4 ou operacao em producao',()=>{
 let x=copy();x.auditoria.evidencias.conferencia_com_preflight_historico_19_2='confirmado';
 assert.ok(avaliarMacroetapa(x).bloqueios.includes('preflight19_2_nao_pode_ser_assumido'));
 x=copy();x.auditoria.controles.rc4_bloqueado=false;
 assert.ok(avaliarMacroetapa(x).bloqueios.includes('controles_rc4_e_privacidade'));
 x=copy();x.plano.operacoes_realizadas.deploy=true;
 assert.ok(avaliarMacroetapa(x).bloqueios.includes('nenhuma_operacao_de_producao_autorizada'));
});
test('Nao aprova O8/O9 por texto ou mudanca artificial de estado',()=>{
 let x=copy();x.plano.requisitos[0].estado='aprovado';x.plano.requisitos[0].evidencias=['inventado'];
 assert.ok(avaliarMacroetapa(x).bloqueios.includes('O9_deve_permanecer_pendente'));
 x=copy();x.plano.aprovacao_expressa_do_responsavel=true;
 assert.ok(avaliarMacroetapa(x).bloqueios.includes('O9_deve_permanecer_pendente'));
});
test('Taxonomia candidata tem exatamente 25 identificadores distintos',()=>{
 const x=copy();x.taxonomia.modulos[10].id='M10';
 assert.ok(avaliarMacroetapa(x).bloqueios.includes('taxonomia_25_modulos_preservada'));
});
test('Sem backend real homologado os gates P0 e P1 permanecem abertos',()=>{
 let x=copy();x.prontidao.gates[0].estado='aprovado';
 assert.ok(avaliarMacroetapa(x).bloqueios.includes('gates_P0_P1_nao_homologados'));
 x=copy();x.prontidao.homologado=true;
 assert.ok(avaliarMacroetapa(x).bloqueios.includes('gates_P0_P1_nao_homologados'));
});
