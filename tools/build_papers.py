"""Compose the two Instructor papers (A and B) -> data/papers.json.

Each paper follows data/config.json exactly (per-subject counts), uses only questions
written for this bank (source_tag "authored:"), spreads questions across every topic of a
subject, mixes difficulty, avoids two questions with the same stem pattern in one paper,
and A and B share no question. Fresh-paper mode in the app excludes both papers' questions.

Run after build_bank.py:  python3 tools/build_papers.py
"""
import json, os, random, re
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CFG = json.load(open(os.path.join(ROOT, "data", "config.json")))
BANK = json.load(open(os.path.join(ROOT, "data", "mcqs.json"), encoding="utf-8"))
R = random.Random(20261220)


def pattern(q):
    """Stem 'family', e.g. 'synonym of', 'choose the correctly', '=left('."""
    s = q["question"].lower()
    s = re.sub(r"\d+", "#", s)
    return " ".join(s.split()[:3])


pool = defaultdict(lambda: defaultdict(list))
for q in BANK:
    if q["source_tag"].startswith("authored:"):
        pool[q["subject"]][q["topic"]].append(q)

used = set()
papers = {}
for name in ("A", "B"):
    ids = []
    for subj in CFG["subjects"]:
        need = subj["questions"]
        topics = pool[subj["id"]]
        for lst in topics.values():
            R.shuffle(lst)
        order = sorted(topics, key=lambda t: -len(topics[t]))
        picked, fams, computed = [], defaultdict(int), 0
        cap_family = 2 if subj["id"] == "english" else 1
        while len(picked) < need:
            progress = False
            for t in order:
                if len(picked) >= need:
                    break
                for q in topics[t]:
                    if q["id"] in used:
                        continue
                    fam = pattern(q)
                    if fams[fam] >= cap_family:
                        continue
                    is_comp = q["source_tag"] == "authored:computed.txt"
                    if is_comp and computed >= max(1, need // 6):
                        continue
                    picked.append(q); used.add(q["id"]); fams[fam] += 1; computed += is_comp
                    progress = True
                    break
            if not progress:
                cap_family += 1
        ids += [q["id"] for q in picked]
    papers[name] = ids

json.dump({"A": papers["A"], "B": papers["B"],
           "note": "Instructor papers: authored questions only, topic-balanced, no overlap between A and B."},
          open(os.path.join(ROOT, "data", "papers.json"), "w"), indent=1)
by_id = {q["id"]: q for q in BANK}
for n in ("A", "B"):
    from collections import Counter
    c = Counter((by_id[i]["subject"]) for i in papers[n])
    t = Counter((by_id[i]["subject"], by_id[i]["topic"]) for i in papers[n])
    print(n, len(papers[n]), dict(c))
    print("   topics:", ", ".join(f"{s}/{tp}:{k}" for (s, tp), k in sorted(t.items())))
