import argparse,json,pathlib,time,random,os
import torch
from transformers import AutoModelForCausalLM,AutoTokenizer
from peft import LoraConfig,get_peft_model
ap=argparse.ArgumentParser(); ap.add_argument('--model',required=True); ap.add_argument('--out',required=True); ap.add_argument('--steps',type=int,default=120); ap.add_argument('--lr',type=float,default=1e-4); ap.add_argument('--seed',type=int,default=42); a=ap.parse_args()
torch.manual_seed(a.seed); random.seed(a.seed); start=time.time()
tok=AutoTokenizer.from_pretrained(a.model); tok.pad_token=tok.eos_token
model=AutoModelForCausalLM.from_pretrained(a.model,dtype=torch.float32)
model.config.use_cache=False
cfg=LoraConfig(r=8,lora_alpha=16,lora_dropout=0.05,target_modules=['q_proj','k_proj','v_proj','o_proj'],task_type='CAUSAL_LM')
model=get_peft_model(model,cfg); model.print_trainable_parameters()
data=[json.loads(l) for l in pathlib.Path('training/train.jsonl').read_text().splitlines()]; random.Random(a.seed).shuffle(data)
opt=torch.optim.AdamW([p for p in model.parameters() if p.requires_grad],lr=a.lr)
losses=[]; model.train()
for step in range(a.steps):
    x=data[step%len(data)]; msgs=x['messages']
    prompt=tok.apply_chat_template(msgs[:2],tokenize=False,add_generation_prompt=True)
    full=prompt+msgs[2]['content']+tok.eos_token
    enc=tok(full,truncation=True,max_length=512,return_tensors='pt'); plen=len(tok(prompt,truncation=True,max_length=512)['input_ids'])
    labels=enc['input_ids'].clone(); labels[0,:plen]=-100
    out=model(input_ids=enc['input_ids'],attention_mask=enc['attention_mask'],labels=labels)
    out.loss.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(),1.0); opt.step(); opt.zero_grad()
    losses.append(round(float(out.loss),4))
    if step%10==0 or step==a.steps-1: print(step,losses[-1],'elapsed',round(time.time()-start,1),flush=True)
outdir=pathlib.Path(a.out); outdir.mkdir(parents=True,exist_ok=True); model.save_pretrained(outdir); tok.save_pretrained(outdir)
meta={'base_model':a.model,'steps':a.steps,'lr':a.lr,'seed':a.seed,'losses':losses,'first_loss':losses[0],'last_loss':losses[-1],'mean_last10':sum(losses[-10:])/len(losses[-10:]),'seconds':round(time.time()-start,1),'device':'cpu','lora':{'r':8,'alpha':16,'dropout':0.05,'targets':sorted(cfg.target_modules)}}
(outdir/'training_meta.json').write_text(json.dumps(meta,indent=2)); print(json.dumps(meta,indent=2))
