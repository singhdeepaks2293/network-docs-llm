import argparse,torch
from transformers import AutoModelForCausalLM,AutoTokenizer
from peft import PeftModel
ap=argparse.ArgumentParser(); ap.add_argument('--base',required=True); ap.add_argument('--adapter',required=True); ap.add_argument('--out',required=True); a=ap.parse_args()
base=AutoModelForCausalLM.from_pretrained(a.base,dtype=torch.float16); model=PeftModel.from_pretrained(base,a.adapter); model=model.merge_and_unload(); model.save_pretrained(a.out,safe_serialization=True); AutoTokenizer.from_pretrained(a.base).save_pretrained(a.out); print('merged',a.out)
