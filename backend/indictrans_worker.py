"""Run in an isolated Linux/WSL environment; only local model files are loaded."""
import os, sys, json, contextlib
from pathlib import Path
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_DATASETS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',TOKENIZERS_PARALLELISM='false')
CODES={'en':'eng_Latn','bn':'ben_Beng','hi':'hin_Deva'}
def main():
    req=json.load(sys.stdin); root=Path(sys.argv[1]); src=req['source']; tgt=req['target']; texts=req['texts']
    if src not in CODES or tgt not in CODES or src==tgt or (src!='en' and tgt!='en'): raise ValueError('Unsupported direction')
    folder=root/'models'/'translation'/('indictrans2-en-indic-dist-200M' if src=='en' else 'indictrans2-indic-en-dist-200M')
    if not (folder/'config.json').is_file(): raise FileNotFoundError(str(folder))
    # Model repository includes custom code. Only use reviewed official local snapshots.
    with contextlib.redirect_stdout(sys.stderr):
        import torch
        from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
        from IndicTransToolkit.processor import IndicProcessor
        torch.set_num_threads(min(4,os.cpu_count() or 1))
        tok=AutoTokenizer.from_pretrained(str(folder),trust_remote_code=True,local_files_only=True)
        model=AutoModelForSeq2SeqLM.from_pretrained(str(folder),trust_remote_code=True,local_files_only=True).to('cpu').eval()
        proc=IndicProcessor(inference=True); outputs=[]
        for i in range(0,len(texts),4):
            batch=texts[i:i+4]
            prepared=proc.preprocess_batch(batch,src_lang=CODES[src],tgt_lang=CODES[tgt])
            inputs=tok(prepared,padding=True,truncation=False,return_tensors='pt')
            if inputs['input_ids'].shape[1]>256: raise ValueError('Source too long; split sentence')
            with torch.inference_mode(): generated=model.generate(**inputs,num_beams=4,max_new_tokens=256,do_sample=False)
            if generated.shape[1]>=257: raise ValueError('Possible truncated translation')
            decoded=tok.batch_decode(generated,skip_special_tokens=True,clean_up_tokenization_spaces=True)
            outputs.extend(proc.postprocess_batch(decoded,lang=CODES[tgt]))
    print(json.dumps({'translations':outputs},ensure_ascii=False))
if __name__=='__main__': main()
