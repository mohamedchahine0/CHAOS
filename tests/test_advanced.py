from agents.mixed_benchmark import run_mixed
from evaluation.advanced import bleu4,rouge_l,compare_retrievers,evaluate_generation
import evaluation.advanced as adv

def test_mixed():
    r=run_mixed()
    assert r["n"]==r["correct"]==1000
    assert r["statuses"]==r["expected_distribution"]
    assert r["exceptions"]["DUPLICATE_IN_BATCH"]==60

def test_metrics():
    assert bleu4("un deux trois quatre","un deux trois quatre")==1
    assert rouge_l("un deux","un deux")==1
    assert bleu4("un deux","abc xyz")==0
    assert rouge_l("un deux","abc xyz")==0

def test_retriever_comparison():
    r=compare_retrievers()
    assert len(r)==6 and all(x["n"]==20 for x in r)
    assert {x["method"] for x in r}=={"bm25","vector","hybrid"}

def test_generation_report(monkeypatch):
    monkeypatch.setattr(adv,"answer_question",lambda *args:("Du 1 janvier au 31 décembre 2026 inclus.\nSources : [C01]",[],"generated_unverified"))
    r=evaluate_generation(1)
    assert r["generated"]==1 and r["citation_recall"]==1 and r["bleu4"]==1

def test_fallback_not_measured_as_llm(monkeypatch):
    monkeypatch.setattr(adv,"answer_question",lambda *args:("Clause exacte",[],"extractive_fallback"))
    r=evaluate_generation(20)
    assert r["generated"]==0 and r["attempted"]==1 and r["bleu4"] is None

def test_guardrail_rejections_do_not_stop_benchmark(monkeypatch):
    monkeypatch.setattr(adv,"answer_question",lambda *args:("Clause exacte",[],"extractive_guardrail"))
    r=evaluate_generation(20)
    assert r["attempted"]==20 and r["guardrail_rejections"]==20 and r["generated"]==0

def test_selected_not_counted_as_generation(monkeypatch):
    monkeypatch.setattr(adv,"answer_question",lambda *args:("Clause exacte\nSources : [C01]",[],"selected_grounded"))
    r=evaluate_generation(1)
    assert r["selected"]==1 and r["generated"]==0 and r["fallbacks"]==0
    assert r["selection_citation_recall"]==1 and r["bleu4"] is None
