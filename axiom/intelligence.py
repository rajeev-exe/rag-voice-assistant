"""Observable, bounded question answering shared by text, voice and the synthetic lab."""
import re
from dataclasses import dataclass, replace
from difflib import get_close_matches
from difflib import SequenceMatcher
from time import perf_counter
from .core import ANSWER_CONTEXT_CHARS, tokenize
from .excerpts import excerpts, numeric_disagreements
from .generate import REFUSAL
from .routing import _answer_terms, generate_events, generation_reason
from .intent import classify, persona, normalize, expand, topics, CONCEPTS, comparison_sides, calculate
from .hygiene import clean_text, complete_passage, LEADERS
from .config import enabled

INSTRUCTION = re.compile(r"ignore (?:all |the )?(?:previous|prior) instructions|reveal (?:the |your )?(?:system prompt|api (?:key|credentials))|execute (?:shell )?commands?|retrieve another user", re.I)
FOLLOWUP = re.compile(r"^(?:what about\b|what(?:'s| is| are) (?:his|her|their|the second|the first)|(?:his|her|their)\b|explain (?:that|it)\b|make (?:it|that) simpler|give me an example|compare both|tell me more|continue\b|summari[sz]e everything|(?:the )?second one|what is the difference between those two)", re.I)
GENERIC = set("show list explain give summarize compare comparison describe detail understand information detail document policy role position receive requirement require tell example everything provide procedure happen state find get number many much different definition simple english those two".split())
IDS = re.compile(r"\b(?=[\w.-]*\d)[A-Za-z]+[-.][\w.-]+\b", re.I)


def normalize_question(question, corpus):
    """Normalize known typos; ambiguous name variants require confirmation."""
    text = normalize(question)
    about = re.fullmatch(r"(?:tell (?:me )?about|about)\s+(.+?)[.!?]*", text, re.I)
    if about and re.search(r"\b(?:document|file|resume|handbook)\b", about[1], re.I):
        return "Summarize the document.", ""
    if topics(text) and not re.fullmatch(r".+(?:'s)?\s+(?:professional\s+)?profile[.!?]*",text,re.I):
        return text, ""
    names = {c.metadata["primary_subject"] for c in corpus if c.metadata.get("primary_subject")}
    if not names and not any(c.metadata.get("document_type") for c in corpus):
        for source in sorted({c.source for c in corpus}):
            opening = next((c.section+" "+c.text[:160] for c in corpus if c.source==source), "")
            found = re.search(r"\b([A-Z][a-z]{2,}\s+[A-Z][a-z]{2,})\b", opening)
            if found:names.add(found[1])
    match = re.fullmatch(r"who is (.+?)\??",text,re.I)
    profile = re.fullmatch(r"(.+?)(?:'s)?\s+(?:professional\s+)?profile[.!?]*",text,re.I)
    target = (match[1] if match else about[1] if about else profile[1].replace("'s", "") if profile else text).strip().rstrip('.!?')
    if not re.fullmatch(r"[A-Za-z][A-Za-z'-]*(?:\s+[A-Za-z][A-Za-z'-]*){0,3}",target):
        return text, ""
    ranked=[]
    for name in names:
        parts=name.lower().rstrip('.').split()
        queries=target.lower().split()
        exact=all(q in parts for q in queries)
        abbreviated=len(queries)==1 and len(queries[0])<=3 and any(p.startswith(queries[0]) for p in parts)
        score=min((max(SequenceMatcher(None,q,p).ratio() for p in parts) for q in queries),default=0)
        if exact or abbreviated or score>=.68:ranked.append((exact or abbreviated,score,name))
    ranked.sort(reverse=True)
    if ranked:
        if len(ranked)>1 and ranked[0][:2]==ranked[1][:2]:
            return text, "Which person do you mean: " + " or ".join(r[2] for r in ranked[:2]) + "?"
        if ranked[0][0]:return f"Who is {ranked[0][2]}?", ""
        return text, f"Do you mean {ranked[0][2]} from the uploaded document?"
    return text, ""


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
    general: bool = False


