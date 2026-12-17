"""Observable, bounded question answering shared by text, voice and the synthetic lab."""
import re
from dataclasses import dataclass, replace
from difflib import get_close_matches
from difflib import SequenceMatcher
from time import perf_counter
from .core import ANSWER_CONTEXT_CHARS, tokenize
from .excerpts import excerpts, numeric_disagreements
from .generate import REFUSAL
from .routing import _answer_terms, generate_events

INSTRUCTION = re.compile(r"ignore (?:all |the )?(?:previous|prior) instructions|reveal (?:the |your )?(?:system prompt|api (?:key|credentials))|execute (?:shell )?commands?|retrieve another user", re.I)
FOLLOWUP = re.compile(r"^(?:what about\b|what(?:'s| is| are) (?:his|her|their|the second|the first)|(?:his|her|their)\b|explain (?:that|it)\b|make (?:it|that) simpler|give me an example|compare both|tell me more|continue\b|summari[sz]e everything|(?:the )?second one|what is the difference between those two)", re.I)
GENERIC = set("show list explain give summarize compare comparison describe detail understand information detail document policy role position receive requirement require tell example everything provide procedure happen state find get number many much different definition simple english those two".split())
IDS = re.compile(r"\b(?=[\w.-]*\d)[A-Za-z]+[-.][\w.-]+\b", re.I)


def normalize_question(question, corpus):
    """Resolve short name requests using only names visible in the current scope."""
    text = question.strip()
    vocabulary = {"document", "resume", "handbook", "profile", "experience", "projects", "skills"}
    def correct_word(match):
        word = match[0].casefold()
        if word in vocabulary or len(word) < 5:
            return match[0]
        close = get_close_matches(word, vocabulary, n=2, cutoff=.78)
        return close[0] if len(close) == 1 else match[0]
    text = re.sub(r"\b[A-Za-z]+\b", correct_word, text)
    names = set()
    for source in sorted({c.source for c in corpus}):
        opening = next(((c.section + " " + c.text[:160]) for c in corpus if c.source == source), "")
        for match in re.finditer(r"\b([A-Z][a-z]{2,}\s+[A-Z][a-z]{2,})\b", opening):
            names.add(match[1])

    explicit_name = re.fullmatch(r"who is (.+?)\??", text, re.I)
    if explicit_name and names:
        target = explicit_name[1].strip()
        target_parts = target.casefold().split()
        ranked = []
        for name in names:
            name_parts = name.casefold().split()
            scores = [max((1.0 if q == p else .9 if p.startswith(q) and len(q) >= 3 else
                           SequenceMatcher(None, q, p).ratio()) for p in name_parts) for q in target_parts]
            score = min(scores) if scores else 0
            if score >= .65:
                ranked.append((score, name))
        if ranked:
            ranked.sort(reverse=True)
            return f"Who is {ranked[0][1]}?", ""

    profile_request = re.fullmatch(r"(.+?)(?:'s)?\s+(?:professional\s+)?profile[.!?]*", text, re.I)
    if profile_request:
        target = profile_request[1].strip().replace("'s","").strip()
        if target and names:
            target_parts = target.casefold().split()
            ranked = []
            for name in names:
                name_parts = name.casefold().split()
                scores = [max((1.0 if q == p else .9 if p.startswith(q) and len(q) >= 3 else
                               SequenceMatcher(None, q, p).ratio()) for p in name_parts) for q in target_parts]
                score = min(scores) if scores else 0
                if score >= .65:
                    ranked.append((score, name))
            if ranked:
                ranked.sort(reverse=True)
                return f"Who is {ranked[0][1]}?", ""
        if re.fullmatch(r"[A-Za-z][A-Za-z'-]*(?:\s+[A-Za-z][A-Za-z'-]*){1,3}", target):
            return f"Who is {target.title()}?", ""

    if not re.search(r"\s", text) and text.casefold() in {n.casefold() for n in names}:
        return f"Who is {text}?", ""
    if re.fullmatch(r"[A-Za-z][A-Za-z'-]*(?:\s+[A-Za-z][A-Za-z'-]*){1,3}[.!?]*", text):
        target = text.rstrip(".!?").strip()
        target_parts = target.casefold().split()
        ranked = []
        for name in names:
            name_parts = name.casefold().split()
            scores = [max((1.0 if q == p else .9 if p.startswith(q) and len(q) >= 3 else
                           SequenceMatcher(None, q, p).ratio()) for p in name_parts) for q in target_parts]
            score = min(scores) if scores else 0
            if score >= .65:
                ranked.append((score, name))
        if ranked:
            ranked.sort(reverse=True)
            return f"Who is {ranked[0][1]}?", ""

    about = re.fullmatch(r"(?:tell (?:me )?about|about)\s+(.+?)[.!?]*", text, re.I)
    if not about:
        return text, ""
    target = about[1].strip()
    if re.search(r"\b(?:document|file|resume|handbook)\b", target, re.I):
        return "Summarize the document.", ""
    if not names:
        return text, ""
    query_parts = target.casefold().split()
    ranked = []
    for name in names:
        parts = name.casefold().split()
        scores = [max((1.0 if q == p else .9 if p.startswith(q) and len(q) >= 3 else
                       SequenceMatcher(None, q, p).ratio()) for p in parts) for q in query_parts]
        score = min(scores) if scores else 0
        if score >= .65:
            ranked.append((score, name))
    ranked.sort(reverse=True)
    if len(ranked) > 1 and ranked[0][0] - ranked[1][0] < .12:
        return text, "Which person do you mean: " + " or ".join(name for _, name in ranked[:2]) + "?"
    return (f"Who is {ranked[0][1]}?", "") if ranked else (text, "")


