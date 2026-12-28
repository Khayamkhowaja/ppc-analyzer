import {metricValue,resultCount} from './format'
import ExportButtons from './ExportButtons'
import {useEffect,useState} from 'react'

const columns={term:'Search term',campaign:'Campaign',ad_group:'Ad group',targeting:'Targeting',match_type:'Match',
  spend:'Spend',sales:'Sales',orders:'Orders',clicks:'Clicks',impressions:'Impressions',acos:'ACOS',roas:'ROAS',ctr:'CTR',cpc:'CPC'}
type Column=keyof typeof columns
const keys=Object.keys(columns) as Column[]
type Group={currency:string,attribution:number,campaigns:string[],matches:string[]}
type Result={options:Record<string,Group>,segment:string,total:number,items:Record<Column,string|number|null>[]}
const initial={q:'',campaign:'',match:'',segment:'',orders:'all',minimum:'',start:'',end:'',sort:'spend',direction:'desc',page:'1',size:'25'}

export default function Terms(){
  const [filters,set]=useState(initial)
  const [data,show]=useState<Result>()
  const [error,warn]=useState('')
  const [busy,wait]=useState(true)
  function change(p:Partial<typeof initial>){
    set(old=>({...old,page:'1',...p}))
  }
  useEffect(()=>{
    wait(true);warn('')
    const controller=new AbortController()
    const timer=setTimeout(async()=>{
      try{
        if(filters.start&&filters.end&&filters.start>filters.end) throw Error('End date must follow or equal start date.')
        const query=new URLSearchParams(Object.entries(filters).filter(([,v])=>v!==''))
        const r=await fetch('/api/terms?'+query,{signal:controller.signal})
        if(r.status===401)window.dispatchEvent(new Event('signed-out'))
        if(!r.ok)throw Error('Unable to load terms. Check your filters and try again.')
        const result=await r.json()
        if(!controller.signal.aborted)show(result)
      }catch(e){if(!controller.signal.aborted)warn(e instanceof Error?e.message:'Unable to load terms.')}
      finally{if(!controller.signal.aborted)wait(false)}
    },240)
    return ()=>{clearTimeout(timer);controller.abort()}
  },[filters])
  const group=data?.options[data.segment]
  if(!data)return <p className="panel">{error||'Loading search terms…'}</p>
  if(!group)return <p className="panel">Import your first report in Reports to explore search terms.</p>
  const page=Number(filters.page), pages=Math.max(1,Math.ceil(data.total/Number(filters.size)))
  const money=new Intl.NumberFormat('en-US',{style:'currency',currency:group.currency,minimumFractionDigits:2,maximumFractionDigits:2})

  return <section className="panel min-w-0" aria-busy={busy}>
    <div className="flex items-center justify-between gap-2">
      <h2 className="text-lg font-bold">Search terms</h2>
      <button onClick={()=>set({...initial})}>Reset filters</button>
    </div>
    <p className="text-sm text-slate-500 mt-1">Totals by campaign, ad group and targeting. Only complete report periods are included.</p>
    <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3 my-5 [&_label]:my-0 [&_label]:min-w-0 [&_input]:py-2 [&_select]:py-2">
      <label>Search<input type="search" placeholder="Find a term…" value={filters.q} onChange={e=>change({q:e.target.value})}/></label>
      <label>Currency · attribution<select value={filters.segment||data.segment} onChange={e=>change({segment:e.target.value,campaign:'',match:''})}>
        {Object.entries(data.options).map(([id,g])=><option key={id} value={id}>{g.currency} · {g.attribution?g.attribution+' days':'Unspecified'}</option>)}</select></label>
      <label>Campaign<select value={filters.campaign} onChange={e=>change({campaign:e.target.value})}>
        <option value="">All campaigns</option>{group.campaigns.map(c=><option key={c}>{c}</option>)}</select></label>
      <label>Match type<select value={filters.match} onChange={e=>change({match:e.target.value})}>
        <option value="">All types</option>{group.matches.filter(Boolean).map(m=><option key={m}>{m}</option>)}</select></label>
      <label>From<input type="date" value={filters.start} onChange={e=>change({start:e.target.value})}/></label>
      <label>To<input type="date" value={filters.end} onChange={e=>change({end:e.target.value})}/></label>
      <label>Minimum spend<input type="number" min="0" step="any" placeholder="0.00" value={filters.minimum} onChange={e=>change({minimum:e.target.value})}/></label>
      <label>Orders<select value={filters.orders} onChange={e=>change({orders:e.target.value})}>
        <option value="all">Any</option><option value="zero">No orders</option><option value="positive">With orders</option></select></label>
    </div>
    {error?<p role="alert" className="text-red-700">{error}</p>:<>
      <div className="flex items-center justify-between mb-3 text-sm">
        <span aria-live="polite">{busy?'Updating…':resultCount(data.total)}</span>
        <select aria-label="Rows per page" className="w-auto py-1 text-sm" value={filters.size} onChange={e=>change({size:e.target.value})}>
          {[5,10,25,50,100].map(n=><option key={n} value={n}>{n} per page</option>)}</select>
      </div>
    <ExportButtons view="terms" params={new URLSearchParams(Object.entries({...filters,segment:data.segment}).filter(([,v])=>v!==""))} disabled={busy||!data.total}/>
      <div tabIndex={0} className="overflow-auto max-h-[65vh] rounded-lg border border-slate-200">
        <table className="w-full text-sm tabular-nums whitespace-nowrap">
          <thead className="sticky top-0 z-20 bg-slate-100"><tr>{keys.map(k=>
            <th key={k} className={'px-3 py-3 text-left '+(k==='term'?'sticky left-0 bg-slate-100':'')}
              aria-sort={filters.sort!==k?'none':filters.direction==='asc'?'ascending':'descending'}>
              <button onClick={()=>change({sort:k,direction:filters.sort===k?(filters.direction==='asc'?'desc':'asc'):keys.indexOf(k)<5?'asc':'desc'})}>
                {columns[k]} {filters.sort===k?(filters.direction==='asc'?'↑':'↓'):'↕'}</button></th>)}</tr></thead>
          <tbody>{data.items.map((row,i)=><tr key={i} className="border-t border-slate-100 hover:bg-emerald-50">
            {keys.map(k=><td key={k} className={'px-3 py-3 '+(k==='term'?'sticky left-0 bg-white font-semibold min-w-36 max-w-48 whitespace-normal break-words':keys.indexOf(k)>4?'text-right':'')}>{metricValue(k,row[k],money)}</td>)}
          </tr>)}</tbody>
        </table>
        {!data.total&&<p className="p-5 text-slate-600">No matches. Try resetting the filters.</p>}
      </div>
      <div className="flex justify-between mt-5 text-sm">
        <button disabled={busy||page<=1} onClick={()=>change({page:String(page-1)})}>Previous</button>
        <span>Page {page} of {pages}</span>
        <button disabled={busy||page>=pages} onClick={()=>change({page:String(page+1)})}>Next</button>
      </div>
    </>}
  </section>
}
