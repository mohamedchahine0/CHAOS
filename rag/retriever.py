"""Policy-scoped hybrid retrieval, with optional real local embeddings.
Default: BM25 + character TF-IDF vector similarity, no download or API.
Set MEDIFLOW_EMBEDDINGS=1 and provide a local sentence-transformers model for dense embeddings.
"""
import os
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from collections import Counter
from math import log
from sklearn.feature_extraction.text import TfidfVectorizer
from contracts import Evidence

def normalize(text):
    return "".join(c for c in unicodedata.normalize("NFD",text.lower()) if unicodedata.category(c)!="Mn")

def tokens(text):
    return re.findall(r"[a-z0-9]+",normalize(text))

@lru_cache(maxsize=1)
def load_index():
    policy=json.loads((Path(__file__).resolve().parents[1]/"data/policy_demo.json").read_text(encoding="utf-8"))
    clauses=policy["clauses"]
    texts=[normalize(c["text"]) for c in clauses]
    vectorizer=TfidfVectorizer(analyzer="char_wb",ngram_range=(2,4))
    matrix=vectorizer.fit_transform(texts)
    return policy,clauses,texts,vectorizer,matrix

@lru_cache(maxsize=1)
def dense_model():
    from sentence_transformers import SentenceTransformer
    model_path=os.environ.get("MEDIFLOW_EMBEDDING_MODEL")
    if not model_path:
        raise ValueError("MEDIFLOW_EMBEDDING_MODEL must point to a local model")
    return SentenceTransformer(model_path,local_files_only=True)

def vector_mode():
    return "dense_e5" if os.environ.get("MEDIFLOW_EMBEDDINGS")=="1" else "tfidf_char"

@lru_cache(maxsize=1)
def dense_passages():
    _,clauses,_,_,_=load_index()
    return dense_model().encode(["passage: "+c["text"] for c in clauses],normalize_embeddings=True)

def retrieve(question: str, policy_id: str, k: int=5, method: str="hybrid") -> list[Evidence]:
    if method not in {"bm25","vector","hybrid"}:
        raise ValueError("Unknown retrieval method")
    if not question.strip() or k<=0:
        return []
    policy,clauses,texts,v,matrix=load_index()
    if policy_id!=policy["policy_id"]:
        return []
    docs=[tokens(t) for t in texts]
    avg=sum(map(len,docs))/len(docs)
    scores=[]
    for d in docs:
        counts=Counter(d)
        score=0
        for word in set(tokens(question)):
            df=sum(word in other for other in docs)
            idf=log(1+(len(docs)-df+0.5)/(df+0.5))
            f=counts[word]
            score+=idf*f*2.5/(f+1.5*(0.25+0.75*len(d)/avg))
        scores.append(score)
    if method=="bm25":
        order=sorted(range(len(clauses)),key=lambda i:(-scores[i],i))
        return [Evidence("policy_demo.json",None,clauses[i]["text"],clauses[i]["id"]) for i in order[:k]]
    if vector_mode()=="dense_e5":
        query=dense_model().encode(["query: "+question],normalize_embeddings=True)[0]
        vectors=[float(x) for x in dense_passages()@query]
    else:
        vectors=(matrix@v.transform([normalize(question)]).T).toarray().ravel().tolist()
    def rank(values):
        return {i:r for r,i in enumerate(sorted(range(len(values)),key=lambda i:(-values[i],i)),1)}
    lexical,vector=rank(scores),rank(vectors)
    order=sorted(range(len(clauses)),key=lambda i:vector[i] if method=="vector" else -(1/(60+lexical[i])+1/(60+vector[i])))
    return [Evidence("policy_demo.json",None,clauses[i]["text"],clauses[i]["id"]) for i in order[:k]]
