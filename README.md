# Smart Workshop Recommender

**CF321 Fundamentals of Artificial Intelligence — Project 2: Knowledge Representation and Reasoning**

An OWL 2 ontology that recommends training workshops to students based on their **interests**, their **study track** and their **skill level**. A reasoner (HermiT) classifies workshops and students and infers the recommendations automatically from logical axioms and SWRL rules.

| Team member | Student ID | Part |
|---|---|---|
| Mahmoud Ahmed Farouk | 24030114 | Problem definition and competency questions |
| Mostafa Ahmed Rayad | 24030102 | Classes, properties and individuals |
| Yousef Mohamed Abdelraouf | 24030311 | Axioms, defined classes and SWRL rules |
| Mohamed Moharram | 24030353 | Reasoning, SPARQL queries and tests |

---

## 1. Problem definition

Faculties and student clubs announce many workshops (AI, programming, security, data). Students often do not know which ones fit them: a beginner joins an advanced workshop and gets lost, or misses a workshop on exactly the topic they care about.

**Goal:** represent students, workshops, topics, tracks and levels as knowledge, and let a reasoner decide which workshops to recommend to each student.

**Intended users**
- **Students**: get a personal list of workshops that match their interests and level.
- **Workshop organisers / academic advisors**: see which workshops fit which students, and which workshops nobody is a good match for.

**Competency questions** (the questions the system answers)

| # | Question | Answered by |
|---|---|---|
| CQ1 | Which workshops are recommended to each student? | `q1_recommendations_per_student.rq` |
| CQ2 | Which workshops are recommended to one given student? | `q2_recommendations_for_youssef.rq` |
| CQ3 | Which workshops match a student's interests but are at the wrong level? | `q3_matching_but_wrong_level.rq` |
| CQ4 | Which category (AI, Programming, Security, Data) does each workshop belong to? | `q4_workshop_categories.rq` |
| CQ5 | Which workshops are a quick start (beginner, 2 hours or less, online)? | `q5_quick_start_workshops.rq` |
| CQ6 | How many students is each workshop recommended to? | `q6_students_per_workshop.rq` |
| CQ7 | What is each student interested in, including interests that come from their track? | `q7_student_interests.rq` |

---

## 2. Ontology model

File: [`ontology/smart_workshop_recommender.owl`](ontology/smart_workshop_recommender.owl) (RDF/XML, opens in Protégé).
Namespace: `http://example.org/smart-workshop-recommender.owl#`

### Classes

```
Thing
├── Person
│   ├── Student
│   │   ├── AIStudent                 ≡ Student and hasTrack value AI_Track
│   │   ├── SecurityStudent           ≡ Student and hasTrack value Security_Track
│   │   ├── BeginnerStudent           ≡ Student and hasLevel value Beginner
│   │   └── StudentWithRecommendation ≡ Student and hasRecommendedWorkshop some Workshop
│   └── Instructor
├── Workshop
│   ├── AIWorkshop                ≡ Workshop and coversTopic some AITopic
│   ├── ProgrammingWorkshop       ≡ Workshop and coversTopic some ProgrammingTopic
│   ├── SecurityWorkshop          ≡ Workshop and coversTopic some SecurityTopic
│   ├── DataWorkshop              ≡ Workshop and coversTopic some DataTopic
│   ├── BeginnerFriendlyWorkshop  ≡ Workshop and hasLevel value Beginner
│   ├── ShortWorkshop             ≡ Workshop and durationHours some xsd:integer[<= 2]
│   ├── OnlineWorkshop            ≡ Workshop and deliveryMode value "Online"
│   ├── QuickStartWorkshop        ≡ BeginnerFriendlyWorkshop and ShortWorkshop and OnlineWorkshop
│   └── RecommendedWorkshop       ≡ Workshop and isRecommendedTo some Student
├── Topic
│   ├── AITopic          (MachineLearning, DeepLearning, NLP)
│   ├── ProgrammingTopic (Python, WebDevelopment)
│   ├── SecurityTopic    (NetworkSecurity, EthicalHacking)
│   └── DataTopic        (DataAnalysis, DataVisualization)
├── Track  (AI_Track, Software_Track, Security_Track, DataScience_Track)
└── Level  (Beginner, Intermediate, Advanced)
```

