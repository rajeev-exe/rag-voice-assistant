"""Bounded external provider routing with explicit per-provider authorization."""
import json
import os
import re
import time
import requests
from .config import enabled
from .core import ANSWER_CONTEXT_CHARS
from .generate import SYSTEM, REFUSAL
from .excerpts import excerpts, terms

EVIDENCE_ONLY = 'Evidence-only mode. Read the retrieved passages below.'
DEFAULT_GEMINI_MODEL = 'gemini-3.8-flash'

def current_gemini_model():
    model = os.getenv('GEMINI_MODEL', '').strip()
    if model in {'', 'gemini-2.5-flash'}:
        return DEFAULT_GEMINI_MODEL
    return model

def provider_ready():
    if not enabled('ALLOW_EXTERNAL_INFERENCE'):
        return False
    return any(
        enabled(permission) and os.getenv(key)
        for permission, key in (
            ('ALLOW_GROQ', 'GROQ_API_KEY'),
            ('ALLOW_GEMINI', 'GEMINI_API_KEY'),
            ('ALLOW_OPENROUTER', 'OPENROUTER_API_KEY'),
        )
    )

def _answer_terms(text):
    words = terms(text)
    normalized = set()
    for word in words:
        if word.endswith('ies') and len(word) > 4:
            word = word[:-3] + 'y'
        elif word.endswith('ing') and len(word) > 5:
            word = word[:-3]
        elif word.endswith('ed') and len(word) > 4:
            word = word[:-2] + 'e'
        elif word.endswith('s') and len(word) > 4:
            word = word[:-1]
        normalized.add(word)
    return normalized


def answer(question, hits):
    result = generate_events(question, hits, streaming=False)
    try:
        next(result)
    except StopIteration as completed:
        return completed.value


def generate_events(question, hits, streaming=True, *, plain_comparison=False, general=False, allow_hosted=True):
    trace = {'requested_provider': 'groq', 'actual_provider': None, 'actual_model': None, 'attempts': [], 'fallback': True}
    if not hits and not (plain_comparison or general): return REFUSAL, trace
    remaining = ANSWER_CONTEXT_CHARS
    evidence = []
    for i, (chunk, _) in enumerate(hits, 1):
        if remaining <= 0: break
        text = chunk.text[:remaining]
        remaining -= len(text)
        evidence.append({'id': f'S{i}', 'source': chunk.source, 'page': chunk.page, 'section': chunk.section, 'headings':chunk.metadata.get('page_headings',[]), 'text': text})
    messages = [{'role':'system','content':SYSTEM}, {'role':'user','content':json.dumps({'question':question[:2000], 'evidence':evidence}, ensure_ascii=False)}]
    if general:
        messages = [{"role":"system","content":"You are RAG Bridge. Answer general questions briefly and honestly. You have no live data or browsing. Never invent current prices, news or sources. Do not cite uploaded documents or add [S#] markers."}, {"role":"user","content":question[:2000]}]
    if plain_comparison:
        messages = [{"role":"system","content":"Answer the synthetic benchmark question briefly from your own knowledge."},
                    {"role":"user","content":question}]
    providers = [
        ('groq','ALLOW_GROQ','GROQ_API_KEY','https://api.groq.com/openai/v1/chat/completions',os.getenv('GROQ_MODEL','openai/gpt-oss-20b')),
        ('gemini','ALLOW_GEMINI','GEMINI_API_KEY','',current_gemini_model()),
        ('openrouter','ALLOW_OPENROUTER','OPENROUTER_API_KEY','https://openrouter.ai/api/v1/chat/completions',os.getenv('OPENROUTER_MODEL','openrouter/free')),
    ]
    if not allow_hosted or not enabled('ALLOW_EXTERNAL_INFERENCE'): providers = []
    for name, permission, key_name, url, model in providers:
        if not enabled(permission) or not os.getenv(key_name): continue
        if name == 'groq' and model != 'openai/gpt-oss-20b':
            trace['attempts'].append({'provider':name,'error':'model_not_allowed'}); continue
        if name == 'openrouter' and model != 'openrouter/free' and not model.endswith(':free'):
            trace['attempts'].append({'provider':name,'error':'model_not_free'}); continue
        if name == 'gemini':
            url = f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'
            payload = {
                'systemInstruction': {'parts': [{'text': messages[0]['content']}]},
                'contents': [{'role':'user','parts':[{'text':messages[1]['content']}]}],
                'generationConfig': {'maxOutputTokens':800},
            }
            headers = {'x-goog-api-key': os.environ[key_name]}
        else:
            payload = {'model':model, 'messages':messages, 'max_tokens':800}
            if name == 'openrouter': payload['provider'] = {'max_price': {'prompt':0,'completion':0}}
            headers = {'Authorization':f'Bearer {os.environ[key_name]}'}
        start=time.perf_counter()
        try:
            if streaming and name != 'gemini':
                payload["stream"] = True
            response=requests.post(url, headers=headers, json=payload, timeout=30, **({"stream": True} if streaming and name != 'gemini' else {}))
            response.raise_for_status()
            if streaming and name != 'gemini':
                text = ""
                data = {}
                finished = False
                with response:
                    for line in response.iter_lines(chunk_size=1):
                        if time.perf_counter()-start > 60:
                            raise ValueError("Generation deadline exceeded")
                        if not line.startswith(b"data:"):
                            continue
                        raw = line[5:].strip()
                        if raw == b"[DONE]":
                            finished = True
                            break
                        event = json.loads(raw)
                        if event.get("model"):
                            data["model"] = event["model"]
                        choices = event.get("choices") or []
                        if choices:
                            delta = choices[0].get("delta", {}).get("content")
                            if delta:
                                timings = trace.setdefault("timings", {})
                                timings.setdefault("first_token_ms", round((time.perf_counter()-start)*1000,2))
                                text += delta
                                if re.search(r"[.!?](?:\s|$)", text):
                                    timings.setdefault("first_sentence_ms", round((time.perf_counter()-start)*1000,2))
                                if len(text) > 20000:
                                    raise ValueError("Response too long")
                                yield {"delta": delta}
                if not finished:
                    raise ValueError("Incomplete response")
            elif name == 'gemini':
                data=response.json()
                candidates=data.get('candidates') or []
                parts=candidates[0].get('content',{}).get('parts',[]) if candidates else []
                text=''.join(part.get('text','') for part in parts)
            else:
                data=response.json()
                text=data['choices'][0]['message']['content'] or ""
            if name == 'gemini' and data.get('modelVersion'):
                data['model'] = data['modelVersion']
            ids=re.findall(r'\[S(\d+)\]', text)
            if not (plain_comparison or general) and text.strip() != REFUSAL and (not ids or any(not 1 <= int(i) <= len(evidence) for i in ids)):
                trace["invalid_citations"] = True
                text=REFUSAL
            trace.update({'actual_provider':name, 'actual_model':data.get('model') or model, 'usage':data.get('usage') or data.get('usageMetadata'), 'fallback':False})
            trace['attempts'].append({'provider':name,'duration_ms':round((time.perf_counter()-start)*1000,1), 'status':'completed'})
            return text, trace
        except (requests.RequestException, ValueError, KeyError, TypeError, IndexError) as exc:
            if streaming:
                yield {"reset": True}
            status = getattr(getattr(exc,'response',None),'status_code',None)
            trace['attempts'].append({'provider':name,'duration_ms':round((time.perf_counter()-start)*1000,1),'error':f'http_{status}' if status else type(exc).__name__})
            # Authentication errors are not retried; another explicitly authorized provider may be tried.
    from .ollama import ready, complete
    if ready():
        start=time.perf_counter()
        try:
            text,model = complete(messages)
            ids=re.findall(r'\[S(\d+)\]',text)
            if not (general or plain_comparison) and text.strip()!=REFUSAL and (not ids or any(not 1<=int(i)<=len(evidence) for i in ids)):
                text=REFUSAL
                trace['invalid_citations']=True
            trace.update(actual_provider='ollama',actual_model=model,fallback=False)
            trace['attempts'].append({'provider':'ollama','status':'completed','duration_ms':round((time.perf_counter()-start)*1000,1)})
            return text,trace
        except (requests.RequestException,ValueError,KeyError,TypeError) as exc:
            trace['attempts'].append({'provider':'ollama','error':type(exc).__name__,'duration_ms':round((time.perf_counter()-start)*1000,1)})
    return EVIDENCE_ONLY, trace


