"""Shared helpers: load the ontology in a fresh world and run the HermiT reasoner."""
import os
from owlready2 import World, sync_reasoner_hermit, OwlReadyInconsistentOntologyError

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OWL_PATH = os.path.join(ROOT, "ontology", "smart_workshop_recommender.owl")
RESULTS = os.path.join(ROOT, "results")


def load(path=OWL_PATH):
    """Load the ontology into a new, empty world so runs never affect each other."""
    world = World()
    onto = world.get_ontology("file://" + os.path.abspath(path)).load()
    return world, onto


def reason(world, onto):
    """Run HermiT (bundled with owlready2, needs Java). Returns True if consistent."""
    try:
        with onto:
            sync_reasoner_hermit(world, infer_property_values=True, debug=0)
        return True
    except OwlReadyInconsistentOntologyError:
        return False


def names(items):
    return sorted(i.name for i in items)


def matching(student):
    """Workshops on the student's interests (any level). Recommended ones are a sub-property."""
    return sorted(set(names(student.hasMatchingWorkshop)) | set(names(student.hasRecommendedWorkshop)))


def inferred_types(ind, onto):
    """All named classes of an individual after reasoning, including inherited superclasses."""
    out = set()
    for c in ind.is_a:
        if hasattr(c, "ancestors"):
            out |= {a.name for a in c.ancestors() if a.namespace is onto}
    return sorted(out)
