"""项目9知识库：兼容原始 [分类|关键词] 内容 格式，支持持久编辑。"""
from __future__ import annotations
import json
import hashlib
import re
import threading
import uuid
from pathlib import Path
from difflib import SequenceMatcher

BASE = Path(__file__).resolve().parent
DATA = BASE / 'data'
SOURCE = DATA / '智慧城市知识库.txt'
DB = DATA / 'knowledge.json'
LOCK = threading.RLock()
SYNONYMS = {
    '办理':['申请','办','怎么办','如何办'], '查询':['查','看','怎么查','如何查'],
    '票价':['价格','多少钱','费用','收费'], '开放时间':['营业时间','开门时间','什么时候开'],
    '缴费':['交费','付费','缴纳'], '地铁':['轨道交通','城铁'],
    '公交':['公共汽车','巴士'], '图书馆':['书馆'],
    '营业执照':['开公司','工商注册','注册企业'], '公积金':['住房公积金'],
    '景点':['好玩的','旅游','游玩'], '医保':['医疗保险'],
    '停车':['停车场','车位'], '电话':['热线','号码'],
}
PATTERN = re.compile(r'^\[([^|\]\n]+)\|([^\]\n]+)\]\s*(.+)$')


def parse_text(text: str):
    items=[]
    for line in text.splitlines():
        line=line.strip()
        if not line or line.startswith('#'): continue
        m=PATTERN.match(line)
        if m:
            cat, word, content=(v.strip() for v in m.groups())
            if cat and word and content:
                items.append({'id': hashlib.sha1((cat+'\0'+word+'\0'+content).encode('utf-8')).hexdigest()[:12], 'category':cat, 'keyword':word, 'content':content})
    return items


def _atomic_save(items):
    DATA.mkdir(parents=True, exist_ok=True)
    temp=DB.with_suffix('.tmp')
    temp.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding='utf-8')
    temp.replace(DB)


def get_all():
    with LOCK:
        if DB.exists():
            try:
                data=json.loads(DB.read_text(encoding='utf-8'))
                if isinstance(data,list): return data
            except (ValueError, OSError): pass
        return parse_text(SOURCE.read_text(encoding='utf-8'))


def categories(items=None):
    counts={}
    for item in items if items is not None else get_all():
        counts[item['category']]=counts.get(item['category'],0)+1
    return [{'name':k,'count':v} for k,v in counts.items()]


def create(category,keyword,content):
    with LOCK:
        items=get_all()
        entry={'id':uuid.uuid4().hex[:12], 'category':category.strip(),'keyword':keyword.strip(),'content':content.strip()}
        items.append(entry)
        _atomic_save(items)
        return entry


def update(item_id, category, keyword, content):
    with LOCK:
        items=get_all()
        for item in items:
            if item['id']==item_id:
                item.update(category=category.strip(),keyword=keyword.strip(),content=content.strip())
                _atomic_save(items)
                return item
    return None


def delete(item_id):
    with LOCK:
        items=get_all()
        new=[x for x in items if x['id']!=item_id]
        if len(new)==len(items): return False
        _atomic_save(new)
        return True


def restore():
    with LOCK:
        items=parse_text(SOURCE.read_text(encoding='utf-8'))
        _atomic_save(items)
        return len(items)


def import_text(text, mode='merge'):
    loaded=parse_text(text)
    if not loaded: raise ValueError('没有识别到有效知识条目，请使用 [分类|关键词] 内容 格式')
    with LOCK:
        if mode=='replace': items=[]
        elif mode=='merge': items=get_all()
        else: raise ValueError('mode 必须为 merge 或 replace')
        seen={(x['category'],x['keyword'],x['content']) for x in items}
        added=0
        for row in loaded:
            key=(row['category'],row['keyword'],row['content'])
            if key not in seen:
                items.append(row); seen.add(key); added+=1
        _atomic_save(items)
        return {'parsed':len(loaded),'added':added,'total':len(items)}