Students and workshops are asserted **only** as `Student` / `Workshop`. Every subclass they end up in is **inferred** by the reasoner.

### Object properties

| Property | Domain → Range | Characteristics |
|---|---|---|
| `hasTrack` | Student → Track | functional |
| `hasLevel` | (Student or Workshop) → Level | functional |
| `interestedIn` | Student → Topic | asserted, and inferred by rule R1 |
| `coversTopic` | Workshop → Topic | inverse: `isTopicOf` |
| `coreTopic` | Track → Topic | |
| `deliveredBy` | Workshop → Instructor | inverse: `teaches` |
| `expertIn` | Instructor → Topic | |
| `hasMatchingWorkshop` | Student → Workshop | **inferred** by property chain PC1 |
| `hasRecommendedWorkshop` | Student → Workshop | **inferred** by rule R2; sub-property of `hasMatchingWorkshop`; inverse: `isRecommendedTo` |

### Data properties

| Property | Domain → Range |
|---|---|
| `durationHours` | Workshop → xsd:integer (functional) |
| `deliveryMode` | Workshop → xsd:string (`"Online"` / `"Onsite"`, functional) |

### Logical axioms and rules

- **Disjointness:** `Person`, `Workshop`, `Topic`, `Track`, `Level` are pairwise disjoint; `Student` and `Instructor` are disjoint; the four topic categories are disjoint.
- **AllDifferent:** `Beginner`, `Intermediate`, `Advanced` are different individuals.
- **Equivalent-class (defined class) axioms:** the 13 `≡` classes above.
- **Property chain PC1:** `interestedIn o isTopicOf → hasMatchingWorkshop`
  (if a student is interested in a topic, and that topic is covered by a workshop, the workshop matches the student).
- **SWRL rule R1** (track → interest):
  `Student(?s) ^ hasTrack(?s, ?tr) ^ coreTopic(?tr, ?t) -> interestedIn(?s, ?t)`
- **SWRL rule R2** (recommendation):
  `Student(?s) ^ interestedIn(?s, ?t) ^ Workshop(?w) ^ coversTopic(?w, ?t) ^ hasLevel(?s, ?l) ^ hasLevel(?w, ?l) -> hasRecommendedWorkshop(?s, ?w)`

### Data (individuals)

The individuals come from the CSV files in [`data/`](data/) and are built into the OWL file by `scripts/build_ontology.py`.

| Student | Track | Level | Asserted interests |
|---|---|---|---|
| Ahmed | AI_Track | Beginner | Python |
| Sara | AI_Track | Advanced | DeepLearning, NLP |
| Omar | Security_Track | Intermediate | EthicalHacking |
| Nour | DataScience_Track | Intermediate | WebDevelopment |
| Youssef | Software_Track | Beginner | (none) |

| Workshop | Topics | Level | Hours | Mode |
|---|---|---|---|---|
| WS_ML_Intro | MachineLearning | Beginner | 2 | Online |
| WS_DL_Advanced | DeepLearning | Advanced | 4 | Onsite |
| WS_NLP_Basics | NLP | Intermediate | 3 | Online |
| WS_Python_Start | Python | Beginner | 2 | Onsite |
| WS_Web_FullStack | WebDevelopment | Intermediate | 6 | Onsite |
| WS_NetSec_101 | NetworkSecurity | Beginner | 2 | Online |
| WS_Hacking_Lab | EthicalHacking | Intermediate | 3 | Onsite |
| WS_Data_Viz | DataVisualization, Python | Beginner | 2 | Online |
| WS_Data_Analysis_Pro | DataAnalysis | Intermediate | 3 | Onsite |

Track core topics: AI_Track → MachineLearning, Software_Track → WebDevelopment, Security_Track → NetworkSecurity, DataScience_Track → DataAnalysis.

---

## 3. Reasoning results

Reasoner: **HermiT**. The ontology is **consistent**. Full output: [`results/reasoning_output.txt`](results/reasoning_output.txt).

**Recommendations (rule R2)**

