"use client";
import {useState} from "react";
const pct=v=>v==null?"—":(v*100).toFixed(1)+" %";
const num=v=>v==null?"—":Number(v).toFixed(2);
async function request(path,method="GET"){
 const r=await fetch("/api/"+path,{method});
 if(!r.ok)throw new Error("Impossible de récupérer les mesures ("+r.status+")");
 return r.json();
}
function Bar({label,value,max,color="#13796c"}){
 return <div className="advbar"><div><span>{label}</span><b>{value}</b></div><div className="track"><div style={{width:Math.max(0,Math.min(100,value/Math.max(1,max)*100))+"%",background:color}}/></div></div>
}
export default function Advanced(){
 const [report,setReport]=useState(null),[llm,setLlm]=useState(null),[busy,setBusy]=useState(false),[error,setError]=useState("");
 async function run(fn){setBusy(true);setError("");try{await fn()}catch(e){setError(e.message)}finally{setBusy(false)}}
 return <section className="panel advanced"><div className="panelhead"><div><div className="eyebrow">VALIDATION SCIENTIFIQUE</div><h2>Comparaison des méthodes & charge mixte</h2><p>Mesures calculées par FastAPI, jamais simulées.</p></div><button className="primary" disabled={busy} onClick={()=>run(async()=>setReport(await request("benchmark/advanced")))}>{busy?"Calcul en cours…":"Évaluer"}</button></div>
 {error&&<div className="error" role="alert">{error}</div>}
 {report&&<><div className="metrics compact">{[["Exactitude mixte",pct(report.mixed.accuracy)],["Dossiers évalués",report.mixed.n],["Dossiers/s",num(report.mixed.throughput)],["Durée (s)",num(report.mixed.seconds)]].map(([k,v])=><article className="metric" key={k}><small>{k}</small><strong>{v}</strong></article>)}</div><h3>Répartition observée des décisions</h3>{Object.entries(report.mixed.statuses).map(([k,v])=><Bar key={k} label={k} value={v} max={report.mixed.n} color={k==="READY_FOR_REVIEW"?"#13796c":"#d18a32"}/>)}<h3>Exceptions détectées</h3>{Object.entries(report.mixed.exceptions).map(([k,v])=><Bar key={k} label={k} value={v} max={report.mixed.n} color="#d18a32"/>)}<h3>Retriever — 20 questions, Top-1 et Top-2</h3><div className="scroll"><table><thead><tr><th>Méthode</th><th>Vecteurs</th><th>k</th><th>Recall</th><th>Precision</th><th>F1</th><th>MRR</th><th>ms</th></tr></thead><tbody>{report.retrievers.map((r,i)=><tr key={i}><td>{r.method}</td><td>{r.vector_mode}</td><td>{r.k}</td><td>{pct(r.recall)}</td><td>{pct(r.precision)}</td><td>{pct(r.f1)}</td><td>{num(r.mrr)}</td><td>{num(r.median_latency_ms)}</td></tr>)}</tbody></table></div><h3>Recall@1</h3>{report.retrievers.filter(r=>r.k===1).map(r=><Bar key={r.method} label={r.method} value={Math.round(r.recall*100)} max={100}/>)}</>}
 <h3>Évaluation de Qwen2.5</h3><p>Prévisualisation sur une question réelle via Ollama. Pour les 20 questions, lancez le script CLI et importez son rapport JSON.</p><div className="actions"><button disabled={busy} onClick={()=>run(async()=>setLlm(await request("benchmark/generation","POST")))}>Tester Qwen (1 question)</button><label className="importreport">Importer rapport JSON<input type="file" accept=".json" onChange={e=>{const f=e.target.files?.[0];if(f)run(async()=>{const d=JSON.parse(await f.text());if(!d.generation||!Array.isArray(d.generation.details))throw new Error("Rapport de génération attendu");setLlm(d.generation)})}}/></label></div>
 {llm&&<><div className="metrics compact">{[["Générations",llm.generated+"/"+llm.requested],["BLEU-4",pct(llm.bleu4)],["ROUGE-L",pct(llm.rouge_l)],["Recall citations",pct(llm.citation_recall)]].map(([k,v])=><article className="metric" key={k}><small>{k}</small><strong>{v}</strong></article>)}</div><p>Latence médiane générée : {num(llm.median_generation_latency_ms)} ms · replis : {llm.fallbacks} · tentatives : {llm.attempted}</p><div className="scroll"><table><thead><tr><th>Question</th><th>Référence</th><th>Réponse</th><th>Mode</th><th>ROUGE-L</th></tr></thead><tbody>{llm.details.map((d,i)=><tr key={i}><td>{d.question}</td><td>{d.reference}</td><td>{d.answer}</td><td>{d.mode}</td><td>{pct(d.rouge_l)}</td></tr>)}</tbody></table></div></>}
 <p className="muted">Jeu de développement synthétique : les métriques de recouvrement textuel ne prouvent pas la justesse des réponses. Les replis ne sont pas comptés comme des générations.</p></section>
}