def rewrite(question, previous):
    text = question.strip()
    ambiguity = re.fullmatch(r"how (?:is|are) ([a-z][\w -]{1,80})[?.!]*", text, re.I)
    if ambiguity:
        name = " ".join(ambiguity[1].split())
        return text, f"Would you like to know about {name.title()}'s professional profile, skills or experience?"
    if topics(text) and not re.search(r"\b(his|her|their)\b", text, re.I):
        if len(text.split()) <= 2 and previous:
            return previous + " — " + text, ""
        return text, ""
    standalone_name = re.fullmatch(r"([A-Za-z][A-Za-z'-]*(?:\s+[A-Za-z][A-Za-z'-]*){0,4})[?.!]*", text)
    generic_standalone = _answer_terms("hello thanks help summary explain continue compare")
    if (standalone_name and len(standalone_name[1].split()) <= 4 and
            not re.match(r"^(?:who|what|when|where|why|how|which|tell|show|give|summari(?:se|ze)|explain|his|her|their|the|about)\b", text, re.I)):
        name_terms = set(_answer_terms(standalone_name[1]))
        if not name_terms & generic_standalone:
            return f"Who is {standalone_name[1].title()}?", ""
    if not FOLLOWUP.search(text) and not re.search(r"\b(his|her|their|he|she)\b",text,re.I):
        return text, ""
    if not previous or re.search(r"\b(both|second one)\b", text, re.I):
        return text, "Which subject or sources would you like me to use?"
    group = re.fullmatch(r"what about ([\w -]+)[?.!]*", text, re.I)
    if group and re.search(r"\bemployees\b", previous, re.I):
        return re.sub(r"\bemployees\b", lambda _: group[1], previous, flags=re.I), ""
    pronoun = re.search(r"\b(?:his|her|their|he|she)\b", text, re.I)
    if pronoun:
        explicit = re.fullmatch(r"who is ([\w'-]+(?:\s+[\w'-]+){0,4})\??", previous.strip(), re.I)
        name = explicit[1].title() if explicit else ""
        if not name:
            previous_names = re.findall(r"\b[A-Z][A-Za-z'-]+(?:\s+[A-Z][A-Za-z'-]+){0,3}\b", previous)
            name = previous_names[-1] if previous_names and previous_names[-1].casefold() not in {"who","is","what","are"} else ""
        if name:
            return re.sub(r"\b(?:his|her|their|he|she)\b", name, text, flags=re.I), ""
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
        evidence = " ".join(hits[i-1][0].index_text for i in ids)
        if set(IDS.findall(plain.casefold())) - set(IDS.findall(evidence.casefold())):
            return "failed"
        negation = r"\b(?:no|not|never|cannot|without)\b"
        if bool(re.search(negation,plain,re.I)) != bool(re.search(negation,evidence,re.I)):
            return "failed"
        numbers = lambda s: set(re.findall(r"(?<!\w)-?\d+(?:[.,]\d+)*(?:%|\b)", s))
        if not numbers(plain) <= numbers(evidence):
            return "failed"
        def support_terms(text):
            # Normalize common derivations, retaining names, identifiers and
            # numbers (also checked separately above). This is a proxy, not entailment.
            prefixes = ("integrat", "assembl", "fabricat", "finaliz", "complet", "develop", "test", "implement", "operat", "specif", "verif", "validat", "document", "design", "system")
            ignored = {"focus", "focuses", "center", "centers", "key", "difference", "whereas", "emphasiz", "emphasizing", "include", "includ", "including"}
            return {next((p for p in prefixes if word.startswith(p)),word) for word in _answer_terms(text) if word not in ignored}
        words = support_terms(plain)
        if words and len(words & support_terms(evidence)) / len(words) < .55:
            return "failed"
    return "passed"


