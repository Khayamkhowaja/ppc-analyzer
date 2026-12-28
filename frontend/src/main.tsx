import Admin,{Brand} from './Admin'
import {api} from './api'
import Dashboard from './Dashboard'
import { useEffect, useState, type FormEvent } from 'react'
import { createRoot } from 'react-dom/client'
import './style.css'

type User = {id:number,email:string,role:'admin'|'seller',active?:boolean}
function Password({login=false}) {
  const [visible,show]=useState(false)
  return <label>Password
    <span className="relative block">
      <input required className="pr-18" type={visible?'text':'password'} name="password"
        minLength={login?1:12} maxLength={128} placeholder={login?'Enter your password':'At least 12 characters'}
        autoComplete={login?'current-password':'new-password'}/>
      <button type="button" className="absolute right-3 top-3" onClick={()=>show(!visible)}>{visible?'Hide':'Show'}</button>
    </span>
  </label>
}

function App(){
  const [dark,theme]=useState(localStorage.getItem('ppc-theme')==='dark')
  useEffect(()=>{
    document.documentElement.classList.toggle('dark-mode',dark)
    localStorage.setItem('ppc-theme',dark?'dark':'light')
  },[dark])
  const [user,setUser]=useState<User|null>(null)
  const [accounts,list]=useState<User[]>([])
  const [error,warn]=useState('')
  const [message,note]=useState('')
  const [target,edit]=useState<User|null>(null)
  const [busy,wait]=useState(true)
  const [adding,add]=useState(false)
  function clear(){
    setUser(null);list([]);edit(null);add(false);note('');warn('')
  }
  async function run(action:()=>Promise<void>){
    wait(true);warn('');note('')
    try{await action()}catch(e){warn(e instanceof Error?e.message:'Connection failed')}
    finally{wait(false)}
  }
  async function refresh(){list(await api('accounts'))}
  async function enter(u:User){
    setUser(u)
    if(u.role==='admin') await refresh()
  }
  useEffect(()=>{
    window.addEventListener('signed-out',clear)
    void run(async()=>{
      const res=await fetch('/api/me')
      if(res.ok) await enter(await res.json())
      else if(res.status!==401) throw Error('Unable to connect to the server.')
    })
    return ()=>window.removeEventListener('signed-out',clear)
  },[])
  useEffect(()=>{
    if(!user)return
    const check=()=>{void api('me').then(u=>{if(u.id!==user.id) location.reload()}).catch(()=>{})}
    const timer=setInterval(check,30000)
    window.addEventListener('focus',check)
    return ()=>{clearInterval(timer);window.removeEventListener('focus',check)}
  },[user])
  function submit(e:FormEvent<HTMLFormElement>){
    e.preventDefault()
    const data=Object.fromEntries(new FormData(e.currentTarget))
    void run(async()=>{
      if(!user) return enter(await api('login',data))
      if(target){
        await api('accounts/'+target.id,data,'PATCH')
        if(target.id===user.id){clear();note('Password updated. Sign in again.');return}
        note('Password reset. Previous sessions ended.')
      }else{
        await api('accounts',data);note('Account created.')
      }
      edit(null);add(false);await refresh()
    })
  }
  const feedback=<div aria-live="polite" className="text-sm">
    {error&&<p role="alert" className="text-red-700 my-4">{error}</p>}
    {message&&<p className="text-emerald-800 my-4">{message}</p>}
  </div>
  const fields=<><label>Email address<input type="email" name="email" autoComplete="username" required placeholder="you@company.com"/></label>
    <Password login={!user}/></>
  if(!user)return <main className="min-h-dvh grid lg:grid-cols-2">
    <aside className="relative overflow-hidden brand-login p-7 lg:p-14 flex flex-col justify-between">
      <Brand/>
      <div className="hidden lg:block my-16 max-w-lg">
        <p className="uppercase tracking-[.22em] text-emerald-300 text-xs font-bold mb-6">Sponsored Products</p>
        <h1 className="text-5xl xl:text-6xl font-semibold tracking-tight leading-[1.1]">See where your<br/>ad spend <span className="text-emerald-300">goes.</span></h1>
        <p className="mt-6 text-slate-300 text-lg max-w-sm">Explore the search terms behind your Amazon campaigns.</p>
      </div>
      <svg className="hidden lg:block -mx-14 -mb-14 w-[calc(100%+7rem)]" viewBox="0 0 600 195" aria-hidden>
        {Array.from({length:20},(_,i)=><path key={i} d={'M0 '+(115+i*5)+' Q130 '+(0+i*8)+' 235 '+(85+i*5)+' T455 '+(50+i*6)+' T640 '+(35+i*6)} fill="none" stroke="#43e7bb" opacity={.8-i*.035}/>)}
      </svg>
    </aside>
    <section className="flex items-center justify-center px-6 py-12 bg-white">
      <form onSubmit={submit} className="w-full max-w-sm">
        <h2 className="text-4xl font-bold tracking-tight">Welcome back</h2>
        <p className="text-slate-500 mt-3 mb-9">Sign in to your advertising workspace.</p>
        {fields}{feedback}
        <button disabled={busy} className="primary w-full mt-6">{busy?'Checking…':'Sign in  →'}</button>
        <p className="text-sm mt-7 text-slate-500">Need access or a password reset? Contact your workspace administrator.</p>
      </form>
    </section>
  </main>
  return <main className="min-h-dvh bg-slate-50">
    <header className="bg-white border-b border-slate-200 flex flex-wrap gap-3 items-center justify-between px-5 md:px-12 py-5">
      <Brand/><div className="flex gap-4 shrink-0 items-center">
      <button aria-label="Dark mode" aria-pressed={dark} onClick={()=>theme(!dark)}>{dark?'Light mode':'Dark mode'}</button>
      <button disabled={busy} onClick={()=>run(async()=>{await api('logout',{});clear()})}>Sign out</button></div>
    </header>
    <section className="max-w-6xl mx-auto p-5 sm:p-10">
      <p className="text-emerald-700 font-semibold capitalize">{user.role} workspace</p>
      <h1 className="text-3xl tracking-tight font-bold my-3">{user.role==='admin'?'Admin dashboard':'Campaign performance'}</h1>
      <p className="break-all text-slate-500">{user.email}</p>
      {feedback}
      {user.role==='admin'&&<Admin count={accounts.length}>
        <button className="primary mt-6" onClick={()=>{edit(null);add(true)}}>+ Add account</button>
        {(adding||target)&&<form key={target?.id??0} className="panel" onSubmit={submit}>
          <h2 className="font-bold break-all">{target?'Reset password for '+target.email:'New account'}</h2>
          {target?<Password/>:<>{fields}<label>Role<select name="role"><option value="seller">Seller</option><option value="admin">Administrator</option></select></label></>}
          <button className="primary mr-5" disabled={busy}>{target?'Reset password':'Create account'}</button>
          <button type="button" onClick={()=>{edit(null);add(false)}}>Cancel</button>
        </form>}
        {accounts.map(u=><div key={u.id} className="panel flex flex-wrap justify-between items-center gap-4">
          <div><b className="break-all">{u.email}</b><p className="text-sm capitalize text-slate-500">{u.role} · {u.active?'Active':'Suspended'}</p></div>
          <div className="flex flex-wrap gap-4">
            {u.id!==user.id&&<button disabled={busy} onClick={()=>{
              const role=u.role==='admin'?'seller':'admin'
              if(confirm('Change '+u.email+' to '+role+'? This ends their sessions.'))void run(async()=>{
                await api('accounts/'+u.id,{role},'PATCH');await refresh()
              })
            }}>{u.role==='admin'?'Make seller':'Make admin'}</button>}
            <button onClick={()=>{edit(u);add(false);window.scrollTo(0,0)}}>Reset password</button>
            {u.id!==user.id&&<button disabled={busy} onClick={()=>run(async()=>{
              await api('accounts/'+u.id,{active:!u.active},'PATCH');await refresh()
            })}>{u.active?'Suspend':'Activate'}</button>}
          </div>
        </div>)}
      </Admin>}
      {user.role==='seller'&&<Dashboard key={user.id}/>}
    </section>
  </main>
}
createRoot(document.getElementById('root')!).render(<App/>)