| Student | Recommended | Matching but wrong level |
|---|---|---|
| Ahmed (Beginner) | WS_ML_Intro, WS_Python_Start, WS_Data_Viz | — |
| Sara (Advanced) | WS_DL_Advanced | WS_ML_Intro, WS_NLP_Basics |
| Omar (Intermediate) | WS_Hacking_Lab | WS_NetSec_101 |
| Nour (Intermediate) | WS_Web_FullStack, WS_Data_Analysis_Pro | — |
| Youssef (Beginner) | — | WS_Web_FullStack |

**Other inferred facts (examples)**
- Ahmed `interestedIn` MachineLearning (rule R1, from AI_Track), so he gets WS_ML_Intro even though he never asked for ML.
- WS_Data_Viz is both a `DataWorkshop` and a `ProgrammingWorkshop` (it covers two topics) and a `QuickStartWorkshop`.
- Ahmed and Sara are `AIStudent`; Ahmed and Youssef are `BeginnerStudent`; Youssef is not a `StudentWithRecommendation`.
- `RecommendedWorkshop` = all workshops except WS_NLP_Basics and WS_NetSec_101.

SPARQL results for all competency questions: [`results/query_results.txt`](results/query_results.txt).

---

## 4. Test cases

Run `python scripts/run_tests.py`. Each test loads a fresh copy of the ontology. Output: [`results/test_results.txt`](results/test_results.txt). Current result: **11/11 pass**.

| ID | Type | Change / check | Expected result |
|---|---|---|---|
| T1 | Consistency | Original ontology | Consistent |
| T2 | Inference | WS_Data_Viz categories | DataWorkshop and ProgrammingWorkshop |
| T3 | Inference | QuickStartWorkshop members | WS_Data_Viz, WS_ML_Intro, WS_NetSec_101 |
| T4 | Rule R1 | Ahmed's interests | includes MachineLearning (inferred) |
| T5 | Rule R2 | All recommendations | as in the table above |
| T6 | Level filter | Sara and WS_ML_Intro | matching, but not recommended |
| T7 | **Changed fact** | Youssef `hasLevel` Beginner → Intermediate | recommendations: none → WS_Web_FullStack |
| T8 | **Changed fact** | add Youssef `interestedIn` Python | WS_Python_Start, WS_Data_Viz |
| T9 | **Changed fact** | WS_NLP_Basics `durationHours` 3 → 2 | becomes a ShortWorkshop |
| T10 | Inconsistency | Ahmed typed as Student and Instructor | Inconsistent (disjoint classes) |
| T11 | Inconsistency | Ahmed given a second level | Inconsistent (functional property + AllDifferent) |

---

## 5. How to reproduce

### Option A — Protégé (no code)

