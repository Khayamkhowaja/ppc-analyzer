import {useState,useEffect,type ReactNode} from 'react'
import {api} from './api'

type Settings={name:string,logo:string,primary_color:string,background:string,clicks:number,spend:number}
type History={imported:number,issues:number,more:boolean,items:{id:number,email:string,title:string,created_at:string,status?:string,detail:string,rows_count:number}[]}

export async function applyBrand(){
  const brand:Settings=await api('branding')
  document.title=brand.name
  const style=document.documentElement.style
  style.setProperty('--brand',brand.primary_color)
  style.setProperty('--navy',brand.background)
  for(const [key,value] of Object.entries({brand:brand.primary_color,navy:brand.background})){
    const [r,g,b]=[1,3,5].map(i=>parseInt(value.slice(i,i+2),16)/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4)
    style.setProperty('--'+key+'-text',.2126*r+.7152*g+.0722*b>.179?'#071726':'white')
  }
  window.dispatchEvent(new CustomEvent('branding',{detail:brand}))
}

export function Brand(){
  const [brand,set]=useState<Settings>()
  useEffect(()=>{
    const update=(e:Event)=>set((e as CustomEvent).detail)
    window.addEventListener('branding',update)
    void applyBrand().catch(()=>{})
    return ()=>window.removeEventListener('branding',update)
  },[])
  return <div className="flex items-center gap-3 font-bold text-xl tracking-tight min-w-0">
    {brand?.logo?<img src={brand.logo} alt="" className="size-10 object-contain"/>:
      <span className="rounded-xl p-2 flex items-end gap-1 h-10" style={{background:'var(--brand)',color:'var(--brand-text)'}}>
        {[10,17,24].map(height=><i key={height} style={{height}} className="w-1 rounded bg-current"/>)}</span>}
    <span className="break-all">{brand?.name||document.title}</span>
  </div>
}

function SettingsPanel(){
  const [form,set]=useState<Settings>()
  const [message,note]=useState('')
  const [busy,wait]=useState(false)
  useEffect(()=>{api('admin/settings').then(set).catch(()=>note('Unable to load settings.'))},[])
  if(!form)return <p>{message||'Loading…'}</p>
  return <form className="panel" onSubmit={async e=>{
    e.preventDefault();wait(true)
    try{
      await api('admin/settings',form,'PUT')
      await applyBrand();note('Settings saved. Other users can refresh to see changes.')
    }catch(e){note(e instanceof Error?e.message:'Unable to save.')}
    finally{wait(false)}
  }}>
    <fieldset disabled={busy} onChange={()=>note('')}>
      <h2 className="font-bold text-xl">Workspace branding</h2>
      <label>App name<input required maxLength={48} value={form.name} onChange={e=>set({...form,name:e.target.value})}/></label>
      <label>PNG logo · up to 256 KB and 1024 × 1024 pixels<input type="file" accept="image/png" onChange={async e=>{
        const file=e.target.files?.[0];e.target.value=''
        if(!file)return
        if(file.type!=='image/png'||file.size>262144)return note('Choose a PNG under 256 KB.')
        wait(true)
        try{
          const img=await createImageBitmap(file)
          const large=Math.max(img.width,img.height)>1024;img.close()
          if(large)return note('Maximum dimensions are 1024 × 1024.')
          const reader=new FileReader()
          reader.onload=()=>{set({...form,logo:String(reader.result)});wait(false)}
          reader.onerror=()=>{note('Cannot read logo.');wait(false)}
          reader.readAsDataURL(file)
        }catch{note('Invalid image.');wait(false)}
      }}/></label>
      {form.logo&&<div className="flex gap-4"><img className="size-14 object-contain" src={form.logo} alt="Logo preview"/><button type="button" onClick={()=>set({...form,logo:''})}>Remove logo</button></div>}
      <div className="grid grid-cols-2 gap-4">
        <label>Primary buttons<input type="color" className="h-14" value={form.primary_color} onChange={e=>set({...form,primary_color:e.target.value})}/></label>
        <label>Login background<input type="color" className="h-14" value={form.background} onChange={e=>set({...form,background:e.target.value})}/></label>
      </div>
      <h2 className="text-xl font-bold">Recommendation defaults</h2>
      <p className="text-sm text-slate-600">These thresholds apply when sellers open Recommendations or reset their rules.</p>
      <div className="grid sm:grid-cols-2 gap-x-4">
        <label>Minimum clicks<input type="number" min="1" max="1000000" required value={form.clicks||''} onChange={e=>set({...form,clicks:Number(e.target.value)})}/></label>
        <label>Minimum spend in report currency<input type="number" min="0" max="100000000" step="any" required defaultValue={form.spend} onChange={e=>set({...form,spend:Number(e.target.value)})}/></label>
      </div>
      <button className="primary">Save settings</button>
    </fieldset>
    <p role="status" className="mt-3">{message}</p>
  </form>
}

export default function Admin({children,count}:{children:ReactNode,count:number}){
  const [tab,choose]=useState('Accounts')
  const [offset,page]=useState(0)
  const [data,set]=useState<History>()
  const [error,warn]=useState('')
  useEffect(()=>{
    let current=true
    warn('');set(undefined)
    api('admin/history?view='+(tab==='Accounts'||tab==='Settings'?'Uploads':tab)+'&offset='+offset)
      .then(d=>{if(current)set(d)}).catch(()=>{if(current)warn('Unable to load history. Refresh to retry.')})
    return ()=>{current=false}
  },[tab,offset])
  return <>
    <div className="grid grid-cols-3 gap-2">
      {[['Accounts',count],['Imported',data?.imported],['Issues',data?.issues]].map(([name,n])=>
        <div key={name} className="panel p-3"><p className="text-xs text-slate-600">{name}</p><b className="text-2xl">{n??'–'}</b></div>)}
    </div>
    <nav className="flex gap-4 flex-wrap mt-6 border-b border-slate-200">
      {['Accounts','Uploads','Errors','Activity','Settings'].map(t=><button key={t} aria-pressed={t===tab}
        className="pb-2 text-slate-500 aria-pressed:border-b-2 aria-pressed:text-emerald-800" onClick={()=>{page(0);choose(t)}}>{t}</button>)}
    </nav>
    {error&&<p role="alert">{error}</p>}
    {tab==='Accounts'?children:tab==='Settings'?<SettingsPanel/>:data&&<>
      {!data.items.length&&<p className="panel">No entries yet.</p>}
      {data.items.map(row=><article key={row.id} className="panel break-words">
        <p className="text-sm text-slate-500">{new Date(row.created_at).toLocaleString()} · {row.email}</p>
        <h3 className="font-semibold my-1">{row.title}</h3>
        {row.status&&<b className="text-sm">{row.status} · {row.rows_count} rows</b>}
        <p className="text-sm">{row.detail}</p>
      </article>)}
      {(offset>0||data.more)&&<div className="mt-4 flex justify-between">
        <button disabled={!offset} onClick={()=>page(offset-15)}>Newer</button>
        <button disabled={!data.more} onClick={()=>page(offset+15)}>Older</button>
      </div>}
    </>}
  </>
}
