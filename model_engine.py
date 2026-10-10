"""Lazy local Qwen inference using the model's native chat template.

CityMind 1.1: chat-role safe; guard against generated fake conversation turns.
"""
from __future__ import annotations
import re
import threading
import time
from copy import deepcopy
from typing import Optional

DEFAULT_MODEL = 'Qwen/Qwen2.5-0.5B-Instruct'

# Extra guard for small models that may try to fabricate the next speaker's turn.
# A Qwen chat template is still the primary protection, not these heuristics.
NEXT_TURN = re.compile(
    r'(?im)^\s*(?:用户|客服|助手|assistant|user|human)\s*[:：]|<\|im_start\|>|<\|im_end\|>'
)


def safe_stream(chunks, stop_event=None, hold_back=24):
    """Stream visible answer text, never emitting an invented next chat turn.

    Reserve a small tail so a role delimiter split across streamer chunks can
    be recognized *before* it reaches the browser.
    """
    pending = ''
    for chunk in chunks:
        if stop_event is not None and stop_event.is_set():
            return
        pending += chunk
        boundary = NEXT_TURN.search(pending)
        if boundary:
            prefix = pending[:boundary.start()]
            if prefix:
                yield prefix
            if stop_event is not None:
                stop_event.set()
            return
        if len(pending) > hold_back:
            text, pending = pending[:-hold_back], pending[-hold_back:]
            if text:
                yield text
    if pending:
        boundary = NEXT_TURN.search(pending)
        text = pending[:boundary.start()] if boundary else pending
        if text:
            yield text


class QwenEngine:
    def __init__(self):
        self.model = None
        self.tokenizer = None
        self.torch = None
        self.device = 'unknown'
        self.model_id = DEFAULT_MODEL
        self.state = 'idle'
        self.error = None
        self.loaded_at = None
        self.lock = threading.RLock()
        self.generation_lock = threading.Lock()

    def status(self):
        return {'state':self.state,'model':self.model_id,'device':self.device,
                'error':self.error,'loaded_at':self.loaded_at}

    def load(self, model_id=DEFAULT_MODEL):
        with self.lock:
            if self.state == 'ready' and self.model_id == model_id:
                return
            self.state = 'loading'
            self.error = None
            self.model_id = model_id
            try:
                import torch
                from transformers import AutoTokenizer, AutoModelForCausalLM
                self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
                self.tokenizer = AutoTokenizer.from_pretrained(model_id, trust_remote_code=False)
                self.model = AutoModelForCausalLM.from_pretrained(model_id, trust_remote_code=False)
                self.model.to(self.device).eval()
                self.torch = torch
                self.state = 'ready'
                self.loaded_at = time.time()
            except Exception as exc:
                self.state = 'error'
                self.error = f'{type(exc).__name__}: {exc}'
                self.model = None
                self.tokenizer = None
                raise

    def stream(self, messages, *, model_id=DEFAULT_MODEL, max_new_tokens=256,
               temperature=.3, top_p=.85, top_k=50,
               stop_event:Optional[threading.Event]=None):
        self.load(model_id)
        from transformers import TextIteratorStreamer, StoppingCriteria, StoppingCriteriaList
        event = stop_event or threading.Event()

        class CancelIfRequested(StoppingCriteria):
            def __call__(self, input_ids, scores, **kwargs):
                return event.is_set()

        with self.generation_lock:
            if not isinstance(messages,list) or not all(
                    isinstance(msg,dict) and msg.get('role') in ('system','user','assistant')
                    and isinstance(msg.get('content'),str) for msg in messages):
                raise ValueError('The model requires a list of system/user/assistant messages.')

            # Critical fix: Instruct models require role delimiters, not raw
            # "用户：...\n客服：" completion-style prompts.
            input_ids = self.tokenizer.apply_chat_template(
                messages, tokenize=True, add_generation_prompt=True, return_tensors='pt'
            ).to(self.device)
            attention_mask = self.torch.ones_like(input_ids)
            streamer = TextIteratorStreamer(
                self.tokenizer, skip_prompt=True, skip_special_tokens=True,
                clean_up_tokenization_spaces=False, timeout=120
            )

            # Deterministic, low-variance answers for the default customer service
            # settings; allow sampling for the model laboratory's higher temps.
            sample = float(temperature) > 0.35
            cfg = deepcopy(self.model.generation_config)
            cfg.max_length = None
            cfg.max_new_tokens = int(max_new_tokens)
            cfg.do_sample = sample
            cfg.repetition_penalty = 1.08
            if sample:
                cfg.temperature = float(temperature)
                cfg.top_p = float(top_p)
                cfg.top_k = int(top_k)
            else:
                # Neutral values prevent invalid or ignored sampling warnings.
                cfg.temperature = 1.0
                cfg.top_p = 1.0
                cfg.top_k = 50
            # Ensure that the assistant stops at Qwen's end-of-turn marker.
            im_end_id = self.tokenizer.convert_tokens_to_ids('<|im_end|>')
            eos_ids = [i for i in (self.tokenizer.eos_token_id, im_end_id)
                       if isinstance(i,int) and i >= 0]
            if eos_ids:
                cfg.eos_token_id = list(dict.fromkeys(eos_ids))

            opts = dict(input_ids=input_ids, attention_mask=attention_mask,
                        streamer=streamer, generation_config=cfg,
                        pad_token_id=self.tokenizer.eos_token_id,
                        stopping_criteria=StoppingCriteriaList([CancelIfRequested()]))
            errors = []
            def worker():
                try:
                    with self.torch.inference_mode():
                        self.model.generate(**opts)
                except Exception as exc:
                    errors.append(exc)
                finally:
                    if errors:
                        # Otherwise streamer consumers can hang after a worker exception.
                        try: streamer.end()
                        except Exception: pass
            thread = threading.Thread(target=worker,daemon=True)
            thread.start()
            try:
                for piece in safe_stream(streamer, stop_event=event):
                    if piece:
                        yield piece
            finally:
                if event.is_set():
                    thread.join(timeout=2)
            if errors:
                raise errors[0]

ENGINE = QwenEngine()
