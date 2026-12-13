/** Diagnóstico de compatibilidade RC4 → contrato candidato, exclusivamente leitura.
 * Não produz snapshots, registros, autorização, persistência ou transformação de livro.
 * A presença de metadados legados nunca homologa a fonte.
 */
import {readFileSync} from 'node:fs';
const schema = JSON.parse(readFileSync(new URL('./contrato.schema.json',import.meta.url),'utf8'));
export const FONTES_RC4=Object.freeze(['XPHB','XDMG','XMM','XGE','TCE','MTF']);
const igual=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const requireOk=(cond,reason)=>{if(!cond)throw Error(reason)};
const scopeKeys=['adapter','system','edition','publication'];
function validarDiagnostico(code,diag){
 requireOk(FONTES_RC4.includes(code) && diag && typeof diag==='object' && !Array.isArray(diag),'codigo_ou_diagnostico_invalido');
 const s=diag.scope;
 requireOk(s && Object.keys(s).length===scopeKeys.length && scopeKeys.every(k=>Object.hasOwn(s,k)) &&
    s.publication===code && s.adapter==='dnd5e-5etools' && s.system==='dnd5e' &&
    (s.edition==='5e-2024-revisada'||s.edition==='nao_confirmada'),'escopo_rc4_inesperado');
 requireOk(diag.version==='2.0.0-rc.4' && diag.planStatus==='bloqueado' &&
    diag.snapshotInput==='ausente' && diag.releaseIntegrity==='divergente' &&
    diag.official===false && diag.certification==='pendente_auditoria_externa' &&
    diag.bloquear_importacao===true && diag.projection===false && diag.reversal===false,
    'estado_rc4_nao_conservador');
 requireOk(Array.isArray(diag.errors) && diag.errors.length>0 &&
    diag.errors.every(x=>typeof x==='string'&&x.length>0),'erros_rc4_ausentes');
 requireOk(diag.operations && Object.keys(diag.operations).length===5 &&
    ['criar','inalterado','nova_revisao','conflito'].every(k=>diag.operations[k]===0) &&
    Number.isInteger(diag.operations.bloqueado) && diag.operations.bloqueado>0,
    'operacoes_rc4_nao_bloqueadas');
 return s;
}
function validarContratoLegado(code,scope,contract){
 if(contract==null)return 'ausente';
 requireOk(contract && typeof contract==='object' && !Array.isArray(contract) &&
   contract.version==='1.9.0' && contract.mode==='simulacao_local' &&
   contract.official===false && contract.bloquear_importacao===true &&
   typeof contract.id==='string' && contract.id.length>0 &&
   Array.isArray(contract.allowedKinds) &&
   igual(contract.allowedKinds,['registro_consultivo','componente_isolado']) &&
   igual(contract.scope,scope) && contract.scope.publication===code,
   'contrato_legado_fora_do_escopo');
 return 'exato_mas_somente_simulacao';
}
function contratoNativoContinuaCandidato(){
 const fonte=schema.$defs?.fonte;
 requireOk(schema.properties?.homologado?.const===false &&
   schema.properties?.bloquear_importacao?.const===true &&
   schema.properties?.modo?.enum?.includes('diagnostico_livros') &&
   fonte?.required?.includes('paginas_pdf') &&
   fonte?.required?.includes('sha256') &&
   fonte?.required?.includes('edicoes') &&
   fonte?.properties?.origem?.enum?.includes('livro_fornecido') &&
   fonte?.properties?.direitos?.const==='pendente_revisao',
   'schema_nativo_alterado_ou_sem_bloqueios');
}
export function avaliarPonteRC4(codigo, diagnostico, contratoLocal=null){
 contratoNativoContinuaCandidato();
 const scope=validarDiagnostico(codigo,diagnostico);
 const contrato=validarContratoLegado(codigo,scope,contratoLocal);
 const pendencias=[
   'snapshot_rc4_de_entrada_ausente',
   'integridade_de_release_divergente',
   'revisao_1_9_bloqueada',
   contrato==='ausente'?'contrato_local_exato_ausente':'contrato_local_legado_nao_e_contrato_nativo',
   'documento_pdf_e_paginas_exigidos_pelo_contrato_nativo_sem_comprovacao',
   'mapa_semantico_entre_escopo_legado_e_edicao_nativa_nao_homologado'
 ];
 if(scope.edition==='nao_confirmada')pendencias.push('edicao_legada_nao_confirmada');
 return Object.freeze({
   formato:'hub-ponte-rc4-contrato-leitura/1.0',
   codigo,contratoLocal:contrato,edicaoLegadaConfirmada:scope.edition!=='nao_confirmada',
   snapshotOriginalValidado:false,homologacaoNativa:false,importacaoAutorizada:false,
   execucaoMecanicaAutorizada:false,publicacaoAutorizada:false,pendencias
 });
}
export function avaliarLoteRC4(diagnosticos,contratosLocais={}){
 requireOk(Array.isArray(diagnosticos)&&diagnosticos.length===FONTES_RC4.length,'seis_diagnosticos_obrigatorios');
 requireOk(contratosLocais && typeof contratosLocais==='object' && !Array.isArray(contratosLocais) &&
   Object.keys(contratosLocais).every(k=>FONTES_RC4.includes(k)), 'contratos_de_fonte_nao_admitida');
 const codes=diagnosticos.map(d=>d?.scope?.publication);
 requireOk(new Set(codes).size===FONTES_RC4.length && FONTES_RC4.every(x=>codes.includes(x)),
  'fontes_rc4_ausentes_duplicadas_ou_desconhecidas');
 const sources=FONTES_RC4.map(c=>avaliarPonteRC4(c,diagnosticos.find(x=>x.scope.publication===c),contratosLocais[c]));
 return Object.freeze({formato:'hub-ponte-rc4-contrato-lote/1.0',total:sources.length,
   contratosLegadosExatos:sources.filter(x=>x.contratoLocal!=='ausente').length,
   snapshotsAusentes:sources.length,edicoesNaoConfirmadas:sources.filter(x=>!x.edicaoLegadaConfirmada).length,
   fontesNativasHomologadas:0,importacaoAutorizada:false,publicacaoAutorizada:false,
   fontes:sources});
}
