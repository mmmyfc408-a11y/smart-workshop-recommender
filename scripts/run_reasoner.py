"""
Run the HermiT reasoner on the ontology: consistency check + inferred results.

    python scripts/run_reasoner.py

Writes:
    results/reasoning_output.txt     human-readable report
    results/inferred_ontology.owl    asserted + inferred facts (used by run_queries.py)
"""
import os
import sys
from swr_common import load, reason, names, matching, inferred_types, RESULTS

world, onto = load()
lines = []
p = lines.append

consistent = reason(world, onto)
p("=== Consistency check (HermiT) ===")
p("Ontology is CONSISTENT" if consistent else "Ontology is INCONSISTENT")
if not consistent:
    print("\n".join(lines))
    sys.exit(1)

p("\n=== Inferred classes of each workshop (asserted only as Workshop) ===")
for w in sorted(onto.Workshop.instances(), key=lambda x: x.name):
    types = [t for t in inferred_types(w, onto) if t != "Workshop"]
    p(f"{w.name:22s} -> {', '.join(types)}")

p("\n=== Inferred classes of each student (asserted only as Student) ===")
for s in sorted(onto.Student.instances(), key=lambda x: x.name):
    types = [t for t in inferred_types(s, onto) if t not in ("Student", "Person")]
    p(f"{s.name:10s} -> {', '.join(types) or '(none)'}")

p("\n=== Interests (asserted + inferred by rule R1 from the track) ===")
for s in sorted(onto.Student.instances(), key=lambda x: x.name):
    p(f"{s.name:10s} track={s.hasTrack.name:18s} interests={names(s.interestedIn)}")

p("\n=== Matching workshops (property chain PC1) and recommendations (rule R2) ===")
for s in sorted(onto.Student.instances(), key=lambda x: x.name):
    rec = names(s.hasRecommendedWorkshop)
    not_rec = [w for w in matching(s) if w not in rec]
    p(f"{s.name} (level {s.hasLevel.name})")
    p(f"    recommended          : {rec or 'none'}")
    p(f"    matching, wrong level: {not_rec or 'none'}")

p("\n=== RecommendedWorkshop (defined class) ===")
p(", ".join(names(onto.RecommendedWorkshop.instances())))

report = "\n".join(lines)
print(report)
os.makedirs(RESULTS, exist_ok=True)
with open(os.path.join(RESULTS, "reasoning_output.txt"), "w", encoding="utf-8") as f:
    f.write(report + "\n")
world.save(file=os.path.join(RESULTS, "inferred_ontology.owl"), format="rdfxml")
print("\nSaved results/reasoning_output.txt and results/inferred_ontology.owl")
