import test from 'node:test';
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {verificarCaminhosPublicos} from '../public-asset-guard.mjs';

test('Nenhum pacote ZIP, PDF ou inventario privado pode ir ao Git',()=>{
 for(const name of ['XPHB-privado.zip','docs/XDMG.pdf','data/entidades-candidatas.jsonl',
       'assets/MTF-conteudo.json','dados/auxiliares.jsonl','data/registros.jsonl']){
  assert.equal(verificarCaminhosPublicos([name]).aprovado,false,name);
 }
});
test('Contratos, codigo e teste sem payload sao permitidos',()=>{
 assert.equal(verificarCaminhosPublicos(['SOURCE-POLICY.json','PLANO-PUBLICACAO.json',
 'contrato-livros/taxonomia.json','tests/macroetapa-gate.test.mjs']).aprovado,true);
});
test('Caminhos travessia ou malformados falham fechado',()=>{
 for(const path of ['../source.zip','/tmp/arquivo.json','docs\\registros.jsonl','foo//bar','a/./b']){
  assert.equal(verificarCaminhosPublicos([path]).aprovado,false,path);
 }
});
test('Inventario versionado real nao contem pacotes/documentos de livros',()=>{
 const raw=execFileSync('git',['ls-files','-z'],{encoding:'utf8'});
 const caminhos=raw.split('\0').filter(Boolean);
 assert.ok(caminhos.length>25,'checkout Git necessario');
 const resultado=verificarCaminhosPublicos(caminhos);
 assert.equal(resultado.aprovado,true,resultado.caminhosProibidos.slice(0,10).join(','));
});
