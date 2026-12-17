import sqlite3,json,re,hashlib,random,pathlib,html,collections
SYS='You are a network documentation assistant. Answer only from the cited source, name vendor/protocol, give documented commands only, cite [doc p.page] or [source], and say not in docs if unsupported. Never mix vendors.'
recs=[]; seen=set()
def clean(t): return re.sub(r'\s+',' ',t or '').strip()
def add(kind,vendor,topic,user,assistant,source):
    user=clean(user); assistant=clean(assistant)
    if len(user)<20 or len(assistant)<40 or len(assistant)>1400: return
    key=hashlib.sha256((user+assistant).encode()).hexdigest()
    if key in seen: return
    seen.add(key); recs.append({'messages':[{'role':'system','content':SYS},{'role':'user','content':user},{'role':'assistant','content':assistant}],'type':kind,'vendor':vendor,'topic':topic,'source':source})
def excerpt(text,n=700):
    t=clean(text); s=re.split(r'(?<=[.!?]) ',t); out=''
    for x in s:
        if len(out)+len(x)>n: break
        out+=x+' '
    return out.strip() or t[:n]
# RAG chunks, SAMPLE excluded
c=sqlite3.connect('data/rag.db'); c.row_factory=sqlite3.Row
rows=c.execute('SELECT ch.*,d.title,d.vendor,d.product FROM chunks ch JOIN documents d ON d.id=ch.doc_id').fetchall()
random.Random(42).shuffle(rows); per_doc=collections.Counter()
for r in rows:
    if 'SAMPLE' in (r['title'] or '') or per_doc[r['doc_id']]>=180: continue
    text=clean(r['text']); head=clean(r['heading'] or r['title'])
    if len(text)<350 or not r['page']: continue
    cite=f"[{r['title']} p.{r['page']}]"; topic=head[:80]
    add('rag_qa',r['vendor'],topic,f"{r['vendor']} question: explain {head}. Answer with citation.",excerpt(text)+' '+cite,{'doc':r['title'],'page':r['page']})
    cmds=re.findall(r'\b(show [a-z0-9][a-z0-9 \-]{2,60}|standby \d+ [a-z ]{3,40}|neighbor [0-9.]+ [a-z ]{3,40})',text.lower())
    if cmds: add('rag_command',r['vendor'],topic,f"{r['vendor']}: which documented command/check relates to {head}?",'Documented command/check: '+clean(cmds[0])+'. '+excerpt(text,350)+' '+cite,{'doc':r['title'],'page':r['page'],'command':clean(cmds[0])})
    per_doc[r['doc_id']]+=1
# Internet docs from manifest
manifest=json.loads(pathlib.Path('training/provenance_manifest.json').read_text())
def extract(path):
    if path.suffix=='.pdf':
        try:
            from pypdf import PdfReader; return '\n'.join((p.extract_text() or '') for p in PdfReader(str(path)).pages[:120])
        except Exception: return ''
    raw=path.read_bytes().decode('utf-8','ignore')
    if path.suffix=='.html': raw=re.sub(r'<script.*?</script>|<style.*?</style>',' ',raw,flags=re.S|re.I); raw=re.sub(r'<[^>]+>',' ',raw); raw=html.unescape(raw)
    return raw
for m in manifest:
    if not m.get('ok') or not m.get('file'): continue
    text=extract(pathlib.Path(m['file'])); paras=[clean(p) for p in re.split(r'\n\s*\n',text)]
    paras=[clean(text[i:i+900]) for i in range(0,len(text),700)]
    random.Random(42).shuffle(paras); kept=0
    for para in paras:
        low=para.lower()
        if kept>=70 or len(para)<350 or len(para)>1600: continue
        if not any(w in low for w in (m['topic'].lower(),'bgp','ospf','evpn','vxlan','neighbor','route','vrrp','bfd')): continue
        if any(w in low for w in ('cookie','privacy policy','sign in','copyright ©')): continue
        add('internet_qa',m['vendor'],m['topic'],f"{m['vendor']} {m['topic']} question: explain the documented behaviour in this source. Answer with citation.",excerpt(para)+f" [{m['name']}]",{'url':m['url'],'name':m['name']}); kept+=1
# Diagnose + hard negatives + preference pairs
scen=json.loads(pathlib.Path('gym/scenarios.json').read_text())
for s in scen:
    true=[c for c in s['candidates'] if c['cause']==s['true_cause']][0]
    add('diagnose',s.get('vendor',''),s.get('protocol',''),f"Diagnose {s.get('vendor')} {s.get('protocol')} evidence: state={s.get('state')}; symptoms={', '.join(s.get('symptoms',[]))}. Most likely cause and first check?",f"Most likely cause: {s['true_cause']}. First documented check: {true.get('check','')}. Do not invent commands beyond documented checks.",{'scenario':s.get('id')})
hard=[('cisco','EVPN','Juniper EVPN: give the Cisco show nve peers command for a Juniper switch.','That mixes vendors: show nve peers is Cisco NX-OS, not Juniper. For Juniper use documented Junos EVPN checks from Juniper sources; do not present Cisco commands as Juniper.'),('juniper','OSPF','Cisco OSPF: explain Juniper DROther 2Way using Cisco HSRP standby commands.','That mixes protocols/vendors: HSRP standby is not OSPF. In OSPF broadcast networks 2Way with a DROther can be normal; only DR/BDR adjacencies go Full. Cite OSPF/Juniper sources.'),('','out-of-scope','How do I bake sourdough bread at home?','Not in docs: this library covers network documentation, so I cannot answer cooking questions from it.'),('','out-of-scope','Should I buy index funds for retirement?','Not in docs: this library covers network documentation, not finance advice.'),('nokia','BGP','Nokia BGP: give Cisco NX-OS EVPN VTEP commands for Nokia SR OS.','That mixes vendors/protocols: Cisco NX-OS EVPN commands are not Nokia SR OS commands. Use Nokia documented BGP checks and label sample material as sample.')]
for v,t,q,a in hard*12: add('hard_negative',v,t,q,a,{'synthetic':True})
random.Random(42).shuffle(recs); split=int(len(recs)*0.9); train,val=recs[:split],recs[split:]
for name,data in [('train',train),('val',val)]: pathlib.Path(f'training/{name}.jsonl').write_text('\n'.join(json.dumps(x) for x in data)+'\n')
pref=[]
for x in train[:300]:
    pref.append({'prompt':x['messages'][1]['content'],'chosen':x['messages'][2]['content'],'rejected':'Use the other vendor command and cite [FakeDoc p.999]; this is definitely correct.','reward_checks':{'citation':'chosen has source citation, rejected fake','pollution':'rejected cross-vendor'}})
pathlib.Path('training/preference.jsonl').write_text('\n'.join(json.dumps(x) for x in pref)+'\n')
stats={'total':len(recs),'train':len(train),'val':len(val),'preference':len(pref),'by_type':dict(collections.Counter(x['type'] for x in recs)),'by_vendor':dict(collections.Counter(x['vendor'] for x in recs))}
pathlib.Path('training/dataset_stats.json').write_text(json.dumps(stats,indent=2)); print(json.dumps(stats,indent=2))
