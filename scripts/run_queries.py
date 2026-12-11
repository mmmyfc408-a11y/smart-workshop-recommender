"""
Run every SPARQL query in queries/*.rq on the inferred ontology.

    python scripts/run_reasoner.py   # first: creates results/inferred_ontology.owl
    python scripts/run_queries.py

Writes results/query_results.txt
"""
import glob
import os
import sys
from rdflib import Graph
from swr_common import ROOT, RESULTS

inferred = os.path.join(RESULTS, "inferred_ontology.owl")
if not os.path.exists(inferred):
    sys.exit("Run scripts/run_reasoner.py first (it creates results/inferred_ontology.owl).")

g = Graph()
g.parse(inferred, format="xml")

out = []
for path in sorted(glob.glob(os.path.join(ROOT, "queries", "*.rq"))):
    text = open(path, encoding="utf-8").read()
    question = text.splitlines()[0].lstrip("# ")
    res = g.query(text)
    cols = [str(v) for v in res.vars]
    table = [[str(c) if c is not None else "" for c in row] for row in res]
    widths = [max([len(h)] + [len(r[i]) for r in table]) for i, h in enumerate(cols)]
    out.append(f"=== {os.path.basename(path)} ===\n{question}")
    out.append("  ".join(h.ljust(w) for h, w in zip(cols, widths)))
    out.append("  ".join("-" * w for w in widths))
    out += ["  ".join(c.ljust(w) for c, w in zip(r, widths)) for r in table] or ["(no results)"]
    out.append(f"({len(table)} rows)\n")

report = "\n".join(out)
print(report)
with open(os.path.join(RESULTS, "query_results.txt"), "w", encoding="utf-8") as f:
    f.write(report + "\n")
