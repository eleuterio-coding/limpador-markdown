/* Testes do reconhecimento de módulos. Executar: node tests/module-detector.test.cjs */
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const root=path.join(__dirname,'..');
const source=fs.readFileSync(path.join(root,'module-detector.js'),'utf8');
const context={};
vm.runInNewContext(source,context,{filename:'module-detector.js'});
const detector=context.RPGModuleDetector;
assert.ok(detector,'Detector ausente');
assert.equal(detector.modules.length,24);
assert.equal(new Set(detector.modules).size,24);
const cases=[
['spells.json','Magias'],
['PHB_2024-spells.JSONL','Magias'],
['MagicItems.json','Itens Mágicos'],
['itens_mágicos_2024.json','Itens Mágicos'],
['racial-feats.json','Talentos Raciais'],
['feats-raciais.json','Talentos Raciais'],
['TalentosRaciais.json','Talentos Raciais'],
['weapon-masteries.json','Maestrias de Arma'],
['armas_maestrias.json','Maestrias de Arma'],
['armaduras_e_escudos.json','Armaduras e Escudos'],
['shields.json','Armaduras e Escudos'],
['weapons.json','Armas'],
['house-rules.json','Regras da Casa'],
['regras-da-casa.json','Regras da Casa'],
['bênçãos.json','Bênçãos'],
['maldicoes.json','Maldições'],
['encantos.JSON','Encantos'],
['sidekicks.json','Ajudantes'],
['poisons.json','Venenos'],
['vehicles.json','Montarias e Veículos'],
['mounts-and-vehicles.json','Montarias e Veículos'],
['subclasses.json','Subclasses'],
['races.json','Raças'],
['backgrounds.json','Antecedentes'],
['trinkets.json','Bugigangas'],
['classes.json','Classes'],
['expenses.json','Comércio e Despesas'],
['adventuring-equipment.json','Equipamentos de Aventura'],
['tools.json','Ferramentas'],
['languages.json','Idiomas'],
['monsters.json','Monstros'],
['feats.json','Talentos'],
['bestiary_2024.json','Monstros']
];
for(const module of detector.modules)cases.push([module+'.json',module]);
for(const [filename,expected] of cases){
 const got=detector.detect(filename);
 assert.equal(got.status,'detected',filename);
 assert.equal(got.module,expected,filename);
}
for(const filename of ['spellbook.json','unknown.json','dataset_2024.json']){
 const got=detector.detect(filename);
 assert.equal(got.module,null,filename);
 assert.equal(got.status,'unknown',filename);
}
for(const filename of ['my-feats-and-spells.json','vehicle-weapon.json','magicitems-feats.json']){
 const got=detector.detect(filename);
 assert.equal(got.module,null,filename);
 assert.equal(got.status,'ambiguous',filename);
 assert.ok(got.candidates.length>1,filename);
}
const html=fs.readFileSync(path.join(root,'modulos.html'),'utf8');
assert.match(html,/module-detector[.]js/,'Detector deve ser carregado na página');
assert.match(html,/RPGModuleDetector[.]detect\(file[.]name\)/,'A seleção deve invocar o detector');
assert.match(html,/withoutModule[.]length/,'É obrigatório impedir exportação com módulo indefinido');
const inline=html.match(/<script>\s*([\s\S]*?)<\/script>/);
assert.ok(inline,'Script da página ausente');
new Function(inline[1]); // Verifica erros de sintaxe do script integrado.
console.log('OK: '+cases.length+' casos positivos, 3 desconhecidos, 3 ambíguos, integridade da interface.');