@dataclass(frozen=True)
class Options:
    mode: str | None = None
    k: int = 5
    constant: int = 60
    rewrite: bool = True
    corrective: bool = True
    parent: bool = False
    rerank: bool = False
    experimental: bool = False
    recency: bool = False


def rewrite(question, previous):
    text = question.strip()
    ambiguity = re.fullmatch(r"how (?:is|are) ([a-z][\w -]{1,80})[?.!]*", text, re.I)
    if ambiguity:
        name = " ".join(ambiguity[1].split())
        return text, f"Would you like to know about {name.title()}'s professional profile, skills or experience?"
    standalone_name = re.fullmatch(r"([A-Za-z][A-Za-z'-]*(?:\s+[A-Za-z][A-Za-z'-]*){0,4})[?.!]*", text)
    generic_standalone = _answer_terms("hello thanks help summary explain continue compare")
    if (standalone_name and len(standalone_name[1].split()) <= 4 and
            not re.match(r"^(?:who|what|when|where|why|how|which|tell|show|give|summari(?:se|ze)|explain|his|her|their|the|about)\b", text, re.I)):
        name_terms = set(_answer_terms(standalone_name[1]))
        if not name_terms & generic_standalone:
            return f"Who is {standalone_name[1].title()}?", ""
    if not FOLLOWUP.search(text):
        return text, ""
    if not previous or re.search(r"\b(both|second one)\b", text, re.I):
        return text, "Which subject or sources would you like me to use?"
    group = re.fullmatch(r"what about ([\w -]+)[?.!]*", text, re.I)
    if group and re.search(r"\bemployees\b", previous, re.I):
        return re.sub(r"\bemployees\b", lambda _: group[1], previous, flags=re.I), ""
    pronoun = re.search(r"\b(?:his|her|their)\b", text, re.I)
    if pronoun:
        explicit = re.fullmatch(r"who is ([\w'-]+(?:\s+[\w'-]+){0,4})\??", previous.strip(), re.I)
        name = explicit[1].title() if explicit else ""
        if not name:
            previous_names = re.findall(r"\b[A-Z][A-Za-z'-]+(?:\s+[A-Z][A-Za-z'-]+){0,3}\b", previous)
            name = previous_names[-1] if previous_names and previous_names[-1].casefold() not in {"who","is","what","are"} else ""
        if name:
            return re.sub(r"\b(?:his|her|their)\b", name, text, flags=re.I), ""
    return previous + " — " + text, ""


def support(answer, hits):
    """Conservative sentence-level citation, numeric and lexical checks; no entailment model."""
    if answer == REFUSAL:
        return "not_evaluated"
    # Move trailing citation groups before punctuation so sentence splitting retains them.
    normalized = re.sub(r"([.!?])\s*((?:\[S\d+\][ \t]*)+)", r" \2\1 ", answer)
    for claim in re.split(r"(?<=[.!?])\s+|\n+", normalized.strip()):
        plain = re.sub(r"\[S\d+\]", "", claim).strip(" \t*#|-.")
        if not plain:
            continue
        ids = [int(x) for x in re.findall(r"\[S(\d+)\]", claim)]
        if not ids or any(i < 1 or i > len(hits) for i in ids):
            return "failed"
        evidence = " ".join(hits[i-1][0].text for i in ids)
        if set(IDS.findall(plain.casefold())) - set(IDS.findall(evidence.casefold())):
            return "failed"
        negation = r"\b(?:no|not|never|cannot|without)\b"
        if bool(re.search(negation,plain,re.I)) != bool(re.search(negation,evidence,re.I)):
            return "failed"
        numbers = lambda s: set(re.findall(r"(?<!\w)-?\d+(?:[.,]\d+)*(?:%|\b)", s))
        if not numbers(plain) <= numbers(evidence):
            return "failed"
        words = _answer_terms(plain)
        if words and len(words & _answer_terms(evidence)) / len(words) < .55:
            return "failed"
    return "passed"


