import {validate} from './validar.mjs';
// Isolated in-memory reference; membership resolver must be server-owned.
export function createStore(resolveRole){
 const states=new Map();
 function auth(uid,campaign,write){const role=resolveRole(uid,campaign);if(!(role==='Mestre'||(!write&&role==='Jogador')))throw Error('forbidden');}
 function state(c){return states.get(c)??{revision:0,value:null,history:[]};}
 function change(uid,c,expected,value){auth(uid,c,true);const s=state(c);if(s.revision!==expected)throw Error('conflict');if(value!==null)validate(value);const next={revision:s.revision+1,value:structuredClone(value),history:[...s.history,{revision:s.revision,value:s.value}]};states.set(c,next);return next.revision;}
 return {read(uid,c){auth(uid,c,false);const {revision,value}=state(c);return structuredClone({revision,value});},write(uid,c,expected,value){if(value===null)throw Error('invalid candidate');return change(uid,c,expected,value);},rollback(uid,c,expected,target){auth(uid,c,true);const s=state(c);if(s.revision!==expected)throw Error('conflict');const old=s.history.find(x=>x.revision===target);if(!old)throw Error('unknown revision');return change(uid,c,expected,old.value);}};
}
