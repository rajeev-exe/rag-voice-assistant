"""Optional existing loopback Ollama. Never starts a service or downloads models."""
import os
from urllib.parse import urlparse
import requests
from .config import enabled


def ready():
    return enabled('OLLAMA_ENABLED') and bool(os.getenv('OLLAMA_MODEL','').strip())


def complete(messages):
    if not ready():raise ValueError('Ollama is disabled or model is unset')
    base=os.getenv('OLLAMA_BASE_URL','http://127.0.0.1:11434').rstrip('/')
    parsed=urlparse(base)
    if parsed.scheme!='http' or parsed.hostname not in {'127.0.0.1','localhost','::1'} or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError('Ollama must use a loopback HTTP URL')
    model=os.environ['OLLAMA_MODEL'].strip()
    response=requests.post(base+'/api/chat',json={'model':model,'messages':messages,'stream':False,
        'keep_alive':0,'options':{'num_ctx':2048,'num_predict':500,'num_thread':2,'num_gpu':0}},timeout=45)
    response.raise_for_status()
    data=response.json()
    return data['message']['content'],data.get('model',model)
