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
assert.equal(detector.modules.length,25);
assert.equal(new Set(detector.modules).size,25);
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
['rules.json','Regras'],
['regras.json','Regras'],
['general-rules_2024.json','Regras'],
['house-rules.json','Regras da Casa'],
['homebrew-rules.json','Regras da Casa'],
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

class FakeElement {
 constructor(){this.value='';this.children=[];this.textContent='';this.size=0;this.style={};}
 append(...children){this.children.push(...children);}
 replaceChildren(){this.children=[];}
 setAttribute(){}
}
const elements=new Map();
const fakeDocument={
 getElementById(id){if(!elements.has(id))elements.set(id,new FakeElement());return elements.get(id);},
 createElement(){return new FakeElement();}
};
const browser=vm.createContext({document:fakeDocument,console});
vm.runInContext(source,browser,{filename:'module-detector.js'});
vm.runInContext(inline[1],browser,{filename:'modulos.html'});
vm.runInContext("addFiles([{name:'spells.json',size:1},{name:'racial-feats.json',size:2},{name:'spells-and-weapons.json',size:3},{name:'unknown.json',size:4}])",browser);
const queued=JSON.parse(vm.runInContext('JSON.stringify(queue.map(entry=>({name:entry.file.name,module:entry.module,status:entry.detection.status})))',browser));
assert.equal(queued.length,4);
assert.equal(queued[0].module,'Magias');
assert.equal(queued[1].module,'Talentos Raciais');
assert.equal(queued[2].status,'ambiguous');
assert.equal(queued[2].module,'');
assert.equal(queued[3].status,'unknown');
assert.equal(queued[3].module,'');
assert.match(elements.get('queueCount').textContent,/4 arquivo/);
console.log('OK: '+cases.length+' casos positivos, 3 desconhecidos, 3 ambíguos, integridade da interface.');