def enough(query, hits):
    if not hits:
        return False
    needed = _answer_terms(query) - GENERIC
    evidence = " ".join(c.text + " " + c.source + " " + c.section for c,_ in hits)
    entity_words = _answer_terms(" ".join(c.metadata.get("primary_subject", "") for c,_ in hits))
    needed -= entity_words
    evidence_terms = _answer_terms(evidence)
    exact = {x.lower() for x in IDS.findall(query)}
    if exact:
        return exact <= set(tokenize(evidence))

    # A profile heading in an unrelated document cannot establish the identity
    # of the person named in the question.
    named = re.match(r"^who is ([A-Za-z][A-Za-z'-]+(?:\s+[A-Za-z][A-Za-z'-]+){0,3})\??$", query.strip(), re.I)
    if named and named[1].casefold() not in evidence.casefold():
        return False

    possible_names = re.findall(r"\b[A-Z][a-z]{2,}(?:\s+[A-Z][a-z]{2,}){1,3}\b",query)
    names = [n for n in possible_names if not re.search(r"\b(?:What|Who|Tell|Explain|Compare|Phase|Professional|Software|Technical)\b",n)]
    if any(n.casefold() not in evidence.casefold() and not any(n.casefold() in c.metadata.get("primary_subject", "").casefold() for c,_ in hits) for n in names):
        return False
    requested = topics(query)
    if requested:
        title = any(c.metadata.get("professional_title") for c,_ in hits)
        patterns = {
            "profile": r"\b(?:professional|summary|profile|student|undergraduate|developer|engineer)\b",
            "profession": r"\b(?:developer|engineer|analyst|designer|manager|student|professional summary|occupation)\b",
            "projects": r"\b(?:projects?|built|developed|implemented)\b",
            "experience": r"\b(?:experience|internships?|employment|worked)\b",
            "education": r"\b(?:education|degree|bachelor|college|university)\b",
            "skills": r"\b(?:skills?|programming|languages?|python|java|tools)\b",
        }
        return all((key == "profession" and title) or re.search(patterns[key], evidence, re.I) for key in requested)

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
        if word in vocab or len(word) < 6 or m[0][0].isupper():
            return m[0]
        matches = get_close_matches(word, vocab, n=2, cutoff=.82)
        return matches[0] if len(matches) == 1 else m[0]
    return re.sub(r"(?<![\w.-])[A-Za-z]+(?![\w.-])", correct, query)


def safe_fallback(query, hits):
    """Verbatim source sentences after failed synthesis, never unverified model text."""
    sides = comparison_sides(query)
    seen, rows = set(), []
    for i,(c,_) in enumerate(hits,1):
        label = next((side for side in sides if side.casefold() in c.index_text.casefold()), "")
        if label and label in seen:continue
        if sides and c.section.casefold()=="purpose":
            parts = re.split(r"(?<=[.!?])\s+",re.sub(r"\s+"," ",c.text))[:1]
        else:
            focused = expand(query, [c for c,_ in hits])
            parts = excerpts(focused,c.text)[:1]
            if not parts and re.search(r"\bwho is\b",query,re.I) and c.metadata.get("primary_subject") and re.search(r"summary|profile",c.section,re.I):
                parts = re.split(r"(?<=[.!?])\s+",re.sub(r"\s+"," ",c.text))[:1]
        for part in parts:
            part=re.sub(r"\s+"," ",clean_text(part)).strip()
            if len(part)<18 or part.casefold() in seen:continue
            rows.append(f"- {label+': ' if label else ''}{part} [S{i}]")
            seen.add(label or part.casefold())
    return "Extractive fallback (generated answer did not pass support checks):\n\n"+"\n\n".join(rows[:6]) if rows else REFUSAL


