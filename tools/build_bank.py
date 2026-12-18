"""Build data/mcqs.json and data/papers.json from everything in sources/.

Sources
  sources/authored/*.txt   pipe format, written for this bank (eligible for Fresh + Instructor papers)
      @ subject|topic|difficulty            (or a section name such as "@ English")
      question | correct | wrong | wrong | wrong | explanation
  sources/extracted/*.json  questions taken from PDFs (past papers / older guides)
      [{subject, topic, difficulty, question, options[4], correct_index, explanation, source_tag}]

Rules
  - items without an explanation, or marked [verify], are left out (reported)
  - near-duplicates are removed; extracted (past-paper) copies win, so authored
    pools never contain a reworded past-paper question
  - option order is shuffled per item with a fixed seed (stable between builds)

Run:  python3 tools/build_bank.py
"""
import glob, hashlib, json, os, random, re, sys
from collections import Counter, defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CFG = json.load(open(os.path.join(ROOT, "data", "config.json")))
SUBJECTS = [s["id"] for s in CFG["subjects"]]

SECTION_MAP = {
    "information technology & networking": "it", "information technology": "it",
    "basic computer & ms office": "computer", "artificial intelligence": "ai",
    "data sciences": "ds", "english": "english",
    "pakistan, current affairs & psca": "gk", "iq & analytical reasoning": None,
}

TOPIC_RULES = {
    "it": [("IP addressing", r"subnet|cidr|ipv4|ipv6|ip address|/\d\d|broadcast address|network address|class [a-e]\b|private ip|loopback"),
           ("Protocols & ports", r"\bport\b|protocol|http|smtp|dns|dhcp|ftp|ssh|snmp|ntp|rtsp|sip\b|imap|pop3|ldap|smb"),
           ("Cyber security", r"malware|virus|worm|trojan|phish|attack|encrypt|hash|firewall|security|password|spoof|certificate|vishing|ransom|zero-day|honeypot|sandbox|pki|siem|soc\b|backdoor|pentest|penetration|cve|bomb|crypto"),
           ("Databases & SQL", r"sql|database|table|primary key|foreign key|join|normal form|1nf|query|dbms|trigger|index"),
           ("Number systems & logic", r"binary|hexadecimal|octal|decimal|gate|bits?\b|two's complement|adder|flip-flop"),
           ("Networking", r"network|router|switch|vlan|topology|ethernet|wi-?fi|cable|fib|lan\b|wan\b|osi|tcp|udp|mac\b|rj-?45|poe|cisco|5g|lte|gsm|wireless|qos|mtu|ttl|hop"),
           ("Internet, web & cloud", r"cloud|web|html|css|javascript|url|domain|browser|e-?mail|cdn|rest|api|server|docker|kubernetes|container|backup|saas|iaas|paas"),
           ("Programming & software", r"program|code|python|java|loop|class|object|sdlc|agile|scrum|testing|git|algorithm|sort|search|stack|queue|array|tree|recurs|flowchart|pseudocode"),
           ("Hardware & architecture", r"cpu|ram|rom|cache|register|disk|ssd|hdd|raid|motherboard|bus|gpu|usb|bios|uefi|printer|monitor|clock"),
           ("Hardware & architecture", r".")],
    "computer": [("MS Excel", r"excel|=|cell|worksheet|workbook|vlookup|pivot|formula|#"),
                 ("MS Word", r"\bword\b|document|indent|font|footnote|paragraph|mail merge|watermark"),
                 ("MS PowerPoint", r"powerpoint|slide"),
                 ("Windows & shortcuts", r"windows|ctrl|alt|shift|file explorer|task manager|desktop|recycle"),
                 ("Hardware & fundamentals", r".")],
    "ai": [("Machine learning", r"learning|model|training|overfit|regression|classif|cluster|feature|label|precision|recall|algorithm"),
           ("Deep learning & GenAI", r"neural|deep|transformer|llm|gpt|generative|diffusion|gan|token|prompt|embedding|rag\b|attention|softmax|sigmoid|activation|dropout|epoch"),
           ("AI in policing & vision", r"police|polic|cctv|camera|face|anpr|plate|video|crowd|drone|surveillance|vision|image|object|yolo|ocr|pose"),
           ("NLP & speech", r"nlp|language|speech|text|translat|sentiment|chatbot|voice"),
           ("AI fundamentals", r".")],
    "ds": [("Statistics", r"mean|median|mode|range|deviation|variance|correlation|distribution|probability|sampl|z-score|p-value|quartile|skew|kurtosis|regression"),
           ("Visualization", r"chart|plot|graph|map|dashboard|visual|histogram|treemap|cloud"),
           ("Big data & tools", r"big data|hadoop|spark|warehouse|lake|python|pandas|power bi|tableau|kafka|olap|oltp|nosql|json|csv|jupyter|r\b"),
           ("Data preparation", r"clean|wrangl|missing|outlier|duplicate|normali|encod|feature|imput|integrat"),
           ("Data science basics", r".")],
    "english": [("Synonyms", r"synonym"), ("Antonyms", r"antonym"), ("Idioms", r"idiom|means:"),
                ("Voice & narration", r"passive|active|indirect|said"), ("Spelling & usage", r"spell|correct word"),
                ("One-word substitution", r"one word|person who|place where"), ("Grammar", r".")],
    "gk": [("PSCA & policing", r"psca|safe cit|police|15\b|1122|ppic3|challan|nts\b"),
           ("Pakistan Affairs", r"pakistan|constitution|quaid|iqbal|lahore|punjab|karachi|resolution|national|province|assembly|senate|article"),
           ("International affairs", r".")],
}

