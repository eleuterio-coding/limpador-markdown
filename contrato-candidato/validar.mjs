import {createHash} from 'node:crypto';
const hash=x=>createHash('sha256').update(JSON.stringify(x)).digest('hex');
const hex=x=>typeof x==='string'&&/^[a-f0-9]{64}$/.test(x);
const keys=(x,k)=>x&&typeof x==='object'&&!Array.isArray(x)&&Object.keys(x).sort().join('|')===k.split(' ').sort().join('|');
const check=x=>{if(!x)throw new Error('invalid candidate');};
export function validate(s){
 check(keys(s,'format source zip_sha256 edition_declared records rc4_recovered normative_admission import_allowed mechanical_execution publication_allowed'));
 check(s.format==='hub-json-consultive-snapshot/0.1'&&['XPHB','XDMG','XMM','XGE','TCE','MTF'].includes(s.source)&&hex(s.zip_sha256));
 check(['5e-2024-revisada','nao_confirmada'].includes(s.edition_declared));
 for(const k of ['rc4_recovered','normative_admission','import_allowed','mechanical_execution','publication_allowed'])check(s[k]===false);
 check(Array.isArray(s.records)&&s.records.length>0);
 const ids=new Set(),a=new Set(),b=new Set();
 for(const r of s.records){
 check(keys(r,'id revision historical_path historical_pointer original_line original_sha256 localized_line localized_sha256 relations_status'));
 check(typeof r.historical_path==='string'&&r.historical_path.startsWith('data/')&&!r.historical_path.split('/').includes('..')&&!r.historical_path.includes('\\'));
 check(typeof r.historical_pointer==='string'&&r.historical_pointer.startsWith('/')&&!/~(?![01])/.test(r.historical_pointer));
 check(hex(r.original_sha256)&&hex(r.localized_sha256)&&r.id===hash([s.source,r.historical_path,r.historical_pointer])&&r.revision===hash([s.zip_sha256,r.original_sha256,r.localized_sha256]));
 check(r.relations_status==='unresolved'&&!ids.has(r.id));ids.add(r.id);
 for(const [n,set] of [[r.original_line,a],[r.localized_line,b]]){check(Number.isSafeInteger(n)&&n>0&&!set.has(n));set.add(n);}
 }
 return {count:ids.size,admission:false};
}
