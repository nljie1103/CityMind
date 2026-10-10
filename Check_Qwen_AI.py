"""Run from the same Python environment as CityMind. Prints the actual traceback."""
from __future__ import annotations
import sys
import traceback
from pathlib import Path

print('=' * 64)
print('CITYMIND QWEN AI DIAGNOSTIC v1.5')
print('Python:', sys.executable)
print('Version:', sys.version)
print('Working dir:', Path.cwd())
print('=' * 64)
try:
    import torch
    import transformers
    print('PyTorch:', torch.__version__)
    print('Transformers:', transformers.__version__)
    print('CUDA:', torch.cuda.is_available())
    from model_engine import ENGINE
    print('Loading Qwen2.5 ...', flush=True)
    ENGINE.load()
    print('Loaded:', ENGINE.status(), flush=True)
    messages=[
        {'role':'system','content':'你是智慧城市客服，用中文简短准确地回答。'},
        {'role':'user','content':'你好，请用一句话介绍南京。'}
    ]
    print('Generating (may take some time on CPU):', flush=True)
    output=''.join(ENGINE.stream(messages, max_new_tokens=48))
    print('Model answer:', repr(output))
    if not output.strip():
        raise RuntimeError('Generation returned empty text')
    print('[PASS] Actual Qwen model loaded and generated a response.')
except BaseException:
    print('[FAIL] Qwen inference encountered an exception:')
    traceback.print_exc()
    sys.exit(1)
