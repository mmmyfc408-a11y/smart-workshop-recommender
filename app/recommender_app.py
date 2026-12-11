"""
Smart Workshop Recommender - integrated application (bonus part).

A small web app that runs in your browser. A student picks their name and sees the
workshops that the HermiT reasoner recommends for them, and why.

Every time the page loads, the app reads ontology/smart_workshop_recommender.owl from
disk and runs HermiT on it. Nothing is hard-coded: the recommendations shown are the
hasRecommendedWorkshop values that the reasoner inferred (rule R2).

    python app/recommender_app.py            # opens http://localhost:8000 in your browser
    python app/recommender_app.py --check    # text-only self check (Youssef before/after)

Options:
    --port 8001        use another port if 8000 is busy
    --owl PATH         use another OWL file
    --java PATH        path to java / java.exe if "java" is not on your PATH
    --no-browser       do not open the browser automatically

Live change demo:
    1. Open the OWL file in Protege, change Youssef's hasLevel Beginner -> Intermediate, save (Ctrl+S / Cmd+S).
    2. Click "Reload from OWL file" in the app: WS_Web_FullStack now appears for Youssef.
    Or use the "Try a change" box in the app (changes a fact in memory only, then reruns HermiT).
"""
import argparse
import html
import os
import shutil
import sys
import time
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlencode, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))

import owlready2  # noqa: E402
from swr_common import OWL_PATH, inferred_types, load, names, reason  # noqa: E402

LEVELS = ["Beginner", "Intermediate", "Advanced"]
CATEGORY_CLASSES = ["AIWorkshop", "ProgrammingWorkshop", "SecurityWorkshop", "DataWorkshop",
                    "BeginnerFriendlyWorkshop", "ShortWorkshop", "OnlineWorkshop", "QuickStartWorkshop"]


# --------------------------------------------------------------------------------------
# Reasoning: load the OWL file, optionally change one fact, run HermiT, read the results
# --------------------------------------------------------------------------------------
def run_reasoner(owl_path, student_name=None, change=None):
    """Load the ontology fresh from disk, apply an optional in-memory change, run HermiT.

    change = {"level": ..., "track": ..., "add_interest": ...} (any key may be missing).
    Returns a dict with everything the page needs. All recommendations come from the
    reasoner's inferred hasRecommendedWorkshop values.
    """
    started = time.time()
    world, onto = load(owl_path)

    students = sorted(s.name for s in onto.Student.instances())
    if not students:
        raise ValueError("No individuals of class Student were found in the OWL file.")
    if student_name not in students:
        student_name = students[0]
    s = onto[student_name]

    # Facts as written in the file (asserted), recorded BEFORE the reasoner runs,
    # so that the page can mark which facts were inferred.
    asserted_interests = set(names(s.interestedIn))
    applied = []
    if change:
        if change.get("level") and change["level"] != s.hasLevel.name:
            applied.append(f"hasLevel {s.hasLevel.name} -> {change['level']}")
            s.hasLevel = onto[change["level"]]
        if change.get("track") and change["track"] != s.hasTrack.name:
            applied.append(f"hasTrack {s.hasTrack.name} -> {change['track']}")
            s.hasTrack = onto[change["track"]]
        if change.get("add_interest") and change["add_interest"] not in asserted_interests:
            applied.append(f"add interestedIn {change['add_interest']}")
            s.interestedIn.append(onto[change["add_interest"]])
            asserted_interests.add(change["add_interest"])

    options = {
        "levels": [l for l in LEVELS if onto[l] is not None],
        "tracks": sorted(t.name for t in onto.Track.instances()),
        "topics": sorted(t.name for t in onto.Topic.instances()),
    }

    consistent = reason(world, onto)
    out = {
        "consistent": consistent,
        "student": student_name,
        "students": students,
        "applied": applied,
        "options": options,
        "seconds": round(time.time() - started, 1),
    }
    if not consistent:
        return out

    def workshop_info(w):
        cats = [c for c in inferred_types(w, onto) if c in CATEGORY_CLASSES]
        return {
            "name": w.name,
            "topics": names(w.coversTopic),
            "level": w.hasLevel.name if w.hasLevel else "?",
            "hours": w.durationHours,
            "mode": w.deliveryMode,
            "classes": sorted(cats, key=CATEGORY_CLASSES.index),
        }

    track = s.hasTrack.name if s.hasTrack else "?"
    level = s.hasLevel.name if s.hasLevel else "?"
    track_topics = set(names(s.hasTrack.coreTopic)) if s.hasTrack else set()
    interests = names(s.interestedIn)  # asserted + inferred by rule R1

    def why_topic(t):
        if t in asserted_interests:
            return f"{student_name} is interested in {t} (stated in the data)"
        if t in track_topics:
            return f"{track} has core topic {t}, so {student_name} is interested in it (rule R1, inferred)"
        return f"{student_name} is interested in {t} (inferred)"

    recommended = []
    for w in sorted(s.hasRecommendedWorkshop, key=lambda x: x.name):  # inferred by HermiT (rule R2)
        info = workshop_info(w)
        shared = sorted(set(interests) & set(info["topics"]))
        info["why"] = [why_topic(t) for t in shared] + [
            f"{w.name} covers {', '.join(shared)}",
            f"level matches: {student_name} is {level}, the workshop is {info['level']} (rule R2)",
        ]
        recommended.append(info)

    rec_names = {w["name"] for w in recommended}
    wrong_level = []
    matching = set(s.hasMatchingWorkshop) | set(s.hasRecommendedWorkshop)  # property chain PC1
    for w in sorted(matching, key=lambda x: x.name):
        if w.name in rec_names:
            continue
        info = workshop_info(w)
        shared = sorted(set(interests) & set(info["topics"]))
        info["why"] = [f"covers {', '.join(shared)}, but it is {info['level']} and {student_name} is {level}"]
        wrong_level.append(info)

    out.update({
        "track": track,
        "level": level,
        "interests": [{"name": t, "inferred": t not in asserted_interests} for t in interests],
        "classes": [c for c in inferred_types(s, onto) if c not in ("Student", "Person")],
        "recommended": recommended,
        "wrong_level": wrong_level,
        "overview": [
            {"name": st.name, "level": st.hasLevel.name if st.hasLevel else "?",
             "recommended": names(st.hasRecommendedWorkshop)}
            for st in sorted(onto.Student.instances(), key=lambda x: x.name)
        ],
    })
    return out


