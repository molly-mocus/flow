import webpush from 'npm:web-push@3.6.7'

// A one-use, expiring ticket from the scheduler authorizes this request.
// No patient data, schedule or target URL is accepted from the caller.
async function rpc(args:Record<string,unknown>){
  const key=Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!
  const res=await fetch(Deno.env.get('SUPABASE_URL')+'/rest/v1/rpc/flow_push_job',{
    method:'POST',headers:{apikey:key,Authorization:'Bearer '+key,'Content-Type':'application/json'},
    body:JSON.stringify(args)
  })
  if(!res.ok)throw Error('RPC failed')
  return res.json()
}
Deno.serve(async req=>{
  if(req.method!=='POST')return new Response(null,{status:405})
  const ticket=req.headers.get('x-flow-ticket')
  if(!ticket||!/^[0-9a-f-]{36}$/.test(ticket))return new Response(null,{status:403})
  try{
    const job=await rpc({ticket})
    if(!job)return new Response(null,{status:403})
    if(job.init){
      const pair=webpush.generateVAPIDKeys()
      await rpc({ticket,setup:pair})
    }else{
      const results=await Promise.all(job.targets.map(async ({id,sub})=>{
        if(!/^https:\/\/(?:web\.push\.apple\.com\/[a-zA-Z0-9_=-]+|fcm\.googleapis\.com\/(?:fcm\/send|wp)\/[A-Za-z0-9_:=+-]+)$/.test(sub.endpoint))return {id,status:400}
        try{
          const msg=webpush.generateRequestDetails(sub,job.notice?JSON.stringify(job.notice):(job.meal?'meal':'remind'),{TTL:120,urgency:'high',topic:job.notice?.kind==='finish'?'flow-finish':job.meal?'flow-meal':'flow-rx',
            vapidDetails:{...job.pair,subject:'https://fluid-tracker-xi.vercel.app'}})
          const res=await fetch(msg.endpoint,{method:'POST',headers:msg.headers,body:msg.body,redirect:'error',signal:AbortSignal.timeout(8000)})
          await res.body?.cancel()
          return {id,status:res.status}
        }catch{return {id,status:500}}
      }))
      await rpc({ticket,results})
    }
    return new Response('ok')
  }catch{return new Response('Failed',{status:500})}
})
