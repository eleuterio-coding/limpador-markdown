import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {validate} from './validar.mjs';
import {createStore} from './store.mjs';
import {readFileSync} from 'node:fs';
const hash=x=>createHash('sha256').update(JSON.stringify(x)).digest('hex');
function fixture(){const z='a'.repeat(64),o='b'.repeat(64),l='c'.repeat(64),p='data/synthetic.json',q='/items/0';return {format:'hub-json-consultive-snapshot/0.1',source:'XPHB',zip_sha256:z,edition_declared:'nao_confirmada',records:[{id:hash(['XPHB',p,q]),revision:hash([z,o,l]),historical_path:p,historical_pointer:q,original_line:1,localized_line:1,original_sha256:o,localized_sha256:l,relations_status:'unresolved'}],rc4_recovered:false,normative_admission:false,import_allowed:false,mechanical_execution:false,publication_allowed:false};}
test('synthetic candidate',()=>assert.deepEqual(validate(fixture()),{count:1,admission:false}));
for(const [name,mutate] of Object.entries({flag:s=>s.import_allowed=true,revision:s=>s.records[0].revision='0'.repeat(64),pointer:s=>s.records[0].historical_pointer='/~2',duplicate:s=>s.records.push(s.records[0]),extra:s=>s.payload='x',line:s=>s.records[0].original_line=0,edition:s=>s.edition_declared='unknown',traversal:s=>s.records[0].historical_path='data/../x'}))test(name,()=>{const s=fixture();mutate(s);assert.throws(()=>validate(s));});

const schema=JSON.parse(readFileSync(new URL('./snapshot.schema.json',import.meta.url)));
const fields=schema.properties.records.items.properties;
test('schema and validator agree on historical_path',()=>{
 const re=new RegExp(fields.historical_path.pattern,'u');
 for(const p of ['data/a.json','data/a..b','data/..a','data/a/..b','data/../x','data/a/../x','data/..','data/a\n/../x','data/a\\b','data/a\n\\b','other/a']){
  const s=fixture(),r=s.records[0];r.historical_path=p;r.id=hash(['XPHB',p,r.historical_pointer]);
  let ok=true;try{validate(s);}catch{ok=false;}
  assert.equal(re.test(p),ok,JSON.stringify(p));
 }
});
test('schema bounds every sha256 to 64 characters',()=>{
 for(const f of [schema.properties.zip_sha256,fields.id,fields.revision,fields.original_sha256,fields.localized_sha256])assert.equal(f.maxLength,64);
});
const roles={dm:'Mestre',player:'Jogador'};
const store=()=>createStore((uid,campaign)=>campaign==='A'?roles[uid]:undefined);
test('store: stale write and stale rollback are rejected without changing state',()=>{
 const s=store();s.write('dm','A',0,fixture());
 assert.throws(()=>s.write('dm','A',0,fixture()),/conflict/);
 assert.throws(()=>s.rollback('dm','A',0,0),/conflict/);
 assert.equal(s.read('dm','A').revision,1);
});
test('store: player is read-only and other campaigns are denied',()=>{
 const s=store();s.write('dm','A',0,fixture());
 assert.equal(s.read('player','A').revision,1);
 assert.throws(()=>s.write('player','A',1,fixture()),/forbidden/);
 assert.throws(()=>s.rollback('player','A',1,0),/forbidden/);
 assert.throws(()=>s.read('dm','B'),/forbidden/);
 assert.throws(()=>s.read('stranger','A'),/forbidden/);
});
test('store: invalid write is atomic and rollback restores the exact earlier value',()=>{
 const s=store(),first=fixture();s.write('dm','A',0,first);
 assert.throws(()=>s.write('dm','A',1,{...fixture(),import_allowed:true}),/invalid candidate/);
 const second={...fixture(),edition_declared:'5e-2024-revisada'};s.write('dm','A',1,second);
 assert.throws(()=>s.rollback('dm','A',2,9),/unknown revision/);
 assert.equal(s.rollback('dm','A',2,1),3);
 assert.deepEqual(s.read('dm','A'),{revision:3,value:first});
});
test('store: caller mutations do not reach stored state',()=>{
 const s=store(),v=fixture();s.write('dm','A',0,v);v.source='MTF';s.read('dm','A').value.source='TCE';
 assert.equal(s.read('dm','A').value.source,'XPHB');
});