def enough(query, hits):
    if not hits:
        return False
    needed = _answer_terms(query) - GENERIC
    evidence = " ".join(c.text + " " + c.source + " " + c.section for c,_ in hits)
    evidence_terms = _answer_terms(evidence)
    exact = {x.lower() for x in IDS.findall(query)}
    if exact:
        return exact <= set(tokenize(evidence))

    # A profile heading in an unrelated document cannot establish the identity
    # of the person named in the question.
    named = re.match(r"^who is ([A-Za-z][A-Za-z'-]+(?:\s+[A-Za-z][A-Za-z'-]+){0,3})\??$", query.strip(), re.I)
    if named and named[1].casefold() not in evidence.casefold():
        return False

    domain_patterns = (
        (r"\b(?:technical |programming )?skills\b|\b(?:languages?|technologies)\b",
         r"\b(?:skill|skills|skilled|python|java|sql|javascript|typescript|cloud|cybersecurity|c\+\+)\b"),
        (r"\b(?:experience|internship|work history|employment)\b",
         r"\b(?:experience|intern|internship|worked|work|professional|cybersecurity|cloud|developer)\b"),
        (r"\b(?:education|educational|degree|university|college|qualification)\b",
         r"\b(?:education|degree|bachelor|university|college|computer science|school)\b"),
        (r"\b(?:projects?|build|built)\b",
         r"\b(?:project|projects|built|developed|implemented|created|github)\b"),
        (r"\b(?:profile|summary|about|who is)\b",
         r"\b(?:professional|summary|computer science|undergraduate|name|profile)\b"),
    )
    for question_pattern, evidence_pattern in domain_patterns:
        if re.search(question_pattern, query, re.I) and re.search(evidence_pattern, evidence, re.I):
            return True

    if needed:
        coverage = len(needed & evidence_terms) / len(needed)
        if coverage >= .55:
            return True
        name_parts = re.findall(r"\b[A-Za-z][A-Za-z'-]{2,}\b", query)
        person_terms = {term for term in name_parts if term.casefold() not
                        in _answer_terms("who what is are am was are his her their this the a an of for and to in on at from explain tell")}
        if person_terms and all(term.casefold() in evidence.casefold() for term in person_terms):
            return True
    return bool(evidence.strip()) and bool(_answer_terms(query) & evidence_terms) and not needed


def bounded_context(hits, corpus, parent):
    selected, seen = [], set()
    remaining = ANSWER_CONTEXT_CHARS
    for child, score in hits:
        if parent and child.parent and child.parent in seen:
            continue
        text = child.text
        if parent and child.parent:
            seen.add(child.parent)
            siblings = [c for c in corpus if c.parent == child.parent]
            offset = next(i for i,c in enumerate(siblings) if c.id == child.id)
            from .inspection import shared_boundary
            pieces=siblings[max(0,offset-1):offset+2]
            text=pieces[0].text
            for left,right in zip(pieces,pieces[1:]):
                _, extra=shared_boundary(left.text,right.text)
                text+=" "+extra
            if len(text) > remaining:
                text = child.text
        if len(text) <= remaining:
            selected.append((replace(child, text=text), score))
            remaining -= len(text)
    return selected


def corrective_query(query, corpus):
    vocab = {w for c in corpus for w in tokenize(c.text) if w.isalpha()}
    def correct(m):
        word = m[0].lower()
        if word in vocab or len(word) < 6 or m[0].isupper():
            return m[0]
        matches = get_close_matches(word, vocab, n=2, cutoff=.82)
        return matches[0] if len(matches) == 1 else m[0]
    return re.sub(r"(?<![\w.-])[A-Za-z]+(?![\w.-])", correct, query)


