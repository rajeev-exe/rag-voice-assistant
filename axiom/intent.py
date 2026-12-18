"""Cheap intent routing and bounded concept expansion. No document facts encoded."""
import ast
import operator
import re

CONCEPTS = {
 'profile': ('profile','professional summary','summary','title','education','experience','skills'),
 'profession': ('profession','occupation','professional title','professional summary','career'),
 'experience': ('experience','internships','employment','work history'),
 'education': ('education','degree','academic background','qualifications'),
 'skills': ('skills','programming languages','technical skills','tools'),
 'projects': ('projects','built','developed','implemented'),
}
ALIASES={'occupation':'profession','job':'profession','role':'profession','work':'experience','degree':'education','project':'projects'}
TYPOS={'porfesstion':'profession','profesion':'profession','experince':'experience','eduction':'education','dpcument':'document'}


def normalize(text):
    return re.sub(r'\b[A-Za-z]+\b',lambda m:TYPOS.get(m[0].lower(),m[0]),text.strip())


def topics(text):
    words=set(re.findall(r'\b[a-z]+\b',text.lower()))
    return [k for k,v in CONCEPTS.items() if k in words or any(a in words and b==k for a,b in ALIASES.items()) or any(' ' in term and term in text.lower() for term in v)]


def expand(text,corpus):
    concepts=topics(text)
    headings={c.section for c in corpus if c.section}
    extra=[term for key in concepts for term in CONCEPTS[key]]
    extra.extend(h for h in sorted(headings) if any(term in h.lower() for term in extra))
    return text+' '+ ' '.join(dict.fromkeys(extra)) if extra else text


def comparison_sides(text):
    m=re.search(r'\bcompare\s+(.+?)\s+(?:and|versus|vs\.?)\s+(.+?)(?:\s+of\s+|[?.!]|$)',text,re.I)
    if not m:return []
    return [m[1].strip(),m[2].strip()]


def classify(text,corpus,previous=''):
    from .conversation import intent as conversation_intent
    operation=conversation_intent(text)
    if operation:return operation
    q=text.lower().strip(' .!?')
    if q=='who are you':return 'application_identity'
    if re.search(r'\b(?:summary|summarize|summarise|overview)\b',q) and re.search(r'\b(?:document|handbook|resume)\b',q):return 'document_summary'
    if re.fullmatch(r'(?:hi|hello|hey|thanks|thank you|who are you|what can you do|tell (?:me )?a joke|how are you)',q):return 'small_talk'
    if comparison_sides(text):return 'document_comparison'
    if re.search(r'\b(?:document|uploaded|resume|handbook|his|her|their|he|she)\b',q) or topics(q):return 'document_question'
    if re.search(r'\b(?:today|current|latest|weather|bitcoin)\b',q) or re.fullmatch(r'(?:what is )?[\d\s+*/().-]+',q):return 'general_knowledge'
    if re.fullmatch(r'(?:it|that|explain|more|continue|what about it)',q):return 'ambiguous'
    meaningful=set(re.findall(r'\b[a-z]{3,}\b',q))-set('what who how when where why tell about explain compare does this that have with from know please'.split())
    if corpus and any(meaningful & set(re.findall(r'\b[a-z]{3,}\b',c.index_text.lower())) for c in corpus):return 'document_question'
    if re.match(r'who is\b',q):return 'document_question' if corpus else 'general_knowledge'
    return 'general_knowledge' if not corpus else 'ambiguous'


def persona(text):
    q=text.lower()
    if 'who are you' in q:return "I'm RAG Bridge, your voice-enabled document intelligence assistant. I help you understand, explore and analyze your uploaded documents."
    if 'joke' in q:return "My sense of humor is still indexing. Ask me again after my next coffee break!"
    if 'what can you do' in q:return 'I can explain, summarize and compare your uploaded documents, with sources, through text or voice.'
    if 'thank' in q:return "You're welcome!"
    return 'Hello! How can I help you today?'


def calculate(text):
    """No eval, names, calls or exponentiation; tiny arithmetic fallback."""
    expression=re.sub(r'^what is\s+','',text.strip(),flags=re.I).rstrip(' ?.!')
    if len(expression)>80 or not re.fullmatch(r'[\d\s+*/().-]+',expression):return None
    ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv}
    def visit(n):
        if isinstance(n,ast.Constant) and type(n.value) in (int,float):return n.value
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.USub):return -visit(n.operand)
        if isinstance(n,ast.BinOp) and type(n.op) in ops:return ops[type(n.op)](visit(n.left),visit(n.right))
        raise ValueError()
    try:
        value=visit(ast.parse(expression,mode='eval').body)
        return str(value) if abs(value)<1e15 else None
    except (ValueError,SyntaxError,ZeroDivisionError,OverflowError):return None
