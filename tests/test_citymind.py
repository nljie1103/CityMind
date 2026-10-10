"""Offline regression tests for Qwen tokenizer tensors and all chat modes.

Execute from project root:
    python -m unittest discover -s tests -v
The model and tokenizer are simulated; these tests do NOT download any weights.
"""
import importlib
import json
import queue
import sys
import threading
import unittest
from pathlib import Path
from types import ModuleType
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import torch


class FakeBatchEncoding(dict):
    """Matches Transformers' BatchEncoding shape; not itself a Tensor."""
    def to(self, device):
        return self


class FakeTokenizer:
    eos_token_id = 2

    def __init__(self, with_mask=True):
        self.with_mask = with_mask
        self.calls = []

    def apply_chat_template(self, messages, *, tokenize, add_generation_prompt):
        self.calls.append(('template', tokenize))
        assert add_generation_prompt
        if tokenize:
            return FakeBatchEncoding(input_ids=torch.tensor([[3, 5, 8]]))
        return '<|im_start|>user\n测试<|im_end|>\n<|im_start|>assistant\n'

    def __call__(self, text, *, return_tensors, add_special_tokens):
        self.calls.append(('tokenize', return_tensors, add_special_tokens))
        assert isinstance(text, str)
        assert return_tensors == 'pt'
        assert add_special_tokens is False
        out = FakeBatchEncoding(input_ids=torch.tensor([[3, 5, 8]], dtype=torch.long))
        if self.with_mask:
            out['attention_mask'] = torch.tensor([[1, 1, 1]], dtype=torch.long)
        return out

    def convert_tokens_to_ids(self, token):
        return 4 if token == '<|im_end|>' else 2


class FakeModel:
    def __init__(self):
        self.called = False
        self.kwargs = None

    def generate(self, **kwargs):
        self.called = True
        self.kwargs = kwargs
        assert isinstance(kwargs['input_ids'], torch.Tensor), type(kwargs['input_ids'])
        assert isinstance(kwargs['attention_mask'], torch.Tensor), type(kwargs['attention_mask'])
        assert kwargs['input_ids'].shape == kwargs['attention_mask'].shape
        kwargs['streamer'].send('南京地铁起步价为2元，请以官方信息为准。')
        kwargs['streamer'].end()


class FakeStreamer:
    def __init__(self, tokenizer, **kwargs):
        self.q = queue.Queue()

    def send(self, text):
        self.q.put(text)

    def end(self):
        self.q.put(None)

    def __iter__(self):
        while True:
            text = self.q.get(timeout=5)
            if text is None:
                return
            yield text


class FakeStoppingCriteria:
    pass


class FakeStoppingCriteriaList(list):
    pass


class EngineRegressionTests(unittest.TestCase):
    def setUp(self):
        import model_engine
        self.model_engine = model_engine
        self.fake_transformers = ModuleType('transformers')
        self.fake_transformers.TextIteratorStreamer = FakeStreamer
        self.fake_transformers.StoppingCriteria = FakeStoppingCriteria
        self.fake_transformers.StoppingCriteriaList = FakeStoppingCriteriaList
        self.module_patch = patch.dict(sys.modules, {'transformers': self.fake_transformers})
        self.module_patch.start()

    def tearDown(self):
        self.module_patch.stop()

    def make_engine(self, with_mask=True):
        engine = self.model_engine.QwenEngine()
        engine.tokenizer = FakeTokenizer(with_mask=with_mask)
        engine.model = FakeModel()
        engine.torch = torch
        engine.device = 'cpu'
        engine.state = 'ready'
        engine.model_id = self.model_engine.DEFAULT_MODEL
        return engine

    def test_batchencoding_is_converted_to_tensor(self):
        engine = self.make_engine()
        text = ''.join(engine.stream([{'role': 'user', 'content': '票价？'}]))
        self.assertTrue(engine.model.called)
        self.assertIsInstance(engine.model.kwargs['input_ids'], torch.Tensor)
        self.assertIsInstance(engine.model.kwargs['attention_mask'], torch.Tensor)
        self.assertIn('2元', text)
        self.assertEqual(engine.tokenizer.calls, [('template', False), ('tokenize', 'pt', False)])

    def test_missing_attention_mask_fallback_uses_tensor(self):
        engine = self.make_engine(with_mask=False)
        text = ''.join(engine.stream([{'role': 'user', 'content': '票价？'}]))
        self.assertTrue(engine.model.called)
        self.assertTrue(torch.equal(engine.model.kwargs['attention_mask'], torch.ones((1, 3), dtype=torch.long)))
        self.assertIn('2元', text)

    def test_initial_assistant_label_removed_not_entire_response(self):
        raw = ['助手：南京地铁', '起步价2元。\n用户：再问一次']
        text = ''.join(self.model_engine.safe_stream(raw))
        self.assertIn('南京地铁', text)
        self.assertNotIn('用户：', text)


