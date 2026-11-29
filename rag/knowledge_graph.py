"""Small explicit contract graph derived from the authoritative structured policy, not GraphRAG."""
from agents.orchestrator import load_policy

def graph():
    p=load_policy()
    nodes=[{"id":p["policy_id"],"label":"Contrat "+p["policy_id"],"kind":"policy"}]
    edges=[]
    def add(id,label,kind,source,relation):
        nodes.append(dict(id=id,label=label,kind=kind))
        edges.append(dict(source=source,target=id,relation=relation))
    for c in p["clauses"]:
        add(c["id"],c["text"],"clause",p["policy_id"],"contient")
    for code in p["covered_codes"]:
        add(code,code+" : couvert","medication","C03","couvre")
    add("MED-X","MED-X : exclu","medication","C03","exclut")
    for doc in p["required_documents"]:
        add(doc,{"invoice":"Facture","prescription":"Ordonnance"}.get(doc,doc),"document","C02","exige")
    add("rate",str(p["rate_percent"])+" %","rule","C03","taux")
    add("limit",str(p["annual_limit_millimes"]/1000)+" TND","rule","C04","plafond")
    return dict(nodes=nodes,edges=edges)
