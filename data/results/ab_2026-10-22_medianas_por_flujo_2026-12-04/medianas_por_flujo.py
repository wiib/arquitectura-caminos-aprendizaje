# Réplica de solo lectura de _normalized() de analyze_paired_evaluation.py para las métricas de la tabla T-13.
import json, statistics, sys
from pathlib import Path
root = Path(sys.argv[1])
sel = json.loads((root / "data/results/ab_2026-10-22_paired_selection.json").read_text(encoding="utf-8"))["selected"]

def bundle_of(res):
    sf = res.get("skeleton_first") or {}
    return sf.get("bundle") or (sf.get("materialization") or {}).get("bundle") or {}

def norm(res, arm):
    block = (res.get("comparison") or {}).get(arm) or {}
    if arm == "skeleton_first":
        sk = res.get("skeleton") or {}; mat = (res.get("skeleton_first") or {}).get("materialization") or {}
        tot = mat.get("totals") or {}; met = sk.get("metrics") or {}; b = bundle_of(res)
        words, arts = b.get("word_count", 0), b.get("artifact_count", 0)
        cost = round(met.get("estimated_cost_usd", 0) + tot.get("estimated_cost_usd", 0), 6)
        fb = {"tokens": met.get("total_tokens_consumed", 0) + tot.get("total_tokens", 0), "cost_usd": cost,
              "wall_ms": (sk.get("wall_ms") or 0) + (mat.get("wall_ms") or 0)}
    else:
        base = res.get("baseline") or {}; met = base.get("metrics") or {}; b = base.get("bundle") or {}
        words, arts = b.get("word_count", 0), b.get("artifact_count", 0)
        cost = met.get("estimated_cost_usd", 0)
        fb = {"tokens": met.get("total_tokens_consumed", 0), "cost_usd": cost, "wall_ms": base.get("wall_ms", 0)}
    fb["cost_per_1k_words"] = round(cost / words * 1000, 6) if words else None
    fb["cost_per_artifact"] = round(cost / arts, 6) if arts else None
    fb["_from_block"] = sorted(k for k, v in block.items() if v is not None)
    fb.update({k: v for k, v in block.items() if v is not None})
    return fb

runs = []
for s in sel:
    p = root / ("data/" + s["results_path"].rsplit("/data/", 1)[1])
    d = json.loads(p.read_text(encoding="utf-8"))
    runs.append({"obj": s["objective_id"], "sf": norm(d, "skeleton_first"), "os": norm(d, "one_shot")})
print("pares", len(runs), "| claves del bloque comparison:", runs[0]["sf"]["_from_block"])
for m in ["tokens", "wall_ms", "cost_usd", "cost_per_1k_words", "cost_per_artifact"]:
    r = {}
    for arm in ["sf", "os"]:
        vals = [x[arm][m] for x in runs]
        by = {}
        for x in runs: by.setdefault(x["obj"], []).append(x[arm][m])
        r[arm] = (statistics.median(vals), statistics.median([statistics.median(v) for v in by.values()]))
    # diferencia por objetivo, para comprobar contra el JSON del análisis
    by = {}
    for x in runs: by.setdefault(x["obj"], {"sf": [], "os": []}); by[x["obj"]]["sf"].append(x["sf"][m]); by[x["obj"]]["os"].append(x["os"][m])
    delta = statistics.median([statistics.median(v["sf"]) - statistics.median(v["os"]) for v in by.values()])
    print(f"{m}: 34 pares SF={r['sf'][0]!r} OS={r['os'][0]!r} | med. de medianas por obj. SF={r['sf'][1]!r} OS={r['os'][1]!r} | delta={delta!r}")
