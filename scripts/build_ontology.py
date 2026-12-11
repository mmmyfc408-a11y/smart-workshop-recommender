"""
Build the Smart Workshop Recommender ontology (OWL, RDF/XML) from the CSV files in data/.

Run from the project root:
    python scripts/build_ontology.py

Output: ontology/smart_workshop_recommender.owl  (asserted facts only, no inferences)
"""
import csv
import os
from owlready2 import (
    get_ontology, Thing, ObjectProperty, DataProperty, FunctionalProperty,
    AllDifferent, AllDisjoint, ConstrainedDatatype, PropertyChain, Imp, Or,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "ontology", "smart_workshop_recommender.owl")
IRI = "http://example.org/smart-workshop-recommender.owl#"


def rows(name):
    with open(os.path.join(DATA, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def split(v):
    return [x.strip() for x in (v or "").split(";") if x.strip()]


onto = get_ontology(IRI)

with onto:
    # ------------------------------------------------------------------ classes
    class Person(Thing):
        comment = ["Any person in the system."]

    class Student(Person):
        comment = ["A student who can attend workshops."]

    class Instructor(Person):
        comment = ["A person who delivers workshops."]

    class Workshop(Thing):
        comment = ["A training workshop offered to students."]

    class Topic(Thing):
        comment = ["A subject that a workshop covers or a student is interested in."]

    class AITopic(Topic): pass
    class ProgrammingTopic(Topic): pass
    class SecurityTopic(Topic): pass
    class DataTopic(Topic): pass

    class Track(Thing):
        comment = ["A study track (specialisation) of a student."]

    class Level(Thing):
        comment = ["A skill level: Beginner, Intermediate or Advanced."]

    # disjointness axioms
    AllDisjoint([Person, Workshop, Topic, Track, Level])
    AllDisjoint([Student, Instructor])
    AllDisjoint([AITopic, ProgrammingTopic, SecurityTopic, DataTopic])

    # ------------------------------------------------------- object properties
    class hasTrack(ObjectProperty, FunctionalProperty):
        domain = [Student]; range = [Track]
        comment = ["The track a student is enrolled in (exactly one)."]

    class hasLevel(ObjectProperty, FunctionalProperty):
        domain = [Or([Student, Workshop])]; range = [Level]
        comment = ["Skill level of a student, or the level a workshop is designed for (one value only)."]

    class coreTopic(ObjectProperty):
        domain = [Track]; range = [Topic]
        comment = ["A main topic of a track."]

    class interestedIn(ObjectProperty):
        domain = [Student]; range = [Topic]
        comment = ["A topic the student is interested in (asserted, or inferred by rule R1 from the student's track)."]

    class coversTopic(ObjectProperty):
        domain = [Workshop]; range = [Topic]
        comment = ["A topic covered by a workshop."]

    class isTopicOf(ObjectProperty):
        domain = [Topic]; range = [Workshop]
        inverse_property = coversTopic
        comment = ["Inverse of coversTopic."]

    class deliveredBy(ObjectProperty):
        domain = [Workshop]; range = [Instructor]

    class teaches(ObjectProperty):
        domain = [Instructor]; range = [Workshop]
        inverse_property = deliveredBy

    class expertIn(ObjectProperty):
        domain = [Instructor]; range = [Topic]

    class hasMatchingWorkshop(ObjectProperty):
        domain = [Student]; range = [Workshop]
        comment = ["INFERRED: a workshop that covers a topic the student is interested in (any level)."]

    class hasRecommendedWorkshop(hasMatchingWorkshop):
        domain = [Student]; range = [Workshop]
        comment = ["INFERRED by rule R2: a workshop on one of the student's interests AND at the student's level."]

    class isRecommendedTo(ObjectProperty):
        domain = [Workshop]; range = [Student]
        inverse_property = hasRecommendedWorkshop

    # Property chain axiom (OWL 2):
    # PC1: interestedIn o isTopicOf  ->  hasMatchingWorkshop
    hasMatchingWorkshop.property_chain.append(PropertyChain([interestedIn, isTopicOf]))

    # --------------------------------------------------------- data properties
    class durationHours(DataProperty, FunctionalProperty):
        domain = [Workshop]; range = [int]

    class deliveryMode(DataProperty, FunctionalProperty):
        domain = [Workshop]; range = [str]
        comment = ['"Online" or "Onsite".']

    # --------------------------------------------------------------- individuals
    Beginner = Level("Beginner")
    Intermediate = Level("Intermediate")
    Advanced = Level("Advanced")
    AllDifferent([Beginner, Intermediate, Advanced])

    topic_cls = {"AITopic": AITopic, "ProgrammingTopic": ProgrammingTopic,
                 "SecurityTopic": SecurityTopic, "DataTopic": DataTopic}
    for r in rows("topics.csv"):
        t = topic_cls[r["category"]](r["id"]); t.label = [r["label"]]

    for r in rows("tracks.csv"):
        tr = Track(r["id"]); tr.label = [r["label"]]
        tr.coreTopic = [onto[r["core_topic"]]]

    for r in rows("instructors.csv"):
        i = Instructor(r["id"]); i.label = [r["label"]]
        i.expertIn = [onto[x] for x in split(r["expert_in"])]

    # Workshops are asserted ONLY as Workshop; their categories are inferred.
    for r in rows("workshops.csv"):
        w = Workshop(r["id"]); w.label = [r["label"]]
        w.coversTopic = [onto[x] for x in split(r["topics"])]
        w.hasLevel = onto[r["level"]]
        w.durationHours = int(r["duration_hours"])
        w.deliveryMode = r["delivery_mode"]
        w.deliveredBy = [onto[r["instructor"]]]

    # Students are asserted ONLY as Student; everything else is inferred.
    for r in rows("students.csv"):
        s = Student(r["id"]); s.label = [r["label"]]
        s.hasTrack = onto[r["track"]]
        s.hasLevel = onto[r["level"]]
        s.interestedIn = [onto[x] for x in split(r["interests"])]

    # ------------------------------------------------ defined classes (≡ axioms)
    class AIWorkshop(Workshop):
        equivalent_to = [Workshop & coversTopic.some(AITopic)]

    class ProgrammingWorkshop(Workshop):
        equivalent_to = [Workshop & coversTopic.some(ProgrammingTopic)]

    class SecurityWorkshop(Workshop):
        equivalent_to = [Workshop & coversTopic.some(SecurityTopic)]

    class DataWorkshop(Workshop):
        equivalent_to = [Workshop & coversTopic.some(DataTopic)]

    class BeginnerFriendlyWorkshop(Workshop):
        equivalent_to = [Workshop & hasLevel.value(Beginner)]

    class ShortWorkshop(Workshop):
        comment = ["A workshop of 2 hours or less."]
        equivalent_to = [Workshop & durationHours.some(ConstrainedDatatype(int, max_inclusive=2))]

    class OnlineWorkshop(Workshop):
        equivalent_to = [Workshop & deliveryMode.value("Online")]

    class QuickStartWorkshop(Workshop):
        comment = ["Beginner level, short and online: easy to start with."]
        equivalent_to = [BeginnerFriendlyWorkshop & ShortWorkshop & OnlineWorkshop]

    class RecommendedWorkshop(Workshop):
        comment = ["A workshop recommended to at least one student."]
        equivalent_to = [Workshop & isRecommendedTo.some(Student)]

    class AIStudent(Student):
        equivalent_to = [Student & hasTrack.value(onto["AI_Track"])]

    class SecurityStudent(Student):
        equivalent_to = [Student & hasTrack.value(onto["Security_Track"])]

    class BeginnerStudent(Student):
        equivalent_to = [Student & hasLevel.value(Beginner)]

    class StudentWithRecommendation(Student):
        equivalent_to = [Student & hasRecommendedWorkshop.some(Workshop)]

    # ------------------------------------------------------------- SWRL rules
    # R1: a student is interested in the core topics of their track.
    r1 = Imp()
    r1.set_as_rule("Student(?s), hasTrack(?s, ?tr), coreTopic(?tr, ?t) -> interestedIn(?s, ?t)")
    r1.label = ["R1_track_core_topic_is_an_interest"]

    # R2: a workshop on one of the student's interests, at the student's level, is recommended.
    r2 = Imp()
    r2.set_as_rule(
        "Student(?s), interestedIn(?s, ?t), Workshop(?w), coversTopic(?w, ?t), "
        "hasLevel(?s, ?l), hasLevel(?w, ?l) -> hasRecommendedWorkshop(?s, ?w)"
    )
    r2.label = ["R2_recommend_workshop_on_interest_at_student_level"]

onto.metadata.comment = [
    "Smart Workshop Recommender - CF321 Project 2 (Knowledge Representation and Reasoning). "
    "Recommends workshops to students from their interests, track and level."
]
onto.metadata.label = ["Smart Workshop Recommender"]

onto.save(file=OUT, format="rdfxml")
print("Saved", OUT)