def fallback_reason(trace):
    if trace['attempts']:
        return 'Evidence only · ' + ', '.join(
            f"{attempt['provider']} ({attempt['error']})" for attempt in trace['attempts'])
    if not enabled('ALLOW_EXTERNAL_INFERENCE'):
        return 'Evidence only · external inference is disabled.'
    reasons = []
    for name in ('GROQ', 'GEMINI', 'OPENROUTER'):
        if not enabled('ALLOW_' + name):
            reasons.append(name + ' authorization disabled')
        elif not os.getenv(name + '_API_KEY'):
            reasons.append(name + ' key missing')
    return 'Evidence only · ' + ', '.join(reasons)


def generation_reason(trace):
    """Safe reason codes; never expose exception bodies, headers or credentials."""
    attempts=trace.get('attempts',[])
    errors=[a.get('error','') for a in attempts]
    if any(e=='http_429' for e in errors):return 'provider_rate_limit','The provider reached its rate limit.'
    if any(e in {'http_404','model_not_allowed','model_not_free'} for e in errors):return 'model_unavailable','The configured model is unavailable or not allowed.'
    if any(e in {'ConnectionError','Timeout','ReadTimeout','ConnectTimeout','RequestException'} for e in errors):return 'network_failure','The generation service could not be reached.'
    if any(e in {'http_401','http_403'} for e in errors):return 'credentials_rejected','The provider rejected its configured credentials.'
    if errors:return 'provider_failure','The generation provider could not complete the request.'
    if not enabled('ALLOW_EXTERNAL_INFERENCE'):return 'external_inference_disabled','External inference is disabled.'
    if not enabled('GENERATION_FREE_VERIFIED'):return 'generation_disabled','Hosted generation is disabled by configuration.'
    if not provider_ready():return 'credentials_missing','No authorized provider credentials are configured.'
    return 'generation_unavailable','No generation provider completed the request.'
