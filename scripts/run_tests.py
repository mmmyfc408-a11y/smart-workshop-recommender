"""
Test cases for the Smart Workshop Recommender (consistency, inferences, changed facts).

    python scripts/run_tests.py

Every test loads a fresh copy of the ontology, so a changed fact never leaks into another test.
Writes results/test_results.txt
"""
import os
from swr_common import load, reason, names, matching, inferred_types, RESULTS

results = []


def check(test_id, description, expected, actual):
    ok = expected == actual
    results.append((test_id, ok, description, expected, actual))


# T1 - consistency of the original ontology
w, o = load()
check("T1", "Original ontology is consistent", True, reason(w, o))

# T2 - classification by inheritance / defined classes
check("T2", "WS_Data_Viz is inferred as DataWorkshop AND ProgrammingWorkshop (two topics)",
      True, {"DataWorkshop", "ProgrammingWorkshop"} <= set(inferred_types(o.WS_Data_Viz, o)))
check("T3", "QuickStartWorkshop (beginner + <=2h + online) = WS_Data_Viz, WS_ML_Intro, WS_NetSec_101",
      ["WS_Data_Viz", "WS_ML_Intro", "WS_NetSec_101"], names(o.QuickStartWorkshop.instances()))

# T4 - rule R1: interest inferred from the track
check("T4", "Rule R1: Ahmed (AI_Track) is inferred interestedIn MachineLearning",
      True, o.MachineLearning in o.Ahmed.interestedIn)

# T5 - rule R2: recommendations for every student
expected = {
    "Ahmed": ["WS_Data_Viz", "WS_ML_Intro", "WS_Python_Start"],
    "Nour": ["WS_Data_Analysis_Pro", "WS_Web_FullStack"],
    "Omar": ["WS_Hacking_Lab"],
    "Sara": ["WS_DL_Advanced"],
    "Youssef": [],
}
actual = {s.name: names(s.hasRecommendedWorkshop) for s in o.Student.instances()}
check("T5", "Rule R2: recommended workshops for all students", expected, actual)

# T6 - level filter: matching interest but different level -> not recommended
check("T6", "Sara matches WS_ML_Intro (track interest) but it is NOT recommended (Beginner vs Advanced)",
      (True, False), ("WS_ML_Intro" in matching(o.Sara), o.WS_ML_Intro in o.Sara.hasRecommendedWorkshop))

# T7 - CHANGED FACT: Youssef's level Beginner -> Intermediate
w, o = load(); reason(w, o)
before = names(o.Youssef.hasRecommendedWorkshop)
w, o = load()
o.Youssef.hasLevel = o.Intermediate
reason(w, o)
after = names(o.Youssef.hasRecommendedWorkshop)
check("T7", "Changed fact: Youssef level Beginner -> Intermediate (before -> after)",
      ([], ["WS_Web_FullStack"]), (before, after))

# T8 - CHANGED FACT: add an interest
w, o = load()
o.Youssef.interestedIn.append(o.Python)
reason(w, o)
check("T8", "Changed fact: add Youssef interestedIn Python -> WS_Data_Viz, WS_Python_Start",
      ["WS_Data_Viz", "WS_Python_Start"], names(o.Youssef.hasRecommendedWorkshop))

# T9 - CHANGED FACT on data: WS_NLP_Basics duration 3 -> 2 hours
w, o = load()
o.WS_NLP_Basics.durationHours = 2
reason(w, o)
check("T9", "Changed fact: WS_NLP_Basics duration 3 -> 2 becomes a ShortWorkshop",
      True, "ShortWorkshop" in inferred_types(o.WS_NLP_Basics, o))

# T10 - NEGATIVE: a student who is also an Instructor (disjoint classes)
w, o = load()
o.Ahmed.is_a.append(o.Instructor)
check("T10", "Inconsistency: Ahmed asserted as Student AND Instructor (disjoint)", False, reason(w, o))

# T11 - NEGATIVE: two different levels for one student (hasLevel is functional)
w, o = load()
o._add_obj_triple_spo(o.Ahmed.storid, o.hasLevel.storid, o.Advanced.storid)
check("T11", "Inconsistency: Ahmed has two levels (functional property + AllDifferent)", False, reason(w, o))

lines = []
for tid, ok, desc, exp, act in results:
    lines.append(f"[{'PASS' if ok else 'FAIL'}] {tid}: {desc}")
    if not ok or tid in ("T7",):
        lines.append(f"        expected: {exp}\n        actual  : {act}")
passed = sum(r[1] for r in results)
lines.append(f"\n{passed}/{len(results)} tests passed")
report = "\n".join(lines)
print(report)
os.makedirs(RESULTS, exist_ok=True)
with open(os.path.join(RESULTS, "test_results.txt"), "w", encoding="utf-8") as f:
    f.write(report + "\n")