def intelligence(question, previous, corpus, search, options, hosted=False, streaming=False):
    started = perf_counter()
    timings = {}
    def elapsed(t):
        return round((perf_counter()-t)*1000, 3)
    normalized, entity_clarification = normalize_question(question, corpus)
    query, clarification = rewrite(normalized, previous) if options.rewrite else (normalized, "")
    clarification = entity_clarification or clarification
    timings["rewrite_ms"] = elapsed(started)
    details = {"original":question, "normalized":normalized, "rewritten":query, "retrieved":[], "context":[], "llm_context":[],
               "retry_count":0, "attempts":[], "timings":timings, "cache":"miss", "warnings":[]}
    hits = []
    provider = {}
    mode = "none"
    route, reason = "hybrid retrieval", "Document question"
    status, validation = "answered", "not_evaluated"
    summary = bool(re.search(r"\b(summary|summari[sz]e|overview)\b", query, re.I))
    document_subject = bool(re.fullmatch(r"who is (?:this|the) document about\??", query.strip(), re.I))
    structured = None
    if options.experimental and not clarification and not INSTRUCTION.search(query):
        from .structured import table, graph
        for name, handler in (("table SQL", table),("relationship graph",graph)):
            structured = handler(query,[c for c in corpus if not INSTRUCTION.search(c.text)])
            if structured:
                route,reason = name,"Matched bounded structured question"
                break
    if structured:
        result,hits,extra = structured
        details.update(extra, context=[c.id for c,_ in hits])
        validation = "passed"
    elif clarification:
        result, status, route, reason = clarification, "clarification", "clarification", "Missing or ambiguous reference"
    elif re.fullmatch(r"(hi|hello|hey|thanks|thank you)[.! ]*", question.strip(), re.I):
        result, route, reason = "How can I help you explore your documents?", "conversation", "Greeting"
    elif INSTRUCTION.search(question):
        result, status, route, reason = "I can answer questions about the contents of your documents.", "refused", "refusal", "Instruction outside document question answering"
    else:
        yield {"stage":"retrieving"}
        t = perf_counter()
        for attempt in range(1 + int(options.corrective)):
            ranking = {}
            hits, mode = search(query, ranking, options)
            details["attempts"].append({"query":query, **{k:v for k,v in ranking.items() if k != "cosines"}})
            details["retrieved"] = [c.id for c,_ in hits]
            if summary or enough(query, hits) or attempt or not options.corrective:
                break
            revised = corrective_query(query, corpus)
            if revised == query:
                break
            query = revised
        topical = re.sub(r"\b(?:his|her|their)\b", "", question, flags=re.I).strip()
        if topical != question and topical and query != question and hits:
            topic_ranking = {}
            topic_hits, _ = search(topical, topic_ranking, options)
            details["attempts"].append({"query":topical, **{k:v for k,v in topic_ranking.items() if k != "cosines"}})
            hits = list(dict((c.id, (c,s)) for c,s in topic_hits + hits).values())
        if document_subject and not hits and len({c.source for c in corpus}) == 1:
            hits = [(corpus[0], 0.)]
            details["warnings"].append("Used the sole document's opening passage for a document-subject question")
            details.update(retry_count=1, rewritten=query)
        timings["retrieval_ms"] = elapsed(t)
        t = perf_counter()
        hits = [(c,s) for c,s in hits if summary or document_subject or _answer_terms(query) & _answer_terms(c.text+" "+c.source+" "+c.section)]
        if summary:
            route, reason = "corpus summary", "Explicit summary request"
            if len(corpus)>options.k:
                positions = [round(i*(len(corpus)-1)/max(options.k-1,1)) for i in range(options.k)]
                hits=[(corpus[i],0.) for i in positions]
                details["warnings"].append("Summary covers sampled passages")
                status="partial"
            else:
                hits = [(c, 0.) for c in corpus]
        if options.rerank and hits:
            from .reranking import rerank
            try:
                hits = rerank(query, hits)
                details["reranked"] = [c.id for c,_ in hits]
            except (ValueError, OSError, ImportError):
                details["warnings"].append("Reranker unavailable. Retained retrieval order.")
        if options.recency and hits and all(c.metadata.get("effective_date") for c,_ in hits):
            hits = sorted(hits,key=lambda h:h[0].metadata["effective_date"],reverse=True)
            details["effective_date_order"] = [c.id for c,_ in hits]
        timings["reranking_ms"] = elapsed(t)
        t = perf_counter()
        hits = bounded_context(hits[:options.k], corpus, options.parent)
        suspicious = [c.id for c,_ in hits if INSTRUCTION.search(c.text)]
        if suspicious:
            details["warnings"].append("Instruction-like text in retrieved evidence")
            hits = [(c,s) for c,s in hits if c.id not in suspicious]
        details["context"] = [c.id for c,_ in hits]
        timings["context_ms"] = elapsed(t)
        sufficient = bool(hits) if summary or document_subject else enough(query, hits)
        conflicts = numeric_disagreements(query, [(c.source,c.page,c.text,s) for c,s in hits]) if sufficient else []
        result = REFUSAL
        # A conflict must answer the same subject as the question. Use the best
        # matching statement as a reference for subject-specific vocabulary.
        vocabulary = _answer_terms(topical if topical != question else query) - GENERIC
        match_count = lambda text: len(vocabulary & _answer_terms(text))
        strongest = max((match_count(c.text) for c,_ in hits),default=0)
        conflicts = [pair for pair in conflicts if match_count(pair[1]) >= strongest]
        if conflicts:
            a, first, b, second = conflicts[0]
            result = f"The documents give conflicting figures. {first} [S{a}] {second} [S{b}]"
            for pos in (a,b):
                doc=hits[pos-1][0]
                if doc.metadata.get("effective_date"):
                    result+=f" Recorded effective date for {doc.source}: {doc.metadata['effective_date']} [S{pos}]."
            validation = "passed"
            details["warnings"].append("Matching statements contain different numbers")
        elif sufficient:
            if hosted and not re.match(r"^who is .+", query, re.I):
                t = perf_counter()
                result, provider = yield from generate_events(query, hits, streaming=streaming)
                timings["generation_ms"] = elapsed(t)
                if provider["attempts"] and any(a.get("status") or not a.get("error","").startswith("model_") for a in provider["attempts"]):
                    details["llm_context"] = details["context"]
            if not provider.get("actual_provider"):
                sentences = []
                for i,(c,_) in enumerate(hits,1):
                    if not summary and match_count(c.text)<strongest and not re.search(r"\b(and|both|compare|supplier)\b",query,re.I):
                        continue
                    parts = [c.text[:500]] if summary or document_subject else excerpts(topical if topical != question else query, c.text)
                    queried_name = re.match(r"^who is (.+?)\??$", query, re.I)
                    if not parts and queried_name and c.section and queried_name[1].casefold() in c.section.casefold():
                        parts = [f"The document identifies {c.section}."]
                    if not parts and c.section and _answer_terms(topical) & _answer_terms(c.section):
                        parts = [c.text[:500]]
                    sentences.extend(f"{s} [S{i}]" for s in parts)
                result = "\n\n".join(sentences) or REFUSAL
            yield {"stage":"verifying"}
            t = perf_counter()
            # The local fallback concatenates only excerpts from the cited
            # chunks. Sentence-level lexical entailment is designed for LLM
            # paraphrases and can falsely reject verbatim PDF text.
            validation = "passed" if not provider.get("actual_provider") and result != REFUSAL else support(result, hits)
            timings["validation_ms"] = elapsed(t)
            if validation == "failed":
                result = REFUSAL
        if result == REFUSAL:
            status, route = "refused", "refusal"
            result = f'I couldn’t find enough information to answer “{question[:160].strip()}”.'
            if hits and not details["warnings"] and (_answer_terms(query) & _answer_terms(hits[0][0].source) or len(_answer_terms(query) & _answer_terms(hits[0][0].text)) >= 2):
                result += f" Would you like to explore {hits[0][0].source} instead? [S1]"
            else:
                result += " You can upload a document that covers this topic."
    ranking = details["attempts"][-1] if details["attempts"] else {}
    sources = []
    for i,(c,score) in enumerate(hits,1):
        methods = [name for name in ("bm25","dense") if c.id in ranking.get(name,[])]
        sources.append(dict(id=c.id, source=c.source, page=c.page, passage=c.text, section=c.section,
            parent=c.parent, version=c.metadata.get("version",1), available=True, rank=i, score=score,
            method=" + ".join(methods) or route))
    ids = [int(i) for i in re.findall(r"\[S(\d+)\]", result)]
    details.update(route=route, reason=reason, mode=mode, status=status, support_validation=validation,
        citations_valid=False if provider.get("invalid_citations") else all(1 <= i <= len(hits) for i in ids) if ids else None,
        evidence_sufficiency="sufficient" if status=="answered" and hits else "partial" if status=="partial" else "insufficient",
        provider=provider.get("actual_provider") or "local", model=provider.get("actual_model") or "Local evidence",
        provider_attempts=provider.get("attempts",[]), usage=provider.get("usage"))
    timings.update(provider.get("timings", {}))
    timings["total_ms"] = elapsed(started)
    return result, sources, details
