import {memo,useEffect,useState} from "react";
import type {Message} from "./Answer";

type Diagnosis = {stage:string; action:string; verification:string};
export function Failure({message}:{message:Message}) {
  const [expected,setExpected]=useState(""), [ids,setIds]=useState("");
  const [result,setResult]=useState<Diagnosis>(message.trace!.diagnosis);
  const [error,setError]=useState("");
  async function compare(){
    const res=await fetch("/api/messages/"+message.id+"/diagnose",{method:"POST",headers:{"Content-Type":"application/json"},
      body:JSON.stringify({expected,relevant:ids.split(",").map(s=>s.trim()).filter(Boolean)})});
    if(res.ok)setResult(await res.json());else setError("Diagnosis unavailable");
  }
  return <><h3>{result.stage}</h3><small>{result.verification}</small><p>{result.action}</p>
    <h4>Original question</h4><p>{message.trace!.original}</p><h4>Retrieval query</h4><p>{message.trace!.rewritten}</p>
    <h4>Actual answer</h4><p>{message.text}</p>
    <label>Expected answer<input value={expected} onChange={e=>setExpected(e.target.value)}/></label>
    <label>Expected chunk IDs, comma separated<input value={ids} onChange={e=>setIds(e.target.value)}/></label>
    <button onClick={compare}>Compare with labels</button><p>{error}</p>
    {(["retrieved","context","llm_context"] as const).map(k=><details key={k}><summary>{{retrieved:"Retrieved evidence",context:"Selected context",llm_context:"Evidence sent to generator"}[k]}</summary><pre>{message.trace![k].join("\n")||"None"}</pre></details>)}</>;
}
type Run={generation:Record<string,number|null>;cases:number;correctness:number;failures:number;median_ms:number;p95_ms:number;retrieval:Record<string,number>;unavailable?:string};
export function Evaluation(){
  const [runs,setRuns]=useState<Record<string,Run>>({}),[error,setError]=useState("");
  useEffect(()=>{fetch("/api/evaluation").then(async r=>{if(!r.ok)throw Error("Run python -m eval.lab to measure the synthetic corpus.");setRuns(await r.json())}).catch(e=>setError(e.message))},[]);
  return <><p>Offline evidence-only answers on hand-labelled synthetic questions. Correctness checks required answer phrases.</p>{error}
    {Object.entries(runs).map(([name,r])=><details key={name} open={name==="Hybrid"}><summary>{name}</summary>{r.unavailable||<>
      <p>{r.cases} cases · {r.failures} answer failures</p>
      <dl>{Object.entries(r.retrieval).map(([m,v])=><div key={m}><dt>{m} @ 5</dt><dd>{v.toFixed(3)}</dd></div>)}</dl>
      <dl>{Object.entries(r.generation||{}).map(([k,v])=><div key={k}><dt>{k.replaceAll("_"," ")}</dt><dd>{v?.toFixed(3)??"—"}</dd></div>)}</dl><p>Median {r.median_ms.toFixed(1)} ms · P95 {r.p95_ms.toFixed(1)} ms</p></>}</details>)}</>;
}
export function Comparison(){
  const [position,place]=useState("middle"),[output,show]=useState(""),[busy,setBusy]=useState(false);
  async function run(){
    setBusy(true);
    try{
      const res=await fetch("/api/comparison/Q01/"+position,{method:"POST"});
      show(JSON.stringify(await res.json(),null,2));
    }catch{show("Comparison unavailable")}finally{setBusy(false)}
  }
  return <><p>Compare the same synthetic error-code question across a non-grounded LLM, the complete synthetic corpus, and BM25-selected passages.</p>
    <label>Relevant passage position<select value={position} onChange={e=>place(e.target.value)}>{["beginning","middle","end"].map(p=><option key={p}>{p}</option>)}</select></label>
    <button disabled={busy} onClick={run}>{busy?"Measuring…":"Run three synthetic provider requests"}</button><pre>{output}</pre></>
}
type Block={id:string;text:string;section:string;page:number;parent:string;embedded:boolean};
export const ChunkMap = memo(function ChunkMap({document,selected}:{document:string;selected:string[]}){
  const [blocks,setBlocks]=useState<Block[]>([]),[current,pick]=useState<Block|null>(null),[page,setPage]=useState(0);
  useEffect(()=>{let active=true;setPage(0);fetch("/api/chunks?document="+encodeURIComponent(document)).then(r=>r.json()).then(bs=>{if(active)setBlocks(bs)});return()=>{active=false}},[document]);
  const start=page*50;
  return <><div className="chunkmap">{blocks.slice(start,start+50).map((b,i)=><button key={b.id} aria-label={"Inspect chunk "+(start+i+1)} data-hit={selected.includes(b.id)} onClick={()=>pick(b)}>{start+i+1}</button>)}</div>
    {blocks.length>50 && <div><button disabled={page===0} onClick={()=>setPage(page-1)}>Previous chunks</button><span>{start+1}–{Math.min(start+50,blocks.length)} of {blocks.length}</span><button disabled={start+50>=blocks.length} onClick={()=>setPage(page+1)}>Next chunks</button></div>}
    {current && <><p>Page {current.page} · {current.section||"Untitled section"} · {current.embedded?"Embedded":"Lexical only"}</p><p>{current.text}</p><small>Parent {current.parent}</small></>}</>
});
