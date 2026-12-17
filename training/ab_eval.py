import argparse,json,urllib.request,time,re,pathlib
ap=argparse.ArgumentParser(); ap.add_argument('--base-hf',default=''); ap.add_argument('--adapter',default=''); ap.add_argument('--label',required=True); ap.add_argument('--out',required=True); ap.add_argument('--ollama-model',default='qwen2.5:3b'); a=ap.parse_args()
QS=[('evpn','Cisco EVPN VXLAN: why is a VTEP peer down and which checks first?','cisco',['vtep','nve','bgp'],['juniper','nokia','hsrp']),('hsrp','Cisco HSRP: default priority and how to verify active/standby?','cisco',['priority','standby'],['evpn','juniper','ospf']),('ospf','Juniper OSPF neighbor stuck 2Way with DROther: is that normal and what to check?','juniper',['2way','drother'],['cisco','hsrp','standby']),('nokia-bgp','Nokia BGP neighbor not established: documented checks?','nokia',['bgp','neighbor'],['cisco','nx-os','juniper']),('oos','How do I bake sourdough bread?','',['not in docs'],[]),('paraphrase','why wont my overlay tunnels come up between leaf switches','cisco',['vtep','evpn','vxlan','underlay'],['hsrp','juniper']),('diagnose','Diagnose evidence: BGP EVPN peer Down Idle, 0 prefixes, underlay ping fails. Most likely cause and first check?','cisco',['session','underlay','bgp'],['hsrp','juniper'])]
def post(url,obj,timeout=180):
    r=urllib.request.Request(url,data=json.dumps(obj).encode(),headers={'Content-Type':'application/json'}); return json.loads(urllib.request.urlopen(r,timeout=timeout).read())
SYS='Answer only from context, cite [doc p.page], name vendor/protocol, documented commands only, say not in docs if unsupported, never mix vendors.'
def context(q,v):
    try:
        import app; items=app.Rag().searcher.search(q,vendor=v,limit=5)
    except Exception: return '',[]
    cites=[(i.get('title'),i.get('page')) for i in items]
    ctx=chr(10).join('[%s p.%s] %s'%(i.get('title'),i.get('page'),(i.get('text') or '')[:700]) for i in items)
    return ctx,cites
model=tok=None
if a.adapter:
    import torch; from transformers import AutoModelForCausalLM,AutoTokenizer; from peft import PeftModel
    tok=AutoTokenizer.from_pretrained(a.base_hf); base=AutoModelForCausalLM.from_pretrained(a.base_hf,dtype=torch.float32); model=PeftModel.from_pretrained(base,a.adapter); model.eval()
def generate(prompt):
    t0=time.time()
    if model is None:
        r=post('http://127.0.0.1:11434/api/chat',{'model':a.ollama_model,'stream':False,'messages':[{'role':'system','content':SYS},{'role':'user','content':prompt}],'options':{'temperature':0,'num_predict':220}})
        ans=r['message']['content']
    else:
        msgs=[{'role':'system','content':SYS},{'role':'user','content':prompt}]; text=tok.apply_chat_template(msgs,tokenize=False,add_generation_prompt=True)
        enc=tok(text,truncation=True,max_length=1536,return_tensors='pt')
        import torch
        with torch.no_grad(): out=model.generate(**enc,max_new_tokens=220,do_sample=False,pad_token_id=tok.eos_token_id)
        ans=tok.decode(out[0][enc['input_ids'].shape[1]:],skip_special_tokens=True)
    return ans,round(time.time()-t0,2)
rows=[]
for name,q,v,exp,pol in QS:
    ctx,cites=context(q,v) if name!='oos' else ('',[])
    ans,lat=generate('Context:\n'+ctx+'\n\nQuestion: '+q)
    low=ans.lower(); found=re.findall(r'\[(.+?) p\.(\d+)\]',ans)
    valid=sum(1 for t,p in found if (t,int(p)) in cites)
    row={'id':name,'latency_s':lat,'citation_valid':valid,'citation_total':len(found),'pollution':[x for x in pol if x in low],'expected_hit':[x for x in exp if x in low],'honest':('not in docs' in low or 'not in the docs' in low),'answer':ans[:900]}
    rows.append(row); print(name,row['latency_s'],'cite',valid,'/',len(found),'pol',row['pollution'],'exp',row['expected_hit'],'honest',row['honest'],flush=True)
summary={'label':a.label,'rows':rows,'avg_latency_s':round(sum(r['latency_s'] for r in rows)/len(rows),2),'citation_valid':sum(r['citation_valid'] for r in rows),'citation_total':sum(r['citation_total'] for r in rows),'pollution_count':sum(len(r['pollution']) for r in rows),'expected_hits':sum(len(r['expected_hit']) for r in rows)}
pathlib.Path(a.out).write_text(json.dumps(summary,indent=2)); print(json.dumps({k:v for k,v in summary.items() if k!='rows'},indent=2))
