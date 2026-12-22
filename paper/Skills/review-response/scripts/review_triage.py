"""Triage of peer-review concerns: extract them, check the decisions, summarize, follow them into the next round.

Usage: review_triage.py init|check|summary <review_run_dir>
       review_triage.py followup <new_run_dir> <previous_run_dir>
Reads <run>/reports/*.md; writes <run>/triage/{concerns.csv,issues.csv,summary.md}. followup writes <new_run>/triage/followup.csv on the
first call and checks it and writes followup.md on every later call. Standard library only."""
import csv
import re
import sys
from pathlib import Path

CONCERN = ["id", "reviewer", "severity", "blocking", "topic", "concern", "issue"]
ISSUE = ["issue", "title", "core_effect", "validity", "disclosed_at", "headline_ok", "improves", "decision", "evidence", "action"]
ALLOWED = {"core_effect": {"core", "side", "none"}, "validity": {"correct", "partly", "incorrect", "unverified"}, "headline_ok": {"yes", "no", ""},
           "improves": {"yes", "no"}, "decision": {"fix_text", "new_analysis", "limit_claim", "clarify", "disclose", "rebut", "decline", "open"}}
FOLLOW = ["issue", "title", "core_effect", "decision", "action", "status", "location", "comment", "raised_again_by"]
STATUS = ["resolved", "partly", "not_resolved", "rebuttal_accepted", "rebuttal_rejected", "not_assessable"]
HEAD = re.compile(r"^[#*\s]*(R\d+)-([Mm])(\d+)\s*\[([^\]]+)\]", re.M)


def field(block, *names):
    """Text after a bold label such as **Concern**, up to the next bold label at the start of a line."""
    for n in names:
        m = re.search(rf"^\s*[-*]?\s*\*\*{n}\.?\*\*[ :.]*(.*?)(?=^\s*[-*]?\s*\*\*[A-Z]|^#|\Z)", block, re.M | re.S)
        if m and m[1].strip():
            return " ".join(m[1].split())
    return ""