class ChatModesTests(unittest.TestCase):
    def setUp(self):
        import app
        self.appmod = app

    def test_pure_ai_has_no_false_knowledge_failure_message(self):
        settings = self.appmod.normalize({'use_knowledge': False})
        msgs = self.appmod.build_messages('你好', [], [], settings)
        self.assertEqual(msgs[-1]['content'], '你好')

    def test_knowledge_augmented_carries_reference(self):
        settings = self.appmod.normalize({'use_knowledge': True})
        msgs = self.appmod.build_messages('地铁票价多少', [{
            'category': '交通出行', 'keyword': '地铁票价', 'content': '起步价2元'
        }], [], settings)
        self.assertIn('起步价2元', msgs[-1]['content'])

    def test_both_ai_modes_stream_tokens_and_use_expected_context(self):
        from fastapi.testclient import TestClient
        class StubEngine:
            device = 'cpu'
            state = 'ready'
            def __init__(self): self.invocations = []
            def stream(self, messages, **kwargs):
                self.invocations.append(messages)
                yield '这是一次模拟AI回答。'
        mock_engine = StubEngine()
        with patch.object(self.appmod, 'ENGINE', mock_engine):
            with TestClient(self.appmod.app) as client:
                with_knowledge = client.post('/api/chat/stream', json={
                    'message': '南京地铁票价', 'mode': 'ai',
                    'settings': {'use_knowledge': True}, 'history': []
                })
                without_knowledge = client.post('/api/chat/stream', json={
                    'message': '南京地铁票价', 'mode': 'ai',
                    'settings': {'use_knowledge': False}, 'history': []
                })
        self.assertEqual(with_knowledge.status_code, 200)
        self.assertEqual(without_knowledge.status_code, 200)
        self.assertIn('这是一次模拟AI回答', with_knowledge.text)
        self.assertIn('这是一次模拟AI回答', without_knowledge.text)
        self.assertEqual(len(mock_engine.invocations), 2)
        self.assertIn('【参考资料】', mock_engine.invocations[0][-1]['content'])
        self.assertEqual(mock_engine.invocations[1][-1]['content'], '南京地铁票价')

    def test_knowledge_only_does_not_call_model(self):
        from fastapi.testclient import TestClient
        from unittest.mock import MagicMock
        mock_engine = MagicMock()
        with patch.object(self.appmod, 'ENGINE', mock_engine):
            with TestClient(self.appmod.app) as client:
                resp = client.post('/api/chat/stream', json={
                    'message': '南京地铁票价', 'mode': 'knowledge', 'settings': {'use_knowledge': False}
                })
            self.assertEqual(resp.status_code, 200)
            self.assertIn('"type": "token"', resp.text)
            self.assertIn('地铁票价', resp.text)
            mock_engine.stream.assert_not_called()


if __name__ == '__main__':
    unittest.main()
