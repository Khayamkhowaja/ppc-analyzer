import {useState} from 'react'

export default function ExportButtons({view,params,disabled}:{
  view:'terms'|'analytics'|'recommendations',params:URLSearchParams,disabled:boolean
}){
  const [pending,set]=useState('')
  const [error,warn]=useState('')
  async function download(format:string){
    set(format);warn('')
    try{
      const query=new URLSearchParams(params)
      query.delete('page');query.delete('size');query.set('export',format)
      const r=await fetch('/api/'+view+'?'+query)
      if(r.status===401)window.dispatchEvent(new Event('signed-out'))
      if(!r.ok||!r.headers.has('Content-Disposition'))throw Error()
      const link=document.createElement('a')
      link.href=URL.createObjectURL(await r.blob())
      link.download=r.headers.get('Content-Disposition')?.match(/filename="([^"]+)"/)?.[1]||'PPC-'+view+'.'+format
      document.body.append(link);link.click();link.remove()
      setTimeout(()=>URL.revokeObjectURL(link.href),30000)
    }catch{warn('Download failed. Refresh and try again.')}
    finally{set('')}
  }
  return <div className="flex flex-wrap items-center gap-3 my-4">
    <span className="text-sm text-slate-600">Export {view==='terms'?'all matches':view}</span>
    {['csv','xlsx'].map(f=><button key={f} className="rounded-lg border border-slate-300 bg-white px-4 py-2 hover:border-emerald-600"
      disabled={disabled||!!pending} onClick={()=>download(f)}>{pending===f?'Preparing…':f.toUpperCase()}</button>)}
    {error&&<span role="alert" className="text-red-700 text-sm">{error}</span>}
  </div>
}
