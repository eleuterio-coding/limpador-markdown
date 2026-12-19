/* Identificação conservadora de módulos pelo nome do arquivo. Não interpreta seu conteúdo. */
(function(root){'use strict';
const modules=Object.freeze(["Antecedentes","Armaduras e Escudos","Armas","Bugigangas","Classes","Comércio e Despesas","Equipamentos de Aventura","Ferramentas","Idiomas","Itens Mágicos","Maestrias de Arma","Magias","Monstros","Montarias e Veículos","Raças","Subclasses","Talentos","Regras","Regras da Casa","Maldições","Bênçãos","Encantos","Ajudantes","Talentos Raciais","Venenos"]);
const aliases=Object.freeze({"Antecedentes":["background","backgrounds","antecedent","antecedentes","antecedente"],"Armaduras e Escudos":["armor","armors","armour","armours","shields","shield","armadura","armaduras","escudo","escudos"],"Armas":["weapon","weapons","arma","armas"],"Bugigangas":["trinket","trinkets","bugiganga","bugigangas"],"Classes":["class","classes","classe"],"Comércio e Despesas":["commerce","trade","expenses","expense","costs","cost","comercio","despesas","despesa","precos","preco"],"Equipamentos de Aventura":["adventuring equipment","adventuring gear","adventure gear","equipamento","equipamentos","equipment","gear"],"Ferramentas":["tools","tool","ferramentas","ferramenta"],"Idiomas":["languages","language","idioma","idiomas","linguas","lingua"],"Itens Mágicos":["magicitems","magicitem","magic items","magical items","magic item","magical item","itens magicos","item magico","items magicos","items magic","magicitems5e"],"Maestrias de Arma":["weapon mastery","weapon masteries","weapons mastery","weapons masteries","maestria de arma","maestrias de arma","maestrias armas","armas maestrias","maestrias","maestria","mastery","masteries","weaponmastery","weaponmasteries"],"Magias":["spell","spells","magia","magias","feiticos","feitico","cantrips","cantrip"],"Monstros":["monsters","monster","bestiary","bestiario","creature","creatures","monstro","monstros"],"Montarias e Veículos":["mount","mounts","vehicle","vehicles","montaria","montarias","veiculo","veiculos","transportes"],"Raças":["race","races","species","raca","racas","especie","especies"],"Subclasses":["subclass","subclasses","subclasse","subclasses"],"Talentos":["feat","feats","talento","talentos"],"Regras":["rules","rule","regras","regra","general rules","core rules","regras gerais","regras basicas"],"Regras da Casa":["house rules","houserules","house rule","home rules","homebrew rules","regras da casa","regra da casa"],"Maldições":["curse","curses","maldicao","maldicoes"],"Bênçãos":["blessing","blessings","bencao","bencaos"],"Encantos":["enchantment","enchantments","encantamento","encantamentos","encanto","encantos","charm","charms"],"Ajudantes":["sidekick","sidekicks","helper","helpers","ajudante","ajudantes"],"Talentos Raciais":["racial feats","racial feat","racialfeats","racialfeat","feats racial","feat racial","feats raciais","talentos raciais","talento racial","race feats","species feats","racial talents","racial talent"],"Venenos":["poison","poisons","veneno","venenos","toxins","toxin"]});
function normalize(value){
 return String(value??'')
  .replace(/([a-z0-9])([A-Z])/g,'$1 $2')
  .replace(/([A-Z])([A-Z][a-z])/g,'$1 $2')
  .normalize('NFKD').replace(/[\u0300-\u036f]/g,'')
  .toLowerCase().replace(/[^a-z0-9]+/g,' ').trim().replace(/\s+/g,' ');
}
function detect(filename){
 const raw=String(filename??'').split(/[\\/]/).pop().replace(/\.(?:jsonl|json)$/i,'');
 const name=normalize(raw);
 if(!name)return {status:'unknown',module:null,candidates:[]};
 const found=[];
 const hay=' '+name+' ';
 for(const module of modules){
  for(const alias of [module,...(aliases[module]||[])]){
   const phrase=normalize(alias);
   if(!phrase)continue;
   let from=0,position;
   while((position=hay.indexOf(' '+phrase+' ',from))>=0){
    const start=position+1,end=start+phrase.length;
    found.push({module,start,end,phrase});
    from=position+1;
   }
  }
 }
 // Um termo específico, como "talentos raciais", prevalece sobre
 // "talentos" quando seus intervalos se sobrepõem.
 const primary=found.filter(m=>!found.some(other=>
   other.module!==m.module&&other.start<=m.start&&other.end>=m.end&&
   (other.end-other.start)>(m.end-m.start)));
 const candidates=modules.filter(module=>primary.some(m=>m.module===module));
 if(candidates.length===1)return {status:'detected',module:candidates[0],candidates};
 if(candidates.length>1)return {status:'ambiguous',module:null,candidates};
 return {status:'unknown',module:null,candidates:[]};
}
root.RPGModuleDetector=Object.freeze({modules,detect,normalize});
})(globalThis);