1. Install [Protégé 5.6](https://protege.stanford.edu/) (HermiT is included).
2. `File → Open` → `ontology/smart_workshop_recommender.owl`.
3. `Reasoner → HermiT`, then `Reasoner → Start reasoner`.
4. Inferred facts appear in **yellow**:
   - `Entities → Individuals → Youssef/Ahmed/...` shows inferred types and inferred `hasRecommendedWorkshop` values.
   - `Entities → Classes → RecommendedWorkshop → Instances`.
5. The SWRL rules are under `Window → Views → Ontology views → Rules` (or the SWRLTab).
6. `Window → Tabs → DL Query` and try:
   - `Workshop and isRecommendedTo value Youssef`
   - `Student and hasRecommendedWorkshop value WS_Web_FullStack`
   - `QuickStartWorkshop`
   - `Workshop and coversTopic some AITopic`
   - `Student and interestedIn value MachineLearning`

   (Tick **Instances**. Protégé's built-in *SPARQL Query* tab only sees asserted triples, so use the DL Query tab for inferred results, or the Python scripts below.)

**Changed-fact test in Protégé:** select `Youssef`, change `hasLevel` from `Beginner` to `Intermediate`, then `Reasoner → Synchronize reasoner`. `Workshop and isRecommendedTo value Youssef` now returns `WS_Web_FullStack`, and Youssef is now a `StudentWithRecommendation` instead of a `BeginnerStudent`.

### Option B — Python

Needs Python 3.9+ and Java 8+ (HermiT runs on Java).

```bash
pip install -r requirements.txt
python scripts/build_ontology.py      # CSV data -> ontology/smart_workshop_recommender.owl
python scripts/run_reasoner.py        # consistency + inferences -> results/
python scripts/run_queries.py         # SPARQL competency questions -> results/query_results.txt
python scripts/run_tests.py           # 11 test cases -> results/test_results.txt
```

Changed-fact helper (does not modify the OWL file):

```bash
python scripts/what_if.py --student Youssef --level Intermediate
python scripts/what_if.py --student Youssef --add-interest Python
python scripts/what_if.py --student Sara --track Security_Track
```

---

## 6. Integrated application (bonus)

A small web app, [`app/recommender_app.py`](app/recommender_app.py), uses the reasoner's result in a visible step: a student picks their name and sees the workshops that HermiT recommends for them, with the reason for each one.

**How it is connected to the reasoner.** Every time the page loads, the app reads `ontology/smart_workshop_recommender.owl` from disk, runs HermiT on it (through owlready2, the same `scripts/swr_common.py` used by the other scripts) and shows the inferred `hasRecommendedWorkshop` values (rule R2). No recommendation is computed in Python. Inferred facts are highlighted in yellow, as in Protégé.

What the page shows for the chosen student:
- track, level, interests (inferred ones in yellow, e.g. interests from the track by rule R1) and inferred classes such as `BeginnerStudent`;
- **recommended workshops**, each with its inferred categories and the reason: which interest it matches, where that interest came from (data or rule R1), and that the levels are equal (rule R2);
- workshops that match the interests but not the level (property chain PC1);
- a **Try a change** box (level, track, add an interest) that changes the fact in memory, reruns HermiT and shows the recommendations before and after; the OWL file is not modified;
- an overview of all students and their inferred recommendations.

**Run it** (needs the same setup as Option B: Python 3.9+, Java 8+, `pip install -r requirements.txt`; the app itself uses only the Python standard library):

```bash
python app/recommender_app.py              # opens http://localhost:8000 in the browser
python app/recommender_app.py --check      # text-only self check, no browser
python app/recommender_app.py --port 8001  # if port 8000 is busy
python app/recommender_app.py --java "C:\Program Files\Eclipse Adoptium\jdk-17\bin\java.exe"   # example path, if java is not on PATH
```

On Windows use `py` instead of `python` if `python` is not found. Stop the app with `Ctrl+C`.

**Changed-fact demo in the app**
1. Choose **Youssef**: no recommendation; `WS_Web_FullStack` is listed under "matches the interests, but not the level".
2. In Protégé, change Youssef's `hasLevel` from `Beginner` to `Intermediate` and save the file (keep the RDF/XML format).
3. Click **Reload from OWL file** in the app: HermiT runs again on the saved file and `WS_Web_FullStack` is now recommended, with the reason "Software_Track has core topic WebDevelopment (rule R1) ... level matches (rule R2)". Youssef's class changes from `BeginnerStudent` to `StudentWithRecommendation`.
4. Without Protégé: in **Try a change**, set Level = Intermediate and click **Change and rerun reasoner**.

Change the level back to `Beginner` in Protégé and save to restore the original data.

---

## 7. Repository structure

```
├── ontology/smart_workshop_recommender.owl   the ontology (asserted facts only)
├── data/*.csv                                students, workshops, topics, tracks, instructors
├── queries/*.rq                              SPARQL competency questions
├── app/recommender_app.py                    integrated web app (runs HermiT on the OWL file)
├── scripts/
│   ├── build_ontology.py                     builds the OWL file from the CSV data
│   ├── run_reasoner.py                       consistency check + inferred results
│   ├── run_queries.py                        runs all SPARQL queries
│   ├── run_tests.py                          test cases incl. changed-fact tests
│   ├── what_if.py                            change one fact and compare before/after
│   └── swr_common.py                         shared helpers
└── results/                                  reasoner, query and test outputs
```

## 8. Design notes

- **Open World Assumption:** OWL cannot conclude "Youssef has no recommendation" from missing facts, so there is no `StudentWithoutRecommendation` class; we list such students with a SPARQL query or in the reasoner report instead.
- Rule R1 is written as a SWRL rule rather than a property chain, so that its inferred interests are visible to rule R2 in HermiT.
- Levels must match exactly. A natural extension is to also recommend workshops one level below the student's level.
