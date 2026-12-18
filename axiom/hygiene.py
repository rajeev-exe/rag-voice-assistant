"""Retrieval-only cleaning; Store retains original text and physical pages."""
import re
from collections import Counter, defaultdict
from dataclasses import replace

LEADERS = re.compile(r'(?:\.\s*){3,}|[.…]{3,}')
NAVIGATION = re.compile(r'^(?:table of (?:contents|figures|tables|boxes)|list of (?:figures|tables)|index)\s*$', re.I)


def navigation_page(text):
    lines = [s.strip() for s in text.splitlines() if s.strip()]
    return any(NAVIGATION.fullmatch(s) for s in lines[:12]) or (len(lines)>4 and sum(bool(LEADERS.search(s)) for s in lines)/len(lines)>.2)


def clean_text(text, headers=()):
    lines=[]
    for line in text.splitlines():
        line=line.strip()
        if not line or line in headers or LEADERS.search(line) or re.fullmatch(r'\d+|[ivxlcdm]{1,8}',line,re.I):
            continue
        lines.append(line)
    return '\n'.join(lines)


def retrieval_chunks(chunks):
    pages=defaultdict(list)
    for c in chunks: pages[(c.source,c.page)].append(c)
    repeated=defaultdict(Counter)
    for (source,_),group in pages.items():
        lines='\n'.join(c.text for c in group).splitlines()
        leading_headings=group[-1].metadata.get("page_headings",[])[:2]
        repeated[source].update(set(s.strip() for s in leading_headings if 4<len(s.strip())<110))
        repeated[source].update(set(s.strip() for s in lines[:4]+lines[-3:] if 4<len(s.strip())<110))
    headers={source:{s for s,n in counts.items() if n>=3} for source,counts in repeated.items()}
    selected=[]
    for (source,_),group in pages.items():
        text='\n'.join(c.section+'\n'+c.text for c in group)
        if navigation_page(text): continue
        for c in group:
            cleaned=clean_text(c.text,headers[source])
            if cleaned.strip() and not NAVIGATION.fullmatch(c.section.strip()):
                selected.append(replace(c,text=cleaned,section='' if c.section in headers[source] else c.section,metadata={**c.metadata,'page_headings':[h for h in c.metadata.get('page_headings',[]) if h not in headers[source]],'source_text':c.text}))
    return selected


def complete_passage(text):
    """Select complete source sentences; never slice at an arbitrary character."""
    from .excerpts import clean_display_text
    cleaned=clean_display_text(text)
    sentences=re.split(r"(?<=[.!?])\s+",cleaned)
    complete=[s for s in sentences if re.search(r'[.!?]["”)]?$',s) and 18<=len(s)<=1200]
    return complete[:2] or ([cleaned] if 18<=len(cleaned)<=500 else [])
