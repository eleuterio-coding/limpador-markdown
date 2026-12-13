import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {validate} from './validar.mjs';
const hash=x=>createHash('sha256').update(JSON.stringify(x)).digest('hex');
function fixture(){const z='a'.repeat(64),o='b'.repeat(64),l='c'.repeat(64),p='data/synthetic.json',q='/items/0';return {format:'hub-json-consultive-snapshot/0.1',source:'XPHB',zip_sha256:z,edition_declared:'nao_confirmada',records:[{id:hash(['XPHB',p,q]),revision:hash([z,o,l]),historical_path:p,historical_pointer:q,original_line:1,localized_line:1,original_sha256:o,localized_sha256:l,relations_status:'unresolved'}],rc4_recovered:false,normative_admission:false,import_allowed:false,mechanical_execution:false,publication_allowed:false};}
test('synthetic candidate',()=>assert.deepEqual(validate(fixture()),{count:1,admission:false}));
for(const [name,mutate] of Object.entries({flag:s=>s.import_allowed=true,revision:s=>s.records[0].revision='0'.repeat(64),pointer:s=>s.records[0].historical_pointer='/~2',duplicate:s=>s.records.push(s.records[0]),extra:s=>s.payload='x',line:s=>s.records[0].original_line=0,edition:s=>s.edition_declared='unknown',traversal:s=>s.records[0].historical_path='data/../x'}))test(name,()=>{const s=fixture();mutate(s);assert.throws(()=>validate(s));});