# --------------------------------------------------------------------------------------
# HTML page
# --------------------------------------------------------------------------------------
CSS = """
body{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#f4f5f7;color:#1d2330}
header{background:#1f3a5f;color:#fff;padding:18px 28px}
header h1{margin:0;font-size:22px} header p{margin:4px 0 0;opacity:.85;font-size:14px}
main{max-width:1050px;margin:0 auto;padding:20px}
.card{background:#fff;border-radius:10px;padding:16px 20px;margin-bottom:16px;box-shadow:0 1px 3px rgba(0,0,0,.08)}
h2{font-size:17px;margin:0 0 10px}
.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
select,button{font-size:15px;padding:7px 10px;border-radius:6px;border:1px solid #b9c0cc;background:#fff}
button{background:#1f3a5f;color:#fff;border:0;cursor:pointer} button.alt{background:#5b6676}
a.btn{display:inline-block;padding:7px 12px;border-radius:6px;background:#5b6676;color:#fff;text-decoration:none;font-size:15px}
.pill{display:inline-block;padding:2px 9px;border-radius:12px;background:#e6e9ef;margin:2px;font-size:13px}
.inf{background:#fff3b0;border:1px solid #e6cf55}
.ok{color:#11733b;font-weight:600} .bad{color:#b3261e;font-weight:600}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{text-align:left;padding:7px 8px;border-bottom:1px solid #e3e6ea;vertical-align:top}
th{background:#f0f2f5}
ul.why{margin:0;padding-left:18px;color:#3c4656}
.wk{font-weight:600}
.change{background:#fff8e1;border-left:4px solid #e0a800}
.meta{font-size:13px;color:#5b6676}
.empty{color:#5b6676;font-style:italic}
"""


def esc(x):
    return html.escape(str(x))


def pills(items, inferred=False):
    if not items:
        return '<span class="empty">none</span>'
    cls = "pill inf" if inferred else "pill"
    return "".join(f'<span class="{cls}">{esc(i)}</span>' for i in items)


def workshop_table(rows, show_why=True):
    if not rows:
        return '<p class="empty">None.</p>'
    head = "<tr><th>Workshop</th><th>Topics</th><th>Level</th><th>Hours</th><th>Mode</th>" \
           "<th>Inferred classes</th>" + ("<th>Why</th>" if show_why else "") + "</tr>"
    body = ""
    for w in rows:
        why = "<ul class='why'>" + "".join(f"<li>{esc(r)}</li>" for r in w["why"]) + "</ul>"
        body += (f"<tr><td class='wk'>{esc(w['name'])}</td><td>{pills(w['topics'])}</td>"
                 f"<td>{esc(w['level'])}</td><td>{esc(w['hours'])}</td><td>{esc(w['mode'])}</td>"
                 f"<td>{pills(w['classes'], inferred=True)}</td>" + (f"<td>{why}</td>" if show_why else "") + "</tr>")
    return f"<table>{head}{body}</table>"