TOPIC_ALIAS = {
    "AI concepts": "AI fundamentals", "Grammar & tenses": "Grammar", "Sentence correction": "Grammar",
    "Current & international affairs": "International affairs", "Islamic Studies & general": "Islamic Studies",
    "Data science concepts": "Data science basics", "Basics": "Data science basics",
    "Programming & software engineering": "Programming & software", "General computer use": "Windows & shortcuts",
    "Operating systems & Windows": "Windows & shortcuts", "Hardware & fundamentals": "Hardware & fundamentals",
    "Mining & visualization": "Visualization", "Ethics & quality": "Data ethics & quality",
    "Data preparation": "Data preparation", "Big data & tools": "Big data & tools", "Emerging tech & e-governance": "Smart city & emerging tech",
    "NLP & vision": "NLP & speech", "AI in policing": "AI in policing & vision", "Deep learning & GenAI": "Deep learning & GenAI",
    "OSI & TCP/IP": "Networking", "Network commands": "Networking", "Cabling & wireless": "Networking",
    "Internet, web & cloud": "Internet, web & cloud",
}
COARSE = {"IT", "AI", "English", "Data Sciences", "Basic Computer", "MS Office", "Pakistan & Current Affairs",
          "Current Affairs", "Pakistan Affairs", ""}

STOP = set("the a an of is in to for and or by which what with on as be are was that this it from at its called used known".split())


def toks(s):
    return frozenset(w for w in re.findall(r"[a-z0-9+#/.$=%&;:<>\[\]\-^*`~@]+", s.lower()) if w not in STOP)


def topic_for(subject, text):
    for name, rx in TOPIC_RULES[subject]:
        if re.search(rx, text, re.I):
            return name
    return "General"


def load_authored():
    items, skipped = [], Counter()
    # batchN_* files are later additions: load them after the original files so that,
    # on a near-duplicate, the older question is kept and the bank stays stable.
    files = glob.glob(os.path.join(ROOT, "sources", "authored", "*.txt"))
    order = lambda f: (re.match(r"batch(\d+)_", os.path.basename(f)) and int(re.match(r"batch(\d+)_", os.path.basename(f)).group(1)) or 0, f)
    for fn in sorted(files, key=order):
        tag = "authored:" + os.path.basename(fn)
        subject = topic = None; diff = "medium"
        for line in open(fn, encoding="utf-8"):
            line = line.rstrip("\n")
            if line.startswith("#") or not line.strip():
                continue
            if line.startswith("@"):
                head = line[1:].strip()
                if "|" in head:
                    subject, topic, diff = [x.strip() for x in head.split("|")]
                else:
                    subject = SECTION_MAP.get(head.lower(), "??"); topic = None; diff = "medium"
                    assert subject != "??", (fn, head)
                continue
            p = [x.strip() for x in line.split("|")]
            if len(p) != 6:
                sys.exit(f"bad line in {fn}: {line}")
            if subject is None:
                skipped["iq (not in syllabus)"] += 1; continue
            if "[verify]" in line:
                skipped["[verify]"] += 1; continue
            items.append({"subject": subject, "topic": topic or topic_for(subject, p[0] + " " + p[1]),
                          "difficulty": diff, "question": p[0], "options": p[1:5], "correct_index": 0,
                          "explanation": p[5], "source_tag": tag})
    return items, skipped


