export function resultCount(count:number){
  return count.toLocaleString()+(count===1?' result':' results')
}

export function metricValue(k:string,v:string|number|null,money:Intl.NumberFormat){
  if(typeof v!=='number')return v||'—'
  if(['spend','sales','cpc'].includes(k))return money.format(v)
  if(['acos','ctr'].includes(k))return v.toFixed(2)+'%'
  return k==='roas'?v.toFixed(2)+'×':v.toLocaleString()
}