def extract(text):
    hits = list(HEAD.finditer(text)); rows = []
    for i, m in enumerate(hits):
        block = text[m.end():hits[i + 1].start() if i + 1 < len(hits) else len(text)]; major = m[2] == "M"
        rows.append(dict(id=f"{m[1]}-{m[2]}{m[3]}", reviewer=m[1], severity="major" if major else "minor", blocking=field(block, "Blocking").split(" ")[0].lower() if major else "no",
                         topic=m[4], concern=field(block, "Concern", "Issue", "Claim pointer")[:600], issue=""))
    return rows


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return [{k: (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(f)]


def write(path, cols, rows):
    with open(path, "x", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(rows)


def reports(run):
    """Concerns of all reports; stops on empty reports, reports without concern IDs and duplicate IDs."""
    files = sorted((run / "reports").glob("*.md")); rows = []
    if not files:
        sys.exit(f"no reports in {run / 'reports'}")
    for f in files:
        r = extract(f.read_text(encoding="utf-8"))
        if not r:
            sys.exit(f"{f.name}: no concern headings such as 'R1-M1 [topic]' (empty or unstructured report)")
        rows += r
    ids = [r["id"] for r in rows]; dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        sys.exit(f"duplicate concern IDs: {', '.join(dup)}")
    return rows


def init(run):
    rows = reports(run); out = run / "triage"
    if (out / "concerns.csv").exists() or (out / "issues.csv").exists():
        sys.exit(f"{out} already has triage files; not overwritten")
    out.mkdir(exist_ok=True); write(out / "concerns.csv", CONCERN, rows); write(out / "issues.csv", ISSUE, [])
    print(f"{len(rows)} concerns ({sum(r['severity'] == 'major' for r in rows)} major, {sum(r['blocking'] == 'yes' for r in rows)} blocking) -> {out}")


def problems(run):
    """Returns (errors, warnings, concerns, issues)."""
    con, iss = read(run / "triage/concerns.csv"), read(run / "triage/issues.csv"); err, warn = [], []; ids = [i.get("issue", "") for i in iss]
    source = {r["id"] for r in reports(run)}; listed = [c["id"] for c in con]
    err += [f"{i}: in the reports but not in concerns.csv" for i in sorted(source - set(listed))] + [f"{i}: not in the reports" for i in sorted(set(listed) - source)]
    err += [f"{i}: listed twice in concerns.csv" for i in sorted({i for i in listed if listed.count(i) > 1})]
    err += [f"{i}: defined twice in issues.csv" for i in sorted({i for i in ids if ids.count(i) > 1})]
    err += [f"{c['id']}: " + ("no issue assigned" if not c["issue"] else f"issue {c['issue']} is not in issues.csv") for c in con if c["issue"] not in ids or not c["issue"]]
    err += [f"{i}: no concern refers to it" for i in ids if i not in {c["issue"] for c in con}]
    for i in iss:
        n, d, v = i["issue"], i["decision"], i["validity"]; bad = [k for k, a in ALLOWED.items() if i[k] not in a]
        if bad:
            err.append(f"{n}: invalid value for {', '.join(bad)}"); continue
        rule = lambda c, t: c and err.append(f"{n}: {t}")
        rule(not i["title"], "title is missing")
        rule(d == "open", "still open")
        rule(v == "unverified" and d != "open", "unverified, so the decision must stay open")
        rule(d != "open" and not i["evidence"], "evidence is missing")
        rule(d in {"fix_text", "new_analysis", "limit_claim", "clarify", "open"} and not i["action"], "action is missing")
        rule(d == "rebut" and v == "correct", "a correct concern cannot be rebutted")
        rule(v == "incorrect" and d in {"limit_claim", "disclose", "decline"}, f"incorrect concern with decision {d}; use rebut, clarify or fix_text")
        rule(v == "correct" and i["core_effect"] == "core" and d not in {"fix_text", "new_analysis", "limit_claim", "open"}, "correct with core effect needs fix_text, new_analysis or limit_claim")
        rule(d == "decline" and i["core_effect"] == "core", "a core issue cannot be declined")
        rule(d == "disclose" and not i["disclosed_at"], "disclose needs disclosed_at")
        rule(d == "disclose" and i["headline_ok"] != "yes", "disclose needs headline_ok = yes; otherwise fix the headline text")
        if i["improves"] == "yes" and d in {"rebut", "decline", "disclose"}:
            warn.append(f"{n}: marked as an improvement but decision is {d}")
    if len(iss) >= 5:
        k = sum(i["decision"] in {"rebut", "decline", "disclose"} for i in iss)
        k == 0 and warn.append("every concern is accepted; check that each one really serves the paper")
        k > 0.6 * len(iss) and warn.append(f"{k} of {len(iss)} issues lead to no change; check that the triage tests the paper and does not only defend it")
    return err, warn, con, iss


def check(run):
    err, warn, con, iss = problems(run); [print("ERROR  ", e) for e in err]; [print("WARNING", w) for w in warn]
    print(f"{len(con)} concerns, {len(iss)} issues, {len(err)} errors, {len(warn)} warnings"); return 1 if err else 0


def summary(run):
    err, warn, con, iss = problems(run); cell = lambda s: s.replace("|", "\\|").replace("\n", " ")
    rank = {"core": 0, "side": 1, "none": 2}; out = ["# Review triage", ""]
    if err:
        out += [f"**Incomplete: {len(err)} errors, run `check`.**", ""]
    out += [f"{len(con)} concerns in {len(iss)} issues.", "", "| Issue | Raised by | Effect | Reviewer is | Decision | Evidence | Action |", "|---|---|---|---|---|---|---|"]
    for i in sorted(iss, key=lambda i: rank.get(i["core_effect"], 3)):
        c = [x for x in con if x["issue"] == i["issue"]]; by = ", ".join(x["id"] + ("*" if x["blocking"] == "yes" else "") for x in c)
        out.append("| " + " | ".join(cell(x) for x in (f"{i['issue']} {i['title']}", by, i["core_effect"], i["validity"], i["decision"], i["evidence"], i["action"])) + " |")
    out += ["", "`*` marked as blocking by the reviewer."] + ([""] + [f"- Warning: {w}" for w in warn] if warn else [])
    (run / "triage/summary.md").write_text("\n".join(out) + "\n", encoding="utf-8"); print(run / "triage/summary.md"); return 0


def followup(new, old):
    """Status of every issue of the previous round in the revised manuscript; concerns of the new round without a match are new."""
    path = new / "triage/followup.csv"; prev, con = read(old / "triage/issues.csv"), reports(new)
    if not prev:
        sys.exit(f"{old}: no issues in the previous triage")
    if not path.exists():
        path.parent.mkdir(exist_ok=True); write(path, FOLLOW, [{k: i.get(k, "") for k in FOLLOW} for i in prev]); print(f"{len(prev)} issues to follow up -> {path}"); return 0
    rows = read(path); ids = [r["issue"] for r in rows]; known = {c["id"] for c in con}; again = {r["issue"]: re.findall(r"R\d+-[Mm]\d+", r["raised_again_by"]) for r in rows}; want = {i["issue"]: i for i in prev}
    err = [f"{i}: missing in followup.csv" for i in want if i not in ids] + [f"{i}: not an issue of the previous round" for i in ids if i not in want] + [f"{i}: listed twice" for i in sorted({i for i in ids if ids.count(i) > 1})]
    for r in rows:
        n, s = r["issue"], r["status"]; dec = want.get(n, {}).get("decision", "")
        s not in STATUS and err.append(f"{n}: status must be one of {', '.join(STATUS)}")
        s in STATUS and s != "not_assessable" and not r["location"] and err.append(f"{n}: location in the revised manuscript or response is missing")
        s in {"partly", "not_resolved", "rebuttal_rejected", "not_assessable"} and not r["comment"] and err.append(f"{n}: comment is missing")
        s.startswith("rebuttal") and dec not in {"rebut", "disclose", "decline"} and err.append(f"{n}: rebuttal status, but the previous decision was {dec}")
        err += [f"{n}: {c} is not a concern of the new round" for c in again[n] if c not in known]
        s in {"resolved", "rebuttal_accepted"} and again[n] and print("WARNING", f"{n}: {s}, but raised again by {', '.join(again[n])}")
    [print("ERROR  ", e) for e in err]; matched = {c for v in again.values() for c in v}; fresh = [c for c in con if c["id"] not in matched]; cell = lambda t: t.replace("|", "\\|").replace("\n", " ")
    out = ["# Follow-up of the previous round", ""] + ([f"**Incomplete: {len(err)} errors.**", ""] if err else []) + ["| Status | Issues |", "|---|---|"] + [f"| {s} | {k} |" for s in STATUS if (k := sum(r["status"] == s for r in rows))]
    out += ["", "| Issue | Previous decision | Status | Where | Comment | Raised again by |", "|---|---|---|---|---|---|"] + ["| " + " | ".join(cell(t) for t in (f"{r['issue']} {r['title']}", r["decision"], r["status"], r["location"], r["comment"], r["raised_again_by"])) + " |" for r in rows]
    out += ["", f"## Concerns without a match in the previous round ({len(fresh)} of {len(con)})", ""] + [f"- {c['id']} ({c['severity']}{', blocking' if c['blocking'] == 'yes' else ''}): {c['topic']}" for c in fresh]
    (new / "triage/followup.md").write_text("\n".join(out) + "\n", encoding="utf-8"); print(f"{len(rows)} issues followed up, {len(fresh)} new concerns, {len(err)} errors -> {new / 'triage/followup.md'}"); return 1 if err else 0


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "followup":
        sys.exit(followup(Path(sys.argv[2]), Path(sys.argv[3])))
    if len(sys.argv) != 3 or sys.argv[1] not in {"init", "check", "summary"}:
        sys.exit(__doc__)
    sys.exit({"init": init, "check": check, "summary": summary}[sys.argv[1]](Path(sys.argv[2])))
