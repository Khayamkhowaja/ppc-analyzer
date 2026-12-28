import ExportButtons from './ExportButtons'
import {useEffect,useState} from 'react'

type Result={
  options:Record<string,{currency:string,attribution:number,first:string,last:string}>
  segment:string,clicks:number,spend:number,wasted:number,potential:number,total:number
  items:{campaign:string,ad_group:string,keyword:string,clicks:number,spend:number}[]
}

export default function Recommendations(){
  const [data,setData]=useState<Result>()
  const [busy,wait]=useState(true)
  const [error,warn]=useState('')
  const [page,setPage]=useState(1)
  const [version,reset]=useState(0)
  async function load(query='',next=1){
    wait(true);warn('')
    try{
      const r=await fetch('/api/recommendations?'+query+'&page='+next)
      if(r.status===401)window.dispatchEvent(new Event('signed-out'))
      if(!r.ok)throw Error('Check your thresholds and try again.')
      setData(await r.json());setPage(next);reset(v=>v+1)
    }catch(e){warn(e instanceof Error?e.message:'Unable to load recommendations.')}
    finally{wait(false)}
  }
  useEffect(()=>{void load()},[])
  if(!data)return <p className="panel">{error||'Checking search terms…'} {error&&<button onClick={()=>load()}>Retry</button>}</p>
  const group=data.options[data.segment]
  if(!group)return <p className="panel">Import a report in Reports to review wasted spend.</p>
  const money=new Intl.NumberFormat('en-US',{style:'currency',currency:group.currency,minimumFractionDigits:2,maximumFractionDigits:2})
  const query=new URLSearchParams({segment:data.segment,clicks:String(data.clicks),spend:String(data.spend)})
  return <section aria-busy={busy}>
    <div className="panel">
      <h2 className="text-xl font-bold">Negative keyword review</h2>
      <p className="mt-2 text-sm text-slate-600">Review terms with spend but no orders or sales across all targets in the same ad group. No changes are sent to Amazon.</p>
      <form key={version} className="flex flex-wrap gap-4 items-end mt-5 [&_label]:my-0 [&_label]:grow" onSubmit={e=>{
        e.preventDefault()
        const f=new FormData(e.currentTarget)
        void load(new URLSearchParams({segment:String(f.get('segment')),clicks:String(f.get('clicks')),spend:String(f.get('spend'))}).toString())
      }}>
        <label>Currency · attribution<select name="segment" defaultValue={data.segment}>
          {Object.entries(data.options).map(([key,g])=><option key={key} value={key}>{g.currency} · {g.attribution?g.attribution+' days':'Unspecified'}</option>)}
        </select></label>
        <label>Minimum clicks<input name="clicks" required type="number" min="1" defaultValue={data.clicks}/></label>
        <label>Minimum spend<input name="spend" required type="number" min="0" step="any" defaultValue={data.spend}/></label>
        <button className="primary" disabled={busy}>Apply rules</button>
        <button type="button" className="py-3" disabled={busy} onClick={()=>load('segment='+data.segment)}>Reset rules</button>
      </form>
      {error&&<p role="alert" className="text-red-700">{error}</p>}
    </div>
    <p className="mt-6 text-sm text-slate-600">{group.first} to {group.last} · {data.clicks}+ clicks · Spend ≥ {money.format(data.spend)}</p>
    <div className="grid sm:grid-cols-3 gap-x-4" aria-live="polite">
      {[['Spend without sales',money.format(data.wasted)],['Flagged spend',money.format(data.potential)],['Suggestions',data.total]].map(([title,value])=>
        <div key={title} className="panel"><p className="text-sm text-slate-600">{title}</p><b className="block mt-2 text-2xl break-all">{value}</b></div>)}
    </div>
    <p className="mt-4 text-sm text-slate-600">Flagged spend is the most you could save if the same traffic repeated and all flagged costs were avoided. Actual savings may be lower. Check for delayed orders before excluding terms.</p>
    {!data.total&&<p className="panel">No terms meet both thresholds.</p>}
    <ExportButtons view="recommendations" params={query} disabled={busy||!data.total}/>
    {data.items.map((item,i)=><article key={i} className="panel break-words">
      <div className="flex flex-wrap justify-between gap-2"><h3 className="font-bold text-lg">{item.keyword}</h3>
        <span className="text-sm font-semibold rounded-lg bg-amber-50 text-amber-900 px-3 py-1">{/^b[a-z0-9]{9}$/i.test(item.keyword)?'Review product exclusion':'Consider negative exact'}</span></div>
      <p className="text-sm text-slate-500 my-2">{item.campaign} / {item.ad_group}</p>
      <p>{money.format(item.spend)} spent on {item.clicks} clicks with zero orders and zero sales.</p>
    </article>)}
    {data.total>25&&<div className="flex justify-between mt-4">
      <button disabled={busy||page===1} onClick={()=>load(query.toString(),page-1)}>Previous</button>
      <span>Page {page} of {Math.ceil(data.total/25)}</span>
      <button disabled={busy||page*25>=data.total} onClick={()=>load(query.toString(),page+1)}>Next</button>
    </div>}
  </section>
}