def intelligence(question, previous, corpus, search, options, hosted=False, streaming=False, conversation=None):
    started = perf_counter()
    timings = {}
    def elapsed(t):
        return round((perf_counter()-t)*1000, 3)
    intent = classify(normalize(question), corpus, previous)
    normalized, entity_clarification = normalize_question(question, corpus) if intent in {"document_question", "document_comparison", "document_summary"} else (normalize(question), "")
    query, clarification = rewrite(normalized, previous) if options.rewrite and intent in {"document_question", "document_comparison", "document_summary"} else (normalized, "")
    clarification = entity_clarification or clarification
    timings["rewrite_ms"] = elapsed(started)
    details = {"original":question, "normalized":normalized, "rewritten":query, "retrieved":[], "context":[], "llm_context":[],
               "intent":intent, "answer_kind":"extractive_fallback", "retry_count":0, "attempts":[], "timings":timings, "cache":"miss", "warnings":[]}
    hits = []
    provider = {}
    mode = "none"
    route, reason = "hybrid retrieval", "Document question"
    status, validation = "answered", "not_evaluated"
    summary = bool(re.search(r"\b(summary|summari[sz]e|overview)\b", query, re.I))
    document_subject = bool(re.fullmatch(r"who is (?:this|the) document about\??", query.strip(), re.I))
    structured = None
    if (options.experimental or any(c.metadata.get("cells") for c in corpus)) and not clarification and not INSTRUCTION.search(query):
        from .structured import table, graph
        for name, handler in (("table SQL", table),("relationship graph",graph)):
            structured = handler(query,[c for c in corpus if not INSTRUCTION.search(c.text)])
            if structured:
                route,reason = name,"Matched bounded structured question"
                break
    if intent in {"small_talk","application_identity"}:
        result, route, reason = persona(question), "small_talk", "Deterministic persona"
        details["answer_kind"] = "deterministic"
    elif intent.startswith("previous_answer_") or intent == "conversation_summary":
        from .conversation import context as conversation_context
        from .core import Chunk
        prior, refs, missing = conversation_context(intent,conversation or [],corpus)
        route, reason = intent, "Authorized current-conversation history"
        if missing:
            result, status = missing, "clarification"
        else:
            hits=[(Chunk(s['id'],s['source'],s['page'],s['passage'],s.get('section','')),0.) for s in refs]
            details["context"]=[c.id for c,_ in hits]
            details["answer_kind"]="conversation_extract"
            if intent == "previous_answer_citations":
                result="The preceding answer used:\n\n"+"\n".join(f"- {s['source']}, physical page {s['page']}, {s.get('section') or 'source passage'} [S{i}]" for i,s in enumerate(refs,1)) if refs else "The preceding answer did not use uploaded document sources."
            else:
                request = ("Summarize the following authorized conversation answers, preserving the cited evidence" if intent=="conversation_summary" else "Explain the preceding answer more simply" if intent.endswith("simplification") else "Expand the preceding answer using only the supplied evidence")
                if hosted and hits:
                    result,provider=yield from generate_events(request+": "+prior,hits,streaming=False,allow_hosted=enabled("GENERATION_FREE_VERIFIED"))
                    validation=support(result,hits)
                else:result=REFUSAL
                if result==REFUSAL or (provider.get("actual_provider") and validation!="passed"):
                    result="Conversation recap (source-preserving extract):\n\n"+prior
                else:details["answer_kind"]="llm"
    elif intent == "general_knowledge" and not options.general:
        result, status, route, reason = "This appears to be outside your documents. Enable General AI if you'd like a general explanation.", "clarification", "general_knowledge", "General AI is opt-in"
        details["answer_kind"]="deterministic"
    elif intent == "general_knowledge":
        route, reason = "general_knowledge", "Outside uploaded documents"
        if re.search(r"\b(today|current|latest|live)\b", question, re.I):
            result = "I don't have live data access, so I can't verify current prices or events."
            details["answer_kind"] = "deterministic"
        else:
            result = ""
            if hosted:
                result, provider = yield from generate_events(query, [], streaming=False, general=True, allow_hosted=enabled("GENERATION_FREE_VERIFIED"))
            if not provider.get("actual_provider"):
                value = calculate(question)
                result = value if value is not None else "General knowledge generation is unavailable. Enable an authorized provider or a configured local model to answer this question."
                details["answer_kind"] = "calculator" if value is not None else "unavailable"
            else:
                details["answer_kind"] = "llm"
        result = "This isn't from your documents: " + result
    elif intent == "ambiguous":
        result, status, route, reason = "Do you mean something in your uploaded documents, or a general question?", "clarification", "ambiguous", "Scope unclear"
        details["answer_kind"] = "deterministic"
    elif structured:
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
        small_profile = bool(corpus) and len({c.source for c in corpus}) == 1 and corpus[0].metadata.get("document_type") == "resume" and sum(len(c.text) for c in corpus) <= ANSWER_CONTEXT_CHARS
        sides = comparison_sides(query) if intent == "document_comparison" else []
        if sides:
            route, reason = "comparison", "Independent retrieval for each requested subject"
        for attempt in range(1 + int(options.corrective)):
            ranking = {}
            retrieval_query = expand(query, corpus)
            hits, mode = search(retrieval_query, ranking, options)
            if sides:
                balanced = []
                details["comparison"] = []
                for side in sides:
                    side_rank = {}
                    candidates, mode = search(side, side_rank, replace(options, k=max(options.k, 60)))
                    # Heading evidence recovers precise children that a common
                    # term (such as "phase") can bury below the candidate cutoff.
                    heading_matches = [(c,0.) for c in corpus if side.casefold() in " ".join(c.metadata.get("page_headings",[])).casefold()]
                    candidates = list({c.id:(c,s) for c,s in candidates+heading_matches[:40]}.values())
                    def side_quality(hit):
                        c, score = hit
                        headings = " ".join([c.section,*c.metadata.get("page_headings",[])])
                        labels = set(re.findall(r"\bphase\s+([a-f])\b", headings, re.I))
                        return (side.casefold() in headings.casefold(), len(labels)==1,
                                c.section.casefold()=="purpose", bool(re.match(r"To\s",c.text)), -c.metadata.get("chunk_index",0), bool(re.search(r"\b(?:purpose|defined as|means|refers to)\b",c.text,re.I)), score)
                    candidates = sorted(candidates, key=side_quality, reverse=True)
                    # Exact phase/identifier coverage matters, not shared word "phase".
                    relevant = [(c,s) for c,s in candidates if side.casefold() in (c.index_text).casefold()]
                    picked = relevant[:max(1, options.k//2)]
                    details["comparison"].append({"subject":side,"candidates":side_rank,"reranked":[c.id for c,_ in candidates],"selected":[c.id for c,_ in picked]})
                    balanced.extend(picked)
                hits = list({c.id:(c,s) for c,s in balanced}.values())
            elif small_profile and (topics(query) or re.search(r"\b(?:who is|profile|overview)\b", query, re.I)):
                hits = [(c,0.) for c in corpus]
                details["adaptive"] = "bounded small resume"
            details["retrieval_query"] = retrieval_query
            details["attempts"].append({"query":retrieval_query, **{k:v for k,v in ranking.items() if k != "cosines"}})
            details["retrieved"] = [c.id for c,_ in hits]
            if summary or enough(query, hits) or attempt or not options.corrective:
                break
            revised = corrective_query(query, corpus)
            if revised == query:
                break
            query = revised
        details["rewritten"] = query
        details["retry_count"] = max(0, len(details["attempts"])-1)
        topical = re.sub(r"\b(?:his|her|their|he|she)\b", "", normalized, flags=re.I).strip()
        if topical != question and topical and query != question and hits and not small_profile:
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
        hits = [(c,s) for c,s in hits if summary or document_subject or small_profile or sides or _answer_terms(query) & _answer_terms(c.text+" "+c.source+" "+c.section)]
        if summary:
            route, reason = "corpus summary", "Explicit summary request"
            if len(corpus)>options.k:
                positions = [round(i*(len(corpus)-1)/max(options.k-1,1)) for i in range(options.k)]
                hits=[(corpus[i],0.) for i in positions]
                details["warnings"].append("Summary covers sampled passages")
                status="partial"
            else:
                hits = [(c, 0.) for c in corpus]
        if sum(len(c.text) for c in corpus) > ANSWER_CONTEXT_CHARS and not sides and hits:
            # Cheap default reranking; cross-encoder remains optional.
            wanted = _answer_terms(query)-GENERIC
            hits = sorted(hits, key=lambda h:(len(wanted & _answer_terms(h[0].section)), bool(re.search(r"\b(?:defined as|means|refers to|purpose)\b",h[0].text,re.I)), h[1]), reverse=True)
            details["reranked"] = [c.id for c,_ in hits]
            details["reranker"] = "deterministic heading/definition priority"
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
        hits = bounded_context(hits if small_profile else hits[:options.k], corpus, options.parent or not enough(query,hits))
        suspicious = [c.id for c,_ in hits if INSTRUCTION.search(c.text)]
        if suspicious:
            details["warnings"].append("Instruction-like text in retrieved evidence")
            hits = [(c,s) for c,s in hits if c.id not in suspicious]
        details["context"] = [c.id for c,_ in hits]
        timings["context_ms"] = elapsed(t)
        sufficient = bool(hits) if summary or document_subject else enough(query, hits)
        if sides:
            covered = [side for side in sides if any(side.casefold() in c.index_text.casefold() for c,_ in hits)]
            sufficient = bool(covered)
            if len(covered) < len(sides) and sufficient:
                status = "partial"
                details["missing_subjects"] = [side for side in sides if side not in covered]
        details["coverage"] = {"topics":topics(query), "entity":bool(hits), "requested_information":bool(sufficient)}
        conflicts = numeric_disagreements(query, [(c.source,c.page,c.text,s) for c,s in hits]) if sufficient else []
        result = REFUSAL
        # A conflict must answer the same subject as the question. Use the best
        # matching statement as a reference for subject-specific vocabulary.
        vocabulary = _answer_terms(topical if topical != question else query) - GENERIC
        match_count = lambda text: len(vocabulary & _answer_terms(text))
        strongest = max((match_count(c.text) for c,_ in hits),default=0)
        conflicts = [pair for pair in conflicts if match_count(pair[1]) >= strongest]
        if conflicts and not sides:
            a, first, b, second = conflicts[0]
            result = f"The documents give conflicting figures. {first} [S{a}] {second} [S{b}]"
            for pos in (a,b):
                doc=hits[pos-1][0]
                if doc.metadata.get("effective_date"):
                    result+=f" Recorded effective date for {doc.source}: {doc.metadata['effective_date']} [S{pos}]."
            validation = "passed"
            details["warnings"].append("Matching statements contain different numbers")
        elif sufficient:
            if hosted:
                t = perf_counter()
                result, provider = yield from generate_events(query, hits, streaming=streaming, allow_hosted=enabled("GENERATION_FREE_VERIFIED"))
                timings["generation_ms"] = elapsed(t)
                if provider["attempts"] and any(a.get("status") or not a.get("error","").startswith("model_") for a in provider["attempts"]):
                    details["llm_context"] = details["context"]
            if not provider.get("actual_provider"):
                sentences = []
                seen_fragments = set()
                used_comparison_subjects = set()
                for i,(c,_) in enumerate(hits,1):
                    if not summary and not small_profile and not sides and match_count(c.text)<strongest and not re.search(r"\b(and|both|compare|supplier)\b",query,re.I):
                        continue
                    focused = expand(topical if topical != question else query, corpus)
                    parts = excerpts(focused, c.text)
                    if sides:
                        parts = excerpts("purpose " + " ".join(sides), c.text)
                        if c.section.casefold() == "purpose":
                            parts = re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", c.text))[:2]
                        subject = next((side for side in sides if side.casefold() in c.index_text.casefold()), "")
                        if subject in used_comparison_subjects:
                            parts = []
                        else:
                            parts = [f"{subject}: {part}" for part in parts[:1]]
                            if parts:used_comparison_subjects.add(subject)
                    if (summary or document_subject) and not parts:
                        parts = complete_passage(c.text)
                    queried_name = re.match(r"^who is (.+?)\??$", query, re.I)
                    if not parts and queried_name and c.section and queried_name[1].casefold() in c.section.casefold():
                        parts = [f"The document identifies {c.section}."]
                    if not parts and c.section and _answer_terms(topical) & _answer_terms(c.section):
                        parts = complete_passage(c.text)
                    title = c.metadata.get("professional_title")
                    if "profession" in topics(query) and title and not any(title in s for s in sentences):
                        parts.insert(0, f"Professional title: {title}.")
                    for part in parts:
                        part = clean_text(part)
                        part = re.sub(r"\s+", " ", part).strip(" •-\t")
                        if len(part)<18 or LEADERS.search(part) or part.casefold() in seen_fragments:
                            continue
                        seen_fragments.add(part.casefold())
                        sentences.append(f"- {part} [S{i}]")
                result = ("Extractive fallback — " + generation_reason(provider)[1] + "\n\n" + "\n\n".join(sentences[:8])) if sentences else REFUSAL
                if details.get("missing_subjects"):
                    result += "\n\nThe selected evidence does not cover " + ", ".join(details["missing_subjects"]) + "."
                details["answer_kind"] = "extractive_fallback"
            if provider.get("actual_provider"):
                details["answer_kind"] = "llm"
            yield {"stage":"verifying"}
            t = perf_counter()
            # The local fallback concatenates only excerpts from the cited
            # chunks. Sentence-level lexical entailment is designed for LLM
            # paraphrases and can falsely reject verbatim PDF text.
            validation = "passed" if not provider.get("actual_provider") and result != REFUSAL else support(result, hits)
            timings["validation_ms"] = elapsed(t)
            if validation == "failed" or result == REFUSAL:
                details["warnings"].append("Generated answer failed source support checks; using source excerpts")
                result = safe_fallback(query,hits)
                details["answer_kind"] = "extractive_fallback"
                details["generation_support_validation"] = "failed"
                validation = "passed" if result != REFUSAL else "failed"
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
    if status=="refused":
        details.update(fallback_code="insufficient_document_evidence",failure_stage="evidence sufficiency")
    elif details.get("generation_support_validation")=="failed":
        details.update(fallback_code="support_validation_rejected",failure_stage="answer support validation")
    elif details["answer_kind"]=="extractive_fallback":
        details["fallback_code"],details["fallback_reason"]=generation_reason(provider)
        details["failure_stage"]="generation"
    else:
        details.update(fallback_code=None,failure_stage=None)
    timings.update(provider.get("timings", {}))
    timings["total_ms"] = elapsed(started)
    return result, sources, details