def select(name, options, selected, blank=None):
    opts = f'<option value="">{esc(blank)}</option>' if blank is not None else ""
    for o in options:
        sel = " selected" if o == selected else ""
        opts += f'<option value="{esc(o)}"{sel}>{esc(o)}</option>'
    return f'<select name="{esc(name)}">{opts}</select>'


def render_page(owl_path, r, before=None, error=None):
    try:
        shown_path = os.path.relpath(owl_path)
    except ValueError:  # Windows: file on another drive
        shown_path = owl_path
    mtime = time.strftime("%H:%M:%S", time.localtime(os.path.getmtime(owl_path))) if os.path.exists(owl_path) else "?"
    parts = [f"<!doctype html><html><head><meta charset='utf-8'><title>Smart Workshop Recommender</title>"
             f"<style>{CSS}</style></head><body>",
             "<header><h1>Smart Workshop Recommender</h1>"
             "<p>Recommendations inferred by the HermiT reasoner from the OWL ontology (rules R1, R2 and property chain PC1)</p></header><main>"]

    if error:
        parts.append(f"<div class='card'><h2 class='bad'>Could not run the reasoner</h2><pre>{esc(error)}</pre></div></main></body></html>")
        return "".join(parts)

    student = r["student"]
    status = "<span class='ok'>consistent</span>" if r["consistent"] else "<span class='bad'>INCONSISTENT</span>"
    parts.append(
        "<div class='card'><form method='get' action='/' class='row'>"
        f"<label><b>Student:</b> {select('student', r['students'], student)}</label>"
        "<button type='submit'>Show my recommendations</button>"
        f"<a class='btn' href='/?{urlencode({'student': student})}'>Reload from OWL file</a></form>"
        f"<p class='meta'>File: {esc(shown_path)} (last saved {mtime}) &middot; "
        f"Reasoner: HermiT &middot; Ontology is {status} &middot; reasoning took {r['seconds']} s</p></div>")

    if r["applied"]:
        parts.append("<div class='card change'><h2>Changed fact (in memory only, the file is not modified)</h2>"
                     + "".join(f"<div>{esc(a)}</div>" for a in r["applied"]))
        if before and before.get("consistent") and r["consistent"]:
            b = [w["name"] for w in before["recommended"]]
            a = [w["name"] for w in r["recommended"]]
            parts.append(f"<p><b>Recommended before:</b> {pills(b)}<br><b>Recommended after:</b> {pills(a, inferred=True)}"
                         + (" &larr; <b>changed</b>" if a != b else " (no change)") + "</p>"
                         f"<p class='meta'>Classes before: {esc(', '.join(before['classes']) or 'none')}<br>"
                         f"Classes after: {esc(', '.join(r['classes']) or 'none')}</p>")
        parts.append(f"<a class='btn' href='/?{urlencode({'student': student})}'>Undo (back to the file)</a></div>")

    if not r["consistent"]:
        parts.append("<div class='card'><h2 class='bad'>The ontology is inconsistent</h2>"
                     "<p>HermiT found a contradiction, so it cannot infer recommendations. "
                     "Check the last change you made (for example a student with two levels, or a student "
                     "who is also an Instructor).</p></div></main></body></html>")
        return "".join(parts)

    interests = "".join(
        f'<span class="pill{" inf" if i["inferred"] else ""}">{esc(i["name"])}</span>' for i in r["interests"]
    ) or '<span class="empty">none</span>'
    parts.append(
        f"<div class='card'><h2>{esc(student)}</h2>"
        f"<p><b>Track:</b> {esc(r['track'])} &nbsp; <b>Level:</b> {esc(r['level'])}</p>"
        f"<p><b>Interests:</b> {interests}</p>"
        f"<p><b>Inferred classes:</b> {pills(r['classes'], inferred=True)}</p>"
        "<p class='meta'>Yellow = inferred by the reasoner (like Protégé). Grey = stated in the data.</p></div>")

    parts.append(f"<div class='card'><h2>Recommended workshops for {esc(student)} ({len(r['recommended'])})</h2>"
                 + workshop_table(r["recommended"]) + "</div>")
    if not r["recommended"]:
        parts[-1] = parts[-1].replace("<p class=\"empty\">None.</p>",
                                      "<p class='empty'>The reasoner inferred no recommendation for this student.</p>")

    parts.append("<div class='card'><h2>Matches the interests, but not the level</h2>"
                 + workshop_table(r["wrong_level"]) + "</div>")

    o = r["options"]
    parts.append(
        "<div class='card'><h2>Try a change (reruns HermiT, the OWL file is not modified)</h2>"
        "<form method='get' action='/' class='row'>"
        f"<input type='hidden' name='student' value='{esc(student)}'>"
        f"<label>Level {select('level', o['levels'], '', blank='(keep)')}</label>"
        f"<label>Track {select('track', o['tracks'], '', blank='(keep)')}</label>"
        f"<label>Add interest {select('add_interest', o['topics'], '', blank='(none)')}</label>"
        "<button class='alt' type='submit'>Change and rerun reasoner</button></form>"
        "<p class='meta'>Example: Youssef, Level = Intermediate. "
        "To change the real file instead, edit it in Protégé, save, and click Reload from OWL file.</p></div>")

    rows = "".join(f"<tr><td><a href='/?{urlencode({'student': x['name']})}'>{esc(x['name'])}</a></td>"
                   f"<td>{esc(x['level'])}</td><td>{pills(x['recommended'], inferred=True)}</td></tr>"
                   for x in r["overview"])
    parts.append("<div class='card'><h2>All students</h2><table><tr><th>Student</th><th>Level</th>"
                 f"<th>Recommended (inferred)</th></tr>{rows}</table></div></main></body></html>")
    return "".join(parts)


