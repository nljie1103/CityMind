"""惰性载入 Qwen2.5，流式生成，使用 HF 官方源和本地缓存。"""
from __future__ import annotations
import threading
import time
from copy import deepcopy
from pathlib import Path
from typing import Optional

DEFAULT_MODEL='Qwen/Qwen2.5-0.5B-Instruct'

class QwenEngine:
    def __init__(self):
        self.model=None; self.tokenizer=None; self.torch=None
        self.device='unknown';self.model_id=DEFAULT_MODEL
        self.state='idle';self.error=None;self.loaded_at=None
        self.lock=threading.RLock();self.generation_lock=threading.Lock()

    def status(self):
        return {'state':self.state,'model':self.model_id,'device':self.device,'error':self.error,'loaded_at':self.loaded_at}

    def load(self,model_id=DEFAULT_MODEL):
        with self.lock:
            if self.state=='ready' and self.model_id==model_id: return
            self.state='loading';self.error=None;self.model_id=model_id
            try:
                import torch
                from transformers import AutoTokenizer, AutoModelForCausalLM
                self.device='cuda' if torch.cuda.is_available() else 'cpu'
                self.tokenizer=AutoTokenizer.from_pretrained(model_id,trust_remote_code=False)
                self.model=AutoModelForCausalLM.from_pretrained(model_id,trust_remote_code=False)
                self.model.to(self.device).eval()
                self.torch=torch
                self.state='ready';self.loaded_at=time.time()
            except Exception as exc:
                self.state='error';self.error=f'{type(exc).__name__}: {exc}'
                self.model=None;self.tokenizer=None
                raise

    def stream(self,prompt, *, model_id=DEFAULT_MODEL,max_new_tokens=200,temperature=.3,top_p=.85,top_k=50,stop_event:Optional[threading.Event]=None):
        self.load(model_id)
        from transformers import TextIteratorStreamer, StoppingCriteria, StoppingCriteriaList
        engine=self
        event=stop_event or threading.Event()
        class CancelIfRequested(StoppingCriteria):
            def __call__(self,input_ids,scores,**kwargs):
                return event.is_set()
        with self.generation_lock:
            toks=self.tokenizer(prompt,return_tensors='pt').to(self.device)
            streamer=TextIteratorStreamer(self.tokenizer,skip_prompt=True,skip_special_tokens=True,
                                          clean_up_tokenization_spaces=False,timeout=120)
            opts=dict(**toks,streamer=streamer,max_new_tokens=max_new_tokens,
                do_sample=True,temperature=temperature,top_p=top_p,top_k=top_k,
                pad_token_id=self.tokenizer.eos_token_id,
                stopping_criteria=StoppingCriteriaList([CancelIfRequested()]))
            # 清理模型默认配置中可能存在的 max_length=20，避免与 max_new_tokens 冲突。
            cfg=deepcopy(self.model.generation_config)
            cfg.max_length=None
            cfg.max_new_tokens=max_new_tokens
            cfg.do_sample=True;cfg.temperature=temperature;cfg.top_p=top_p;cfg.top_k=top_k
            for key in ('max_new_tokens','do_sample','temperature','top_p','top_k'):
                opts.pop(key,None)
            opts['generation_config']=cfg
            errors=[]
            def worker():
                try:
                    with self.torch.inference_mode():self.model.generate(**opts)
                except Exception as exc:errors.append(exc)
                finally:
                    # TextIteratorStreamer receives end() normally; force termination if worker failed.
                    if errors:
                        try:streamer.end()
                        except Exception:pass
            thread=threading.Thread(target=worker,daemon=True)
            thread.start()
            chunks=[]
            try:
                for chunk in streamer:
                    chunks.append(chunk)
                    if chunk:yield chunk
                    if event.is_set():break
            finally:
                if event.is_set(): thread.join(timeout=1)
            if errors:raise errors[0]

ENGINE=QwenEngine()
