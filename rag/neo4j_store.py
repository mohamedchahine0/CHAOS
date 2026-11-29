"""Persist only fictional contract entities in Neo4j; parameterized Cypher, exact evidence validation."""
import os
import re
from functools import lru_cache
from rag.knowledge_graph import graph
from agents.orchestrator import load_policy
from contracts import Evidence

@lru_cache(maxsize=1)
def driver():
    from neo4j import GraphDatabase
    password=os.environ.get("MEDIFLOW_NEO4J_PASSWORD")
    if not password: raise RuntimeError("Neo4j non configuré")
    return GraphDatabase.driver(os.environ.get("MEDIFLOW_NEO4J_URI","bolt://127.0.0.1:7687"),
        auth=(os.environ.get("MEDIFLOW_NEO4J_USER","neo4j"),password),
        connection_timeout=3,connection_acquisition_timeout=5,max_transaction_retry_time=0)

def query(cypher,**parameters):
    records,_,_=driver().execute_query(cypher,parameters_=parameters,database_=os.environ.get("MEDIFLOW_NEO4J_DATABASE","neo4j"))
    return [r.data() for r in records]

def seed():
    g=graph()
    query("CREATE CONSTRAINT mediflow_demo_id IF NOT EXISTS FOR (n:MediFlowDemo) REQUIRE n.id IS UNIQUE")
    query("UNWIND $nodes AS x MERGE (n:MediFlowDemo {id:x.id}) SET n.label=x.label,n.kind=x.kind",nodes=g["nodes"])
    query("UNWIND $edges AS x MATCH (a:MediFlowDemo {id:x.source}),(b:MediFlowDemo {id:x.target}) MERGE (a)-[r:MEDIFLOW_REL {relation:x.relation}]->(b)",edges=g["edges"])
    return read_graph()

def read_graph():
    nodes=query("MATCH (n:MediFlowDemo) RETURN n.id AS id,n.label AS label,n.kind AS kind ORDER BY CASE n.kind WHEN 'policy' THEN 0 ELSE 1 END,n.id")
    edges=query("MATCH (a:MediFlowDemo)-[r:MEDIFLOW_REL]->(b:MediFlowDemo) RETURN a.id AS source,b.id AS target,r.relation AS relation ORDER BY source,target")
    if not nodes: raise RuntimeError("Graphe non initialisé")
    return {"nodes":nodes,"edges":edges,"backend":"neo4j"}

def entities(question):
    q=question.casefold()
    found=set(re.findall(r"\bMED-[A-Z0-9]+\b",question.upper()))
    for words,ids in [(("plafond","limite annuelle","maximum"),("limit",)),(("taux","pourcent","80 %"),("rate",)),(("facture",),("invoice",)),(("ordonnance","prescription"),("prescription",)),(("validité","date","expire","couverture 2026"),("C01",))]:
        if any(w in q for w in words): found.update(ids)
    return sorted(found)

def retrieve_graph(question,policy_id):
    policy=load_policy()
    if policy_id!=policy["policy_id"]: return []
    ids=entities(question)
    if not ids: return []
    rows=query("""MATCH (p:MediFlowDemo {id:$policy})-[:MEDIFLOW_REL]->(c:MediFlowDemo {kind:'clause'})
    OPTIONAL MATCH (c)-[:MEDIFLOW_REL]->(n:MediFlowDemo)
    WITH c,collect(n.id) AS linked
    WHERE c.id IN $ids OR any(x IN linked WHERE x IN $ids)
    RETURN c.id AS id,c.label AS text ORDER BY c.id""",policy=policy_id,ids=ids)
    exact={c["id"]:c["text"] for c in policy["clauses"]}
    return [Evidence("policy_demo.json",None,r["text"],r["id"]) for r in rows if exact.get(r["id"])==r["text"]]

if __name__=="__main__":
    import json
    print(json.dumps(seed(),ensure_ascii=False,indent=2))
