"""Source-derived metadata; relationships stay within a single uploaded document."""
import re


def describe(name,chunks):
    headings=list(dict.fromkeys(h for c in chunks for h in [c.section,*c.metadata.get("page_headings",[])] if h))
    text=' '.join(headings).lower()
    resume=bool(re.search(r'resume|\bcv\b',name,re.I)) or sum(w in text for w in ('education','skills','projects','internships'))>=3
    first=chunks[0] if chunks else None
    subject=''
    if resume and first:
        for candidate in [*first.metadata.get("page_headings",[]),first.section,*first.text.splitlines()[:2]]:
            candidate=candidate.strip().rstrip('.')
            if re.fullmatch(r"[A-Z][A-Za-z'-]+(?:\s+[A-Z][A-Za-z'-]*\.?){1,3}",candidate) and not re.search(r'developer|engineer|summary|skills|education|profile|analyst',candidate,re.I):
                subject=candidate;break
    title=next((h for h in headings if re.search(r'\b(?:developer|engineer|analyst|designer|manager)\b',h,re.I)), '') if resume else ''
    return {'document_title':name,'document_type':'resume' if resume else 'handbook' if re.search(r'handbook|manual',name,re.I) else 'document',
            'primary_subject':subject,'professional_title':title,'section_headings':headings,'physical_pages':sorted({c.page for c in chunks})}
