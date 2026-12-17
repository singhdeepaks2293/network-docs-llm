import urllib.request,hashlib,json,time,pathlib,re
OUT=pathlib.Path('training/raw_internet'); OUT.mkdir(parents=True,exist_ok=True)
SOURCES=[]
for n,topic in [(4271,'BGP'),(2328,'OSPF'),(7432,'EVPN'),(7348,'VXLAN'),(5798,'VRRP'),(4364,'BGP-MPLS-VPN'),(4760,'BGP-multiprotocol'),(5880,'BFD'),(3107,'BGP-labels'),(8365,'OSPFv3')]:
    SOURCES.append((f'rfc{n}','ietf',topic,f'https://www.rfc-editor.org/rfc/rfc{n}.txt','IETF RFC, public; keep local, cite RFC'))
SOURCES += [
 ('juniper-ospf','juniper','OSPF','https://www.juniper.net/documentation/us/en/software/junos/ospf/ospf.pdf','public vendor docs; keep local'),
 ('juniper-bgp','juniper','BGP','https://www.juniper.net/documentation/us/en/software/junos/bgp/bgp.pdf','public vendor docs; keep local'),
 ('juniper-evpn','juniper','EVPN','https://www.juniper.net/documentation/us/en/software/junos/evpn/evpn.pdf','public vendor docs; keep local'),
 ('arista-bgp','arista','BGP','https://www.arista.com/en/um-eos/eos-border-gateway-protocol-bgp','public vendor docs; keep local'),
 ('arista-evpn','arista','EVPN','https://www.arista.com/en/um-eos/eos-evpn-overview','public vendor docs; keep local'),
 ('cisco-evpn','cisco','EVPN','https://www.cisco.com/c/en/us/td/docs/switches/datacenter/nexus9000/sw/10-x/layer-2-switching/configuration/guide/b-cisco-nexus-9000-series-nx-os-layer-2-switching-configuration-guide-102x/configuring-vxlan-bgp-evpn.html','public vendor docs; keep local'),
 ('fortinet-bgp','fortinet','BGP','https://docs.fortinet.com/document/fortigate/7.4.0/administration-guide/330779/bgp','public vendor docs; keep local'),
 ('paloalto-bgp','paloalto','BGP','https://docs.paloaltonetworks.com/pan-os/11-1/pan-os-networking-admin/bgp','public vendor docs; keep local'),
 ('nokia-bgp','nokia','BGP','https://documentation.nokia.com/html/0_additional_information/93-0078-HTML/7750_SR_OS_Routing_Protocols_Guide/bgp.html','public vendor docs; keep local'),
]
manifest=[]
for name,vendor,topic,url,note in SOURCES:
    rec={'name':name,'vendor':vendor,'topic':topic,'url':url,'licence_note':note,'fetched_at':time.strftime('%Y-%m-%dT%H:%M:%S')}
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'network-docs-rag-local-training/1.0 (rate-limited; contact local admin)'})
        with urllib.request.urlopen(req,timeout=30) as r: data=r.read(3_000_000); rec['status']=r.status; rec['final_url']=r.geturl(); rec['content_type']=r.headers.get('Content-Type','')
        ext='.txt' if url.endswith('.txt') else '.pdf' if url.endswith('.pdf') else '.html'; path=OUT/(name+ext); path.write_bytes(data)
        rec.update(file=str(path),bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),ok=len(data)>2000)
    except Exception as e: rec.update(ok=False,error=str(e)[:240])
    manifest.append(rec); print(rec['name'],rec.get('ok'),rec.get('bytes'),rec.get('error','')); time.sleep(1.0)
pathlib.Path('training/provenance_manifest.json').write_text(json.dumps(manifest,indent=2))
print('fetched',sum(1 for m in manifest if m.get('ok')),'/',len(manifest),'bytes',sum(m.get('bytes',0) for m in manifest))
