"""Optional, deterministic SQL and two-edge traversal over the current authorized scope."""
import math
import re
import sqlite3
from contextlib import closing
from time import monotonic

AGGREGATES = {"sum":"SUM","total":"SUM","average":"AVG","mean":"AVG","minimum":"MIN","maximum":"MAX","count":"COUNT"}
EDGE = re.compile(r"^([\w -]{1,60}?) (supplies|owns|manages|reports to|belongs to) ([\w -]{1,60})\.$",re.I)


def readonly(db):
    db.execute("PRAGMA query_only=ON")
    deadline = monotonic()+.25
    db.set_progress_handler(lambda:int(monotonic()>deadline),1000)
    def allow(action, name, detail, database, trigger):
        permitted = (action in (sqlite3.SQLITE_SELECT,sqlite3.SQLITE_READ) or
                     action==sqlite3.SQLITE_FUNCTION and detail.upper() in AGGREGATES.values())
        return sqlite3.SQLITE_OK if permitted else sqlite3.SQLITE_DENY
    db.set_authorizer(allow)


def table(question, corpus):
    # Grammar consumes the entire question. Ambiguous columns or multiple tables require scope.
    m=re.fullmatch(r"(?:what is (?:the )?|show (?:the )?)?(sum|total|average|mean|minimum|maximum|count) (?:of )?([\w -]+?)(?: where ([\w -]+) equals ([\w -]+?))?(?: by ([\w -]+))?[?.!]*",question.strip(),re.I)
    if not m:
        return None
    rows=[(c,c.metadata.get("cells")) for c in corpus if c.metadata.get("cells")]
    if not rows or len({c.source for c,_ in rows})!=1 or len(rows)>10000:
        return None
    columns={k.casefold():k for k in rows[0][1]}
    operation,col,key,value,group=m.groups()
    agg=AGGREGATES[operation.lower()]
    col=col.casefold()
    if (col not in columns and not (agg=="COUNT" and col=="rows")) or any(k and k.lower() not in columns for k in (key,group)):
        return None
    numbers=[]
    for chunk,cells in rows:
        if key and cells.get(columns[key.lower()],"").casefold()!=value.casefold():
            continue
        try:
            v=1 if agg=="COUNT" else float(cells[columns[col]])
        except (ValueError,KeyError):
            return None
        if not math.isfinite(v):
            return None
        numbers.append((v,cells.get(columns[group.lower()],"") if group else "",chunk))
    if not numbers:
        return None
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE facts(value REAL, category TEXT)")
        db.executemany("INSERT INTO facts VALUES(?,?)",[(v,g) for v,g,_ in numbers])
        readonly(db)
        sql=f"SELECT {('category, ' if group else '')}{agg}(value) FROM facts"+(" GROUP BY category ORDER BY category" if group else "")+" LIMIT 51"
        result=db.execute(sql).fetchall()
    if len(result)>50:
        return None
    lines=[(str(r[0])+" · " if group else "")+format(r[-1],".12g") for r in result]
    return f"{operation.title()} {col}: "+", ".join(lines)+" [S1]", [(numbers[0][2],0.)], {"sql":sql,"contributing_chunks":[c.id for _,_,c in numbers]}


def graph(question, corpus):
    # Explicit two-hop grammar with a provenance chunk for each edge.
    m=re.fullmatch(r"who (owns|manages) (?:the (?:company|team) (?:that|which) )?(supplies|manages) (.+?)[?.!]*",question.strip(),re.I)
    if not m:
        return None
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE edges(subject TEXT COLLATE NOCASE, relation TEXT COLLATE NOCASE, object TEXT COLLATE NOCASE, provenance INTEGER)")
        for i,c in enumerate(corpus):
            for sentence in re.split(r"(?<=\.)\s+",c.text):
                edge=EDGE.fullmatch(sentence)
                if edge: db.execute("INSERT INTO edges VALUES(?,?,?,?)",(*edge.groups(),i))
        readonly(db)
        paths=db.execute("""SELECT a.subject,b.subject,a.provenance,b.provenance FROM edges a JOIN edges b
            ON a.object=b.subject WHERE a.relation=? AND b.relation=? AND b.object=? LIMIT 2""",m.groups()).fetchall()
    if len(paths)!=1: return None
    owner, team, first, second=paths[0]
    return f"{owner} {m[1]} {team} [S1]. {team} {m[2]} {m[3]} [S2].",[(corpus[first],0.),(corpus[second],0.)],{}