def export_text():
    entries=get_all(); chunks=['# 南京智慧城市知识库 - CityMind 导出','# 格式：[分类|关键词] 内容','']
    prev=None
    for e in entries:
        if prev!=e['category']:
            chunks.extend(['',f"# ===== {e['category']} ====="]); prev=e['category']
        chunks.append(f"[{e['category']}|{e['keyword']}] {e['content']}")
    return '\n'.join(chunks)+'\n'


def search(question: str, limit=5):
    """借鉴 Notebook 的四级检索规则，并修复模糊匹配与同义词匹配缺陷。

    得分为启发式排序分数，并非可信度；匹配不到时宁可不显示无关来源。
    """
    q=re.sub(r'\s+', '', question).lower()
    if not q: return []
    stopwords={'南京','城市','服务','咨询','问题','相关','如何','怎么','什么','多少',
               '一下','请问','帮我','一个','了解','办理','我们','哪些','信息','目前','那个'}
    matches=[]
    for item in get_all():
        keyword=item['keyword'].lower();cat=item['category'].lower()
        score=0;how=''
        if keyword in q:
            score=100;how='精确匹配'
        else:
            chunks={chunk for chunk in _segments(keyword) if chunk not in stopwords}
            hits={chunk for chunk in chunks if chunk in q}
            if len(keyword)>=2 and (q in keyword and len(q)>1):
                score=84;how='模糊匹配'
            elif hits:
                score=min(94,74+min(3,len(hits))*4)
                how='模糊匹配'
            else:
                ratio=SequenceMatcher(None,keyword,q).ratio()
                if ratio>=.67:
                    score=65;how='相似匹配'
            for anchor,syns in SYNONYMS.items():
                forms=[anchor,*syns]
                if any(x in keyword for x in forms) and any(x in q for x in forms):
                    # Prioritize the right topic: "票价" + "怎么收费" should not
                    # score equally with unrelated "地铁线路" just because of 地铁.
                    exact_anchor = anchor in keyword and any(s in q for s in syns)
                    proposed = 89 if exact_anchor else 76
                    if score < proposed: score=proposed; how='同义词匹配'
            if score==0 and (cat in q or any(x in q for x in _segments(cat) if len(x)>1 and x not in stopwords)):
                score=38;how='分类匹配'
            if score==0:
                # 只让相对有区分度的连续语段命中正文，不能用“南京”“怎么”等通用词召回无关文档。
                content=item['content'].lower()
                evidence={t for t in _segments(q) if len(t)>=2 and t not in stopwords and t in content}
                if len(evidence)>=3:
                    score=30;how='内容匹配'
        if score>0:
            # 用户明确说“旅游”时优先检索旅游服务类别；兼顾同时问“美食”和“景点”。
            if ('旅游' in q and '旅游' in cat) or ('政务' in q and '政务' in cat):
                score=min(100,score+9)
            matches.append({**item,'score':score,'match_type':how})
        ranked=sorted(matches,key=lambda e:(-e['score'],-len(e['keyword'])))
    if ranked:
        peak=ranked[0]['score']
        # A precise match must not be polluted by loosely related documents.
        # Multiple exact matches are still preserved for multi-part questions.
        if peak >= 95:
            # Explicit multiple intents (e.g. 美食和景点) retain secondary matches.
            multi_intent=any(x in q for x in ('和','以及','与','同时','还有','并且'))
            floor=max(85,peak-12) if multi_intent else 95
            ranked=[item for item in ranked if item['score'] >= floor]
        elif peak >= 85:
            ranked=[item for item in ranked if item['score'] >= peak - 9]
    return ranked[:limit]


def _segments(word):
    # 二字/三字滑动片段，在中文口语中对“地铁票价”“地铁多少钱”有一定召回。
    for n in (3,2):
        for i in range(max(0,len(word)-n+1)):
            yield word[i:i+n]
