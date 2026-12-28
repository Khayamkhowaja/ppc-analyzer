export async function api(path:string, body?:object, method=body?'POST':'GET') {
  const r = await fetch('/api/'+path, {
    method, headers:{'Content-Type':'application/json','X-PPC':'1'},
    body:JSON.stringify(body)
  })
  const data = await r.json()
  if (!r.ok) {
    if(r.status===401 && path!=='login') window.dispatchEvent(new Event('signed-out'))
    throw Error(data.detail || 'Request failed')
  }
  return data
}

