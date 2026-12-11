"""
Live "change a fact" helper: change one fact, rerun the reasoner, compare before/after.
The ontology file itself is NOT modified.

Examples:
    python scripts/what_if.py --student Youssef --level Intermediate
    python scripts/what_if.py --student Youssef --add-interest Python
    python scripts/what_if.py --student Sara --track Security_Track
"""
import argparse
from swr_common import load, reason, names, inferred_types

ap = argparse.ArgumentParser()
ap.add_argument("--student", required=True)
ap.add_argument("--level", choices=["Beginner", "Intermediate", "Advanced"])
ap.add_argument("--add-interest")
ap.add_argument("--track")
args = ap.parse_args()


def snapshot(change=False):
    w, o = load()
    s = o[args.student]
    if s is None:
        raise SystemExit(f"No individual called {args.student}")
    if change:
        if args.level:
            s.hasLevel = o[args.level]
        if args.add_interest:
            s.interestedIn.append(o[args.add_interest])
        if args.track:
            s.hasTrack = o[args.track]
    if not reason(w, o):
        return {"consistent": False}
    return {
        "consistent": True,
        "level": s.hasLevel.name,
        "track": s.hasTrack.name,
        "interests": names(s.interestedIn),
        "classes": [c for c in inferred_types(s, o) if c not in ("Student", "Person")],
        "recommended": names(s.hasRecommendedWorkshop),
    }


before, after = snapshot(False), snapshot(True)
print(f"Student: {args.student}")
for key in ["consistent", "level", "track", "interests", "classes", "recommended"]:
    b, a = before.get(key), after.get(key)
    mark = "  <-- changed" if b != a else ""
    print(f"{key:12s} before: {b}\n{'':12s} after : {a}{mark}")
