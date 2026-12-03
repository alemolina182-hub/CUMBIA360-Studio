export const keys=['low','high','step','channel','hold','release','velocities','arts','channels','trim','target','count','policy','selection','save'];
export function readPrefs(store){try{let p=JSON.parse(store.getItem('c360.preferences.v1')||'{}');return Object.fromEntries(keys.filter(k=>typeof p?.[k]==='string'||typeof p?.[k]==='boolean').map(k=>[k,p[k]]))}catch{return {}}}
export function writePrefs(store,p){store.setItem('c360.preferences.v1',JSON.stringify(Object.fromEntries(keys.filter(k=>typeof p[k]==='string'||typeof p[k]==='boolean').map(k=>[k,p[k]]))))}
