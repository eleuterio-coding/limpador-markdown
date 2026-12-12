/** Verificacao de NOMES de arquivos rastreados (nao substitui auditoria de conteudo). */
const RAW_NAMES = new Set(['entidades-candidatas.jsonl','registros.jsonl','registros-nativos.jsonl','auxiliares.jsonl','preflight19-2-resultado.json']);
const BOOK_PREFIX=/^(XPHB|XDMG|XMM|XGE|TCE|MTF)(?:[-_.]|$)/i;
export function verificarCaminhosPublicos(caminhos){
 if(!Array.isArray(caminhos))throw new TypeError('Lista de caminhos exigida');
 const proibidos=[];
 for(const p of caminhos){
  if(typeof p!=='string'||!p||p.includes('\\')||p.startsWith('/')||p.split('/').some(x=>['.','..',''].includes(x))){
   proibidos.push('caminho_invalido');continue;
  }
  const name=p.split('/').at(-1);
  if(RAW_NAMES.has(name.toLowerCase()) || /\.(zip|pdf|epub|jsonl|sqlite|db)$/i.test(name) ||
    (BOOK_PREFIX.test(name) && /\.(json|txt|md|html)$/i.test(name)))proibidos.push(p);
 }
 return {formato:'hub-public-assets-name-guard/1.0',quantidade:caminhos.length,
   caminhosProibidos:proibidos,aprovado:proibidos.length===0,
   limite:'Analise de nomes; nao valida o conteudo de arquivos com extensoes permitidas.'};
}
