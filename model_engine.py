"""CityMind Qwen 2.5 inference. Chat-templated, CPU-friendly and observable.

Uses only the documented model.generate() arguments rather than mutating
GenerationConfig.max_length. Designed to work with notebook Transformers v5.x.
"""
from __future__ import annotations
import re
import threading
import time
from typing import Optional

DEFAULT_MODEL = 'Qwen/Qwen2.5-0.5B-Instruct'

# Qwen's chat template is the primary defense against simulated new turns.
# This filter is a safety net for small models that still print speaker labels.
TURN_LABEL = re.compile(r'(?im)(?:(?<=\n)|\A)\s*(?:用户|客服|助手|assistant|user|human)\s*[:：]')
TURN_MARKER = re.compile(r'<\|im_(?:start|end)\|>')


def safe_stream(chunks, stop_event=None, hold_back=32):
    """Emit only this assistant's text, preserving output if it starts with '助手：'.

    Keep a buffer so delimiters split between streaming chunks are never shown.
    If a role label starts the *first* line, strip that label rather than
    stopping and incorrectly returning an empty answer.
    """
    pending = ''
    emitted = False
    beginning = True
    for chunk in chunks:
        if stop_event is not None and stop_event.is_set():
            return
        pending += str(chunk)
        while True:
            marker = TURN_MARKER.search(pending)
            label = TURN_LABEL.search(pending)
            candidates = [x for x in (marker, label) if x is not None]
            found = min(candidates, key=lambda x:x.start()) if candidates else None
            if not found:
                break
            prefix = pending[:found.start()]
            # Only strip an initial assistant prefix. An initial '用户：' means
            # the model is hallucinating a new user and should be stopped.
            if (beginning and not prefix.strip() and label is not None
                    and found.start() == label.start()):
                role = pending[found.start():found.end()].strip().split(':')[0].split('：')[0].lower()
                if role in ('客服', '助手', 'assistant'):
                    pending = pending[found.end():]
                    continue
            if prefix:
                yield prefix
                emitted = True
            if stop_event is not None:
                stop_event.set()
            return
        if len(pending) > hold_back:
            visible, pending = pending[:-hold_back], pending[-hold_back:]
            if visible:
                emitted = True
                beginning = False
                yield visible
    if pending:
        match = TURN_MARKER.search(pending) or TURN_LABEL.search(pending)
        if match:
            prefix = pending[:match.start()]
            if not emitted and not prefix.strip() and TURN_LABEL.match(pending):
                role = pending[match.start():match.end()].strip().split(':')[0].split('：')[0].lower()
                if role in ('客服', '助手', 'assistant'):
                    # If this was the only label, return empty rather than bogus text.
                    rest = pending[match.end():]
                    more = TURN_LABEL.search(rest) or TURN_MARKER.search(rest)
                    if rest[:more.start() if more else len(rest)]:
                        yield rest[:more.start() if more else len(rest)]
                    return
            if prefix:
                yield prefix
        else:
            yield pending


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
        return {'state': self.state, 'model': self.model_id, 'device': self.device,
                'error': self.error, 'loaded_at': self.loaded_at}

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
                self.model = self.tokenizer = None
                raise

    def stream(self, messages, *, model_id=DEFAULT_MODEL, max_new_tokens=256,
               temperature=.3, top_p=.85, top_k=50,
               stop_event:Optional[threading.Event]=None):
        if not isinstance(messages,list) or not messages or not all(
                isinstance(msg,dict) and msg.get('role') in ('system','user','assistant')
                and isinstance(msg.get('content'),str) for msg in messages):
            raise ValueError('messages must contain system/user/assistant role and content.')
        self.load(model_id)
        from transformers import TextIteratorStreamer, StoppingCriteria, StoppingCriteriaList
        event = stop_event or threading.Event()

        with self.generation_lock:
            # Transformers versions differ in the object returned by
            # apply_chat_template(..., tokenize=True, return_tensors='pt').
            # v5.x can return a BatchEncoding instead of a Tensor. Decode the
            # chat template to a string first, then extract tensors explicitly
            # from the BatchEncoding returned by the tokenizer.
            chat_prompt = self.tokenizer.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True
            )
            if not isinstance(chat_prompt, str):
                raise TypeError('Qwen chat template must return text when tokenize=False.')
            encoded = self.tokenizer(
                chat_prompt, return_tensors='pt', add_special_tokens=False
            )
            try:
                input_ids = encoded['input_ids']
                attention_mask = encoded.get('attention_mask')
            except (KeyError, TypeError, AttributeError) as exc:
                raise TypeError('Tokenizer output must include input_ids tensor.') from exc
            if not isinstance(input_ids, self.torch.Tensor):
                raise TypeError('Tokenizer input_ids must be a PyTorch Tensor, not BatchEncoding.')
            if attention_mask is None:
                attention_mask = self.torch.ones_like(input_ids)
            if not isinstance(attention_mask, self.torch.Tensor):
                raise TypeError('Tokenizer attention_mask must be a PyTorch Tensor.')
            input_ids = input_ids.to(self.device)
            attention_mask = attention_mask.to(self.device)
            streamer = TextIteratorStreamer(
                self.tokenizer, skip_prompt=True, skip_special_tokens=True,
                clean_up_tokenization_spaces=False, timeout=300
            )
            class StopIfRequested(StoppingCriteria):
                def __call__(self, input_ids, scores, **kwargs):
                    return bool(event.is_set())

            sample = float(temperature) > .35
            # IMPORTANT: Do not manually set GenerationConfig.max_length=None.
            # In Transformers 5.x passing max_new_tokens to generate() is enough.
            opts = {
                'input_ids': input_ids,
                'attention_mask': attention_mask,
                'streamer': streamer,
                'max_new_tokens': int(max_new_tokens),
                'do_sample': sample,
                'repetition_penalty': 1.08,
                'pad_token_id': self.tokenizer.eos_token_id,
                'stopping_criteria': StoppingCriteriaList([StopIfRequested()]),
            }
            if sample:
                opts.update(temperature=float(temperature), top_p=float(top_p), top_k=int(top_k))
            im_end_id = self.tokenizer.convert_tokens_to_ids('<|im_end|>')
            eos_ids = [i for i in (self.tokenizer.eos_token_id, im_end_id)
                       if isinstance(i,int) and i>=0]
            if eos_ids:
                opts['eos_token_id'] = list(dict.fromkeys(eos_ids))

            errors = []
            def worker():
                try:
                    with self.torch.inference_mode():
                        self.model.generate(**opts)
                except BaseException as exc:
                    errors.append(exc)
                finally:
                    if errors:
                        # Wake consumers when generate() raises before streamer.end().
                        try: streamer.end()
                        except Exception: pass
            thread = threading.Thread(target=worker, daemon=True)
            thread.start()
            count = 0
            try:
                for piece in safe_stream(streamer, stop_event=event):
                    if piece:
                        count += len(piece)
                        yield piece
            finally:
                if thread.is_alive():
                    event.set()
                    thread.join(timeout=2)
            if errors:
                raise errors[0]
            if count == 0 and not event.is_set():
                raise RuntimeError('模型没有产生可显示的文本；请尝试提高生成 Token 上限或调整提示词。')

ENGINE = QwenEngine()