def load_extracted():
    items, skipped = [], Counter()
    for fn in sorted(glob.glob(os.path.join(ROOT, "sources", "extracted", "*.json"))):
        for q in json.load(open(fn, encoding="utf-8")):
            if q.get("subject") not in SUBJECTS:
                skipped["subject not in syllabus"] += 1; continue
            if not q.get("explanation") or "TODO" in q["explanation"]:
                skipped["needs explanation"] += 1; continue
            if "[verify]" in q["question"]:
                skipped["[verify]"] += 1; continue
            if len(q["options"]) != 4 or len(set(o.lower() for o in q["options"])) != 4:
                skipped["bad options"] += 1; continue
            if q.get("topic", "") in COARSE:
                q["topic"] = topic_for(q["subject"], q["question"] + " " + q["options"][q["correct_index"]])
            items.append(q)
    return items, skipped


def main():
    ext, s1 = load_extracted()
    auth, s2 = load_authored()
    kept, dropped = [], []
    index = defaultdict(list)  # answer text -> items, for fast near-dup checks
    for q in ext + auth:  # extracted first: authored copies of past-paper items are dropped
        t = toks(q["question"]); a = q["options"][q["correct_index"]].lower().strip()
        dup = None
        for k in kept:
            kt = k["_t"]; j = len(t & kt) / max(1, len(t | kt))
            ka = k["options"][k["correct_index"]].lower().strip()
            same = a == ka or (len(a) > 3 and len(ka) > 3 and (a in ka or ka in a))
            if same and j >= 0.45:
                dup = k; break
        if dup:
            dropped.append((q, dup)); continue
        q["_t"] = t; kept.append(q)

    bank = []
    for q in kept:
        q["topic"] = TOPIC_ALIAS.get(q["topic"], q["topic"])
        q.pop("_t")
        h = hashlib.sha1((q["subject"] + q["question"] + q["options"][q["correct_index"]]).encode()).hexdigest()[:8]
        q["id"] = f"{q['subject']}-{h}"
        # stable option shuffle
        r = random.Random(q["id"]); correct = q["options"][q["correct_index"]]
        opts = q["options"][:]; r.shuffle(opts)
        q["options"] = opts; q["correct_index"] = opts.index(correct)
        bank.append({k: q[k] for k in ["id", "subject", "topic", "difficulty", "question", "options",
                                        "correct_index", "explanation", "source_tag"]})
    ids = Counter(q["id"] for q in bank)
    assert max(ids.values()) == 1, [i for i, c in ids.items() if c > 1]

    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    json.dump(bank, open(os.path.join(ROOT, "data", "mcqs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)

    # ---- report
    print(f"bank: {len(bank)} questions  (dropped as duplicates: {len(dropped)})")
    print("skipped:", dict(s1 + s2))
    by = Counter(q["subject"] for q in bank)
    au = Counter(q["subject"] for q in bank if q["source_tag"].startswith("authored:"))
    for s in CFG["subjects"]:
        print(f"  {s['id']:9s} {by[s['id']]:5d}  (authored/fresh-eligible {au[s['id']]:4d}, exam needs {s['questions']})")
    with open(os.path.join(ROOT, "data", "build_report.txt"), "w") as f:
        f.write(f"bank {len(bank)}\n")
        for q, k in dropped:
            f.write(f"DROPPED [{q['source_tag']}] {q['question']}  ==  [{k['source_tag']}] {k['question']}\n")


if __name__ == "__main__":
    main()
