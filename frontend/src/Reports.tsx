import {useEffect, useRef, useState} from 'react'

type Entry = {id:number,filename:string,created_at:string,status:string,detail:string,rows_count:number}
export default function Reports(){
  const picker=useRef<HTMLInputElement>(null)
  const [file,select]=useState<File>()
  const [busy,setBusy]=useState(false)
  const [items,setItems]=useState<Entry[]>([])
  const [more,setMore]=useState(false)
  const [offset,setOffset]=useState(0)
  const [error,setError]=useState('')
  const [success,setSuccess]=useState('')
  const [drag,setDrag]=useState(false)
  function choose(f?:File){
    if(!f)return
    setSuccess('');setError('');select(f)
    if(picker.current)picker.current.value=''
  }
  async function request(url:string,body?:FormData){
    const r=await fetch('/api/uploads'+url,{method:body?'POST':'GET',body,headers:{'X-PPC':'1'}})
    if(r.status===401)window.dispatchEvent(new Event('signed-out'))
    if(!r.headers.get('content-type')?.includes('json')) throw Error('Server unavailable. Please retry.')
    const result=await r.json()
    if(!r.ok)throw Error(result.detail)
    return result
  }
  async function load(start:number){
    setBusy(true)
    try{
      const result=await request('?offset='+start)
      setItems(result.items);setMore(result.more);setOffset(start)
    }catch{setError('Could not load history. Refresh the page to try again.')}
    finally{setBusy(false)}
  }
  useEffect(()=>{void load(0)},[])
  async function upload(){
    if(!file||busy)return
    setBusy(true);setError('');setSuccess('')
    const data=new FormData()
    data.append('file',file)
    try{
      const result=await request('',data)
      setSuccess(result.rows.toLocaleString()+' rows imported successfully.')
      select(undefined)
    }catch(e){setError(e instanceof Error?e.message:'Upload failed.')}
    finally{await load(0)}
  }
  return <>
    <section className="panel sm:p-7">
      <h2 className="font-bold text-lg">Import a search term report</h2>
      <p className="text-sm text-slate-500 mt-1 mb-5">Use the English Sponsored Products report from Amazon Ads.</p>
      <input type="file" hidden ref={picker} accept=".csv,.xlsx" aria-label="Report file"
        onChange={e=>choose(e.target.files?.[0])}/>
      <button type="button" disabled={busy} onClick={()=>picker.current?.click()}
        onDragOver={e=>{e.preventDefault();setDrag(true)}} onDragLeave={()=>setDrag(false)}
        onDrop={e=>{e.preventDefault();setDrag(false);if(!busy)choose(e.dataTransfer.files[0])}}
        className={'w-full rounded-xl border-2 border-dashed py-8 px-4 hover:bg-emerald-50 '+(drag?'border-emerald-600 bg-emerald-50':'border-slate-300 bg-slate-50')}>
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" className="mx-auto mb-3 w-8" aria-hidden>
          <path d="M12 16V3m-5 5 5-5 5 5M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4"/>
        </svg>
        <span className="break-all">{file?file.name:'Choose a file or drop it here'}</span>
        <span className="block mt-1 text-slate-500 font-normal">{file?'Click to replace':'UTF-8 CSV or single-sheet XLSX'}</span>
      </button>
      <div className="flex flex-wrap items-center gap-4 justify-between mt-5">
        <div className="text-sm text-slate-600">Sample report
          {['CSV','XLSX'].map(ext=><a key={ext} download className="ml-3 underline text-emerald-800" href={'/Demo.'+ext.toLowerCase()}>{ext}</a>)}
        </div>
        <button disabled={busy||!file} className="primary" onClick={upload}>{busy?'Working…':'Import report'}</button>
      </div>
      <div aria-live="polite" className="text-sm">
        {error&&<p className="mt-4 rounded-lg bg-red-50 text-red-800 p-3">{error}</p>}
        {success&&<p className="mt-4 rounded-lg bg-emerald-50 text-emerald-800 p-3">{success}</p>}
      </div>
      <details className="mt-5 text-sm text-slate-600">
        <summary className="cursor-pointer font-medium">Required columns and duplicate rules</summary>
        <p className="mt-2">Include Date or Start Date and End Date, Campaign Name, Ad Group Name, Customer Search Term, Impressions, Clicks, Spend, and matching sales and orders columns. Use ISO or US dates. Include Currency, Targeting and Match Type when available.</p>
        <p className="mt-2">If any term overlaps an existing date range for the same campaign, ad group, targeting, match type and currency, the entire file is skipped. Both samples contain the same five fictional rows.</p>
      </details>
    </section>
    <h2 className="font-bold text-xl mt-9">Upload history</h2>
    {!items.length&&!busy&&<p className="panel text-slate-500 text-sm">Your imported and rejected files will appear here.</p>}
    {items.map(item=><article className="panel flex flex-wrap justify-between gap-3 items-start" key={item.id}>
      <div className="min-w-0">
        <h3 className="font-semibold break-all">{item.filename}</h3>
        <p className="text-xs text-slate-500 my-1">{new Date(item.created_at).toLocaleString()} · {item.rows_count.toLocaleString()} rows</p>
        <p className="text-sm text-slate-700">{item.detail}</p>
      </div>
      <span className={'rounded-full text-xs font-semibold py-1 px-3 '+(item.status==='Imported'?'bg-emerald-50 text-emerald-800':'bg-amber-50 text-amber-900')}>{item.status}</span>
    </article>)}
    {(offset>0||more)&&<div className="flex justify-between mt-5">
      <button disabled={busy||!offset} onClick={()=>load(offset-10)}>Newer</button>
      <button disabled={busy||!more} onClick={()=>load(offset+10)}>Older</button>
    </div>}
  </>
}
