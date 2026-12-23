import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_layout

FLOAT = re.compile(r"^\\begin\{((?:figure|table)\*?)\}.*?\\end\{\1\}[ \t]*$", re.S | re.M)
OPTION = re.compile(r"^(\\begin\{(?:figure|table)\*?\})(\[[^\]]*\])?")
FAILED = 1e9
STATE = {}


def set_top(block):
    m = OPTION.match(block)
    old = m[2] or ""
    new = re.sub(r"pos=[^,\]]+", "pos=t", old) if "pos=" in old else "[t]"
    return m[1] + new + block[m.end():]


def bare_lines(tex):
    lines = (OPTION.sub(r"\1", x.strip()) for x in tex.splitlines())
    return sorted(x for x in lines if x)


def split_source(tex):
    begin = tex.index("\\section")
    ends = [tex.find(k) for k in ("\\bibliographystyle", "\\bibliography{", "\\begin{thebibliography}", "\\end{document}")]
    end = min(e for e in ends if e >= 0)
    body = tex[begin:end]
    cut = body.find("\\appendix") if "\\appendix" in body else len(body)
    floats = [set_top(m[0].strip()) if m.start() < cut else m[0].strip() for m in FLOAT.finditer(body)]
    paragraphs, start = [], []
    for part in re.split(r"\n\s*\n", FLOAT.sub("\n\n@@FLOAT@@\n\n", body)):
        if part.strip() == "@@FLOAT@@":
            start.append(len(paragraphs))
        elif part.strip():
            paragraphs.append(part.strip("\n"))
    appendix = next((i for i, p in enumerate(paragraphs) if p.lstrip().startswith("\\appendix")), len(paragraphs))
    return {"head": tex[:begin], "tail": tex[end:], "floats": floats, "paragraphs": paragraphs, "start": start, "appendix": appendix}


def build(src, pos):
    out = []
    for i, paragraph in enumerate(src["paragraphs"]):
        out += [f for f, p in zip(src["floats"], pos) if p == i]
        out.append(paragraph)
    out += [f for f, p in zip(src["floats"], pos) if p >= len(src["paragraphs"])]
    return src["head"] + "\n\n".join(out) + "\n\n" + src["tail"]


def kinds(src):
    return ["Figure" if f.startswith("\\begin{figure") else "Table" for f in src["floats"]]


def allowed(src, pos):
    kind, last = kinds(src), {}
    for k, p, s in zip(kind, pos, src["start"]):
        if p < last.get(k, 0) or p > len(src["paragraphs"]) or p < 1:
            return False
        if (p > src["appendix"]) != (s > src["appendix"]):
            return False
        last[k] = p
    return True


def cost_of_pages(pages, n_floats):
    where = {f: p["page"] for p in pages for f in p["floats"]}
    if len(where) != n_floats:
        return FAILED / 10
    cited = check_layout.first_citations(pages)
    stop = next((p["page"] for p in pages if any(t.lower() in ("references", "bibliography") for t in p["all"])), len(pages))
    cost = 3.0 * len(pages)
    for name, page in where.items():
        gap = page - cited.get(name, page)
        cost += gap if gap in (0, 1) else 6 * abs(gap) + (4 if gap < 0 else 0)
    for p in pages[1:stop]:
        n = len(p["floats"])
        cost += 15 * len(p["not_top"]) + 8 * max(0, n - 1) ** 1.5 + 100 * max(0.0, p["blank"] - 0.03)
        cost += 25 if n and p["lines"] == 0 else 6 if n and p["lines"] < 14 else 0
        cost += 3 if n == 0 and p["page"] > 2 else 0
    return cost


def init(state):
    STATE.update(state)


def score(pos):
    src, work = STATE["src"], STATE["work"]
    if not allowed(src, pos):
        return FAILED
    trial = work / ("t" + "_".join(map(str, pos)))
    trial.mkdir(exist_ok=True)
    try:
        for f in work.glob(STATE["stem"] + ".*"):
            if f.suffix in (".aux", ".bbl", ".out", ".abs"):
                shutil.copy(f, trial)
        tex = trial / (STATE["stem"] + ".tex")
        tex.write_text(build(src, pos), encoding="utf-8")
        subprocess.run(["pdflatex", "-interaction=batchmode", f"-output-directory={trial}", str(tex)], cwd=STATE["folder"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
        return cost_of_pages(check_layout.read_pages(tex.with_suffix(".pdf")), len(src["floats"]))
    except (OSError, RuntimeError, ValueError, IndexError, subprocess.TimeoutExpired):
        return FAILED
    finally:
        shutil.rmtree(trial, ignore_errors=True)


def neighbours(src, pos):
    n, out = len(pos), set()
    for j in range(n):
        out |= {tuple(pos[:j] + [q] + pos[j + 1:]) for q in range(pos[j] - 5, pos[j] + 6)}
        out |= {tuple(pos[:j] + [p + s for p in pos[j:]]) for s in (-1, 1)}
    for j in range(n - 1):
        out |= {tuple(pos[:j] + [pos[j] + a, pos[j + 1] + b] + pos[j + 2:]) for a in (-2, -1, 1, 2) for b in (-2, -1, 1, 2)}
    out.discard(tuple(pos))
    return [list(p) for p in sorted(out) if allowed(src, p)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tex", type=Path)
    ap.add_argument("work", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--seconds", type=float, default=60)
    ap.add_argument("--workers", type=int, default=max(1, min(48, (os.cpu_count() or 2) // 2)))
    a = ap.parse_args()
    if a.out.resolve() == a.tex.resolve():
        sys.exit("out must not be the manuscript itself")
    original = a.tex.read_text(encoding="utf-8")
    src = split_source(original)
    if bare_lines(build(src, src["start"])) != bare_lines(original):
        sys.exit("the source could not be split without changes; put every float between blank lines")
    a.work.mkdir(parents=True, exist_ok=True)
    save = a.work / "best.json"
    pos = json.loads(save.read_text()) if save.exists() else list(src["start"])
    state = {"src": src, "work": a.work.resolve(), "stem": a.tex.stem, "folder": str(a.tex.resolve().parent)}
    init(state)
    began, best = time.time(), score(pos)
    if best >= FAILED:
        sys.exit("the starting position does not compile or breaks the order of the floats")
    print(f"start cost {best:.1f}, {len(pos)} floats, {len(src['paragraphs'])} paragraphs", flush=True)
    with ProcessPoolExecutor(a.workers, initializer=init, initargs=(state,)) as pool:
        while True:
            t = time.time()
            trials = neighbours(src, pos)
            costs = list(pool.map(score, trials))
            low = min(costs, default=FAILED)
            print(f"{len(trials)} trials, best {min(low, best):.1f}, failed {sum(c >= FAILED for c in costs)}", flush=True)
            if low >= best - 1e-9:
                break
            best, pos = low, trials[costs.index(low)]
            save.write_text(json.dumps(pos))
            if time.time() - began + (time.time() - t) > a.seconds:
                print("time limit reached; call again to continue")
                break
    a.out.write_text(build(src, pos), encoding="utf-8")
    print(f"cost {best:.1f}, positions {pos}, written to {a.out}")


if __name__ == "__main__":
    main()
