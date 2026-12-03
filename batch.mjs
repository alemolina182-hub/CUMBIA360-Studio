export async function runBatch(items, config, api, save, update, cancelled=()=>false){
 const log=[]; const emit=()=>update(log.slice());
 for(const item of items){
  if(cancelled())break;
  let base;
  try{base={...config,name:item.name,...await item.read()};const info=await api({...base,action:'inspect'});
   const groups=info.kind==='embedded'?[null]:(info.groups||[]).filter(g=>g.count&&!g.release_trigger&&!g.reverse);
   if(!groups.length)throw Error('Sin zonas compatibles');
   for(const g of groups){if(cancelled())break;const label=item.name+(g?' / '+g.name:'');
    try{const r=await api({...base,action:'convert',group:g?.id});const saved=await save({action:'add',name:label,family:config.family,hdr:r.hdr,bin:r.bin});log.push({label,status:'OK',id:saved.id,reused:!!saved.reused,warning:info.warning||''});}
    catch(e){log.push({label,status:'ERROR',error:e.message});}emit();
   }
  }catch(e){log.push({label:item.name,status:'ERROR',error:e.message});emit();}
 }
 return log;
}
