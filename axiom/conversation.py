"""Conversation operations use only server-owned history, never client-supplied answers."""
import re
from .core import ANSWER_CONTEXT_CHARS


def intent(text):
    q=text.lower().strip(' .!?')
    if re.search(r'summari[sz]e.*(?:discussed|conversation|we talked|our chat)',q):return 'conversation_summary'
    if re.search(r'where.*(?:find|found|information)|(?:previous|last).*citations|sources for that',q):return 'previous_answer_citations'
    if re.search(r'(?:explain|make|say).*(?:that|it).*(?:simpl|plain)|explain that in simple english',q):return 'previous_answer_simplification'
    if re.search(r'(?:expand|elaborate).*(?:that|answer)|tell me more|explain that (?:further|in detail)',q):return 'previous_answer_expansion'
    return ''


def context(kind,history,corpus):
    """Rebase citation numbers across turns. Bound history and total evidence."""
    assistants=[m for m in history[-24:] if m['role']=='assistant' and (m.get('trace') or {}).get('status') in {'answered','partial'}]
    if not assistants:return '',[],"There isn't a preceding answer in this conversation yet."
    relevant=[m for m in assistants if m.get('sources')]
    if kind!='conversation_summary':
        assistants=(relevant or assistants)[-1:]
    else:
        assistants=assistants[-6:]
    available={c.id for c in corpus}
    sources=[]; numbers={};parts=[];remaining=ANSWER_CONTEXT_CHARS
    for m in assistants:
        refs=m.get('sources',[])
        def remap(match):
            i=int(match[1])-1
            if i<0 or i>=len(refs):return ''
            source=refs[i]
            if not source.get('available',source['id'] in available):return '[source no longer in current scope]'
            if source['id'] not in numbers:
                numbers[source['id']]=len(sources)+1;sources.append(source)
            return f"[S{numbers[source['id']]}]"
        text=re.sub(r'\[S(\d+)\]',remap,m['text'])
        if len(text)>remaining:break
        parts.append(text);remaining-=len(text)
    return '\n\n'.join(parts),sources,''