# --------------------------------------------------------------------------------------
# Web server (Python standard library only)
# --------------------------------------------------------------------------------------
class Handler(BaseHTTPRequestHandler):
    owl_path = OWL_PATH

    def do_GET(self):
        url = urlparse(self.path)
        if url.path != "/":
            self.send_error(404)
            return
        q = {k: v[0] for k, v in parse_qs(url.query).items() if v and v[0]}
        change = {k: q[k] for k in ("level", "track", "add_interest") if k in q}
        try:
            r = run_reasoner(self.owl_path, q.get("student"), change or None)
            before = run_reasoner(self.owl_path, r["student"]) if r["applied"] else None
            page = render_page(self.owl_path, r, before)
        except Exception:  # show the problem in the browser instead of crashing
            msg = traceback.format_exc()
            if "java" in msg.lower() and ("not found" in msg.lower() or "no such file" in msg.lower()
                                          or "cannot find" in msg.lower()):
                msg = ("Java was not found. HermiT needs Java 8 or newer.\n"
                       "Install it (for example Eclipse Temurin), or start the app with\n"
                       "    python app/recommender_app.py --java \"PATH/TO/java\"\n\n" + msg)
            page = render_page(self.owl_path, None, error=msg)
        data = page.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *args):
        sys.stderr.write("  " + (fmt % args) + "\n")


def self_check(owl_path):
    """Text-only check that the app's reasoning works (no browser needed)."""
    before = run_reasoner(owl_path, "Youssef")
    after = run_reasoner(owl_path, "Youssef", {"level": "Intermediate"})
    print("Ontology consistent:", before["consistent"])
    for row in before["overview"]:
        print(f"  {row['name']:8s} ({row['level']}): {row['recommended'] or 'none'}")
    print("Youssef, level Beginner     ->", [w["name"] for w in before["recommended"]] or "none")
    print("Youssef, level Intermediate ->", [w["name"] for w in after["recommended"]] or "none")
    ok = before["consistent"] and [w["name"] for w in after["recommended"]] == ["WS_Web_FullStack"]
    print("Self check:", "OK" if ok else "UNEXPECTED RESULT")
    return ok


def main():
    ap = argparse.ArgumentParser(description="Smart Workshop Recommender web app")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--owl", default=OWL_PATH, help="OWL file to load (default: ontology/smart_workshop_recommender.owl)")
    ap.add_argument("--java", help="path to java / java.exe if it is not on your PATH")
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--check", action="store_true", help="run a text-only self check and exit")
    args = ap.parse_args()

    if args.java:
        owlready2.JAVA_EXE = args.java
    elif not shutil.which("java"):
        print("WARNING: 'java' was not found on your PATH. HermiT needs Java 8 or newer.\n"
              "Install Java, or start the app with --java \"PATH/TO/java\".")
    owl_path = os.path.abspath(args.owl)
    if not os.path.exists(owl_path):
        sys.exit(f"OWL file not found: {owl_path}")

    if args.check:
        sys.exit(0 if self_check(owl_path) else 1)

    Handler.owl_path = owl_path
    server = HTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://localhost:{args.port}/"
    print(f"Smart Workshop Recommender is running at {url}")
    print(f"Ontology: {owl_path}")
    print("Press Ctrl+C to stop.")
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
