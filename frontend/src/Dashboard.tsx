import {metricValue} from './format'
import ExportButtons from './ExportButtons'
import Recommendations from './Recommendations'
import Terms from './Terms'
import {useState,useEffect} from 'react'
import Reports from './Reports'

type Metrics={spend:number,sales:number,clicks:number,orders:number,impressions:number,
  acos:number|null,roas:number|null,ctr:number|null,cpc:number|null}
type Period=Metrics & {start:string,end:string}
type Result={selected:string,options:{key:string,currency:string,attribution:number,first:string,last:string}[],
  totals:Metrics, periods:Period[],terms:(Metrics & {term:string})[]}
const labels={spend:'Spend',sales:'Sales',acos:'ACOS',roas:'ROAS',clicks:'Clicks',orders:'Orders',ctr:'CTR',cpc:'CPC'}
type Key=keyof typeof labels
const keys=Object.keys(labels) as Key[]
const shortDate=(s:string)=>new Date(s+'T00:00:00').toLocaleDateString('en-US',{month:'short',day:'numeric',year:'2-digit'})

export default function Dashboard(){
  const [tab,switchTab]=useState(0)
  return <>
    <nav className="flex flex-wrap gap-4 sm:gap-7 mt-5 border-b border-slate-200">
      {['Dashboard','Search terms','Reports','Recommendations'].map((label,i)=><button key={label} aria-pressed={tab===i}
        className="pb-3 text-slate-500 aria-pressed:text-emerald-800 aria-pressed:border-b-2"
        onClick={()=>switchTab(i)}>{label}</button>)}
    </nav>
    {tab===3?<Recommendations/>:tab===1?<Terms/>:tab===2?<Reports/>:<Overview open={()=>switchTab(2)}/>}
  </>
}

function Overview({open}:{open:()=>void}){
  const [data,setData]=useState<Result>()
  const [query,setQuery]=useState('')
  const [metric,select]=useState<Key>('spend')
  const [error,fail]=useState('')
  const [loading,wait]=useState(true)
  useEffect(()=>{
    const controller=new AbortController()
    wait(true);fail('')
    fetch('/api/analytics?'+query,{signal:controller.signal}).then(async r=>{
      if(r.status===401) window.dispatchEvent(new Event('signed-out'))
      if(!r.ok) throw Error('Unable to load performance. Check your date range or refresh.')
      setData(await r.json())
    }).catch(e=>{if(!controller.signal.aborted)fail(e.message)})
      .finally(()=>{if(!controller.signal.aborted)wait(false)})
    return ()=>controller.abort()
  },[query])
  if(error)return <div role="alert" className="panel">{error} <button onClick={()=>location.reload()}>Refresh</button></div>
  if(!data)return <p className="panel">Loading performance…</p>
  const group=data.options.find(g=>g.key===data.selected)
  if(!group)return <section className="panel text-center py-14">
    <h2 className="font-semibold text-2xl">See your campaign performance</h2>
    <p className="my-4 text-slate-600">Import a search term report to start. Sample files are available in Reports.</p>
    <button className="primary" onClick={open}>Go to reports</button></section>
  const money=new Intl.NumberFormat('en-US',{style:'currency',currency:group.currency,minimumFractionDigits:2,maximumFractionDigits:2})

  const params=new URLSearchParams(query)
  const peak=Math.max(0.000001,...data.periods.map(p=>p[metric]??0))
  const maxSpend=data.terms[0]?.spend||1
  return <div aria-busy={loading}>
    <form key={query} className="flex flex-wrap items-end gap-3 my-6" onSubmit={e=>{
      e.preventDefault()
      const f=new FormData(e.currentTarget)
      setQuery(new URLSearchParams({segment:data.selected,start:String(f.get('start')),end:String(f.get('end'))}).toString())
    }}>
      <label className="my-0 grow">Currency · attribution
        <select value={data.selected} className="bg-white" onChange={e=>setQuery('segment='+e.target.value)}>
          {data.options.map(g=><option key={g.key} value={g.key}>{g.currency} · {g.attribution?g.attribution+' days':'Unspecified'}</option>)}
        </select>
      </label>
      {(['start','end'] as const).map(k=><label key={k} className="my-0 grow min-w-0"> {k==='start'?'From':'To'}
        <input className="bg-white" type="date" name={k} required defaultValue={params.get(k)||(k==='start'?group.first:group.last)}
          onChange={e=>{const form=e.currentTarget.form!;const end=form.elements.namedItem('end') as HTMLInputElement
            end.min=(form.elements.namedItem('start') as HTMLInputElement).value}}/></label>)}
      <button className="primary" disabled={loading}>Apply</button>
      <button type="button" className="p-3" onClick={e=>{e.currentTarget.form?.reset();setQuery('segment='+data.selected)}}>All dates</button>
    </form>
    <ExportButtons view="analytics" params={new URLSearchParams({...Object.fromEntries(params),segment:data.selected})} disabled={loading||!data.periods.length}/>
    <p className="text-sm text-slate-600 mb-4">{loading?'Updating…':shortDate(params.get('start')||group.first)+' – '+shortDate(params.get('end')||group.last)} · Only complete report periods are included.</p>
    {!data.periods.length?<p className="panel">No complete periods in this range. Choose All dates to restore your results.</p>:<>
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        {keys.map(k=><button key={k} onClick={()=>select(k)} aria-pressed={metric===k}
          className="min-w-0 rounded-2xl border border-slate-200 bg-white p-4 sm:p-5 text-left text-slate-700 hover:border-emerald-500 aria-pressed:bg-[#0a2639] aria-pressed:text-white">
          <span className="flex justify-between">{labels[k]}<span aria-hidden>{metric===k?'●':'↗'}</span></span>
          <strong className="block mt-2 text-xl sm:text-2xl tracking-tight tabular-nums break-all">{metricValue(k,data.totals[k],money)}</strong>
        </button>)}
      </div>
      <div className="grid lg:grid-cols-[3fr_2fr] gap-4">
        <section className="panel min-w-0">
          <h2 className="font-bold text-lg">{labels[metric]} by report period</h2>
          <p className="text-sm text-slate-500 mb-5">Choose a metric above to change the chart.</p>
          <div className="flex gap-3 overflow-x-auto pb-2">
            {data.periods.map(p=><div key={p.start+p.end} className="flex-1 min-w-24 text-center text-xs">
              <div className="h-44 bg-slate-50 border-b border-slate-200 flex flex-col justify-end items-center gap-1">
                <strong>{metricValue(metric,p[metric],money)}</strong>
                <div className="w-3/5 max-w-24 bg-emerald-600 rounded-t-md hover:bg-emerald-500" style={{height:140*(p[metric]??0)/peak}}/>
              </div>
              <p className="mt-2">{shortDate(p.start)}{p.start!==p.end&&' – '+shortDate(p.end)}</p>
            </div>)}
          </div>
        </section>
        <section className="panel min-w-0">
          <h2 className="font-bold text-lg">Top search terms by spend</h2>
          {data.terms.map(t=><div key={t.term} className="mt-4 text-sm">
            <div className="flex justify-between gap-2"><span className="break-all">{t.term}</span><b>{money.format(t.spend)}</b></div>
            <div className="mt-1 rounded-full bg-slate-100"><div className="h-2 rounded-full bg-teal-600" style={{width:100*t.spend/maxSpend+'%'}}/></div>
          </div>)}
        </section>
      </div>
      <p className="mt-4 text-xs text-slate-500">{data.totals.impressions.toLocaleString()} impressions · Ratios use totals. A dash means the denominator is zero.</p>
    </>}
  </div>
}


