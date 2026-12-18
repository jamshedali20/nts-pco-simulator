"""Import MCQs from PDFs into sources/extracted/<pdf-name>.json.

Usage:  python3 tools/import_pdfs.py [folder-with-pdfs]     (default: the folder above nts-simulator)

Needs `pdftotext` (poppler). Understands the common layout

    Q12. Question text ...
         (A) option (B) option (C) option (D) option
         Answer: (B) option

Section headings (e.g. "English", "Information Technology") set the subject; otherwise
the subject is guessed from keywords. Imported items get explanation "TODO": the build
leaves them out until you write an explanation (and fix subject/topic if needed) in the
JSON file. Then run `python3 tools/build_bank.py`.
PDFs listed in sources/import_manifest.json are skipped (already imported or authored here).
"""
import json, os, re, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FOLDER = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, ".."))
MANIFEST = os.path.join(ROOT, "sources", "import_manifest.json")
manifest = json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else {"skip": []}

HEADINGS = [
    (r"\benglish\b", "english"), (r"artificial intelligence", "ai"), (r"data scien", "ds"),
    (r"basic computer|ms office|computer knowledge", "computer"), (r"information technology|it & networking|networking", "it"),
    (r"pakistan|current affairs|general knowledge|islamiat|islamic", "gk"), (r"\biq\b|analytical|reasoning|quantitative", "iq"),
]
GUESS = [
    (r"synonym|antonym|passive|spelling|idiom|preposition|___", "english"),
    (r"excel|\bword\b|powerpoint|ctrl|shortcut|slide|cell", "computer"),
    (r"neural|machine learning|\bai\b|chatbot|recognition", "ai"),
    (r"mean|median|mode\b|data min|big data|chart|visuali", "ds"),
    (r"pakistan|constitution|capital|quaid|resolution|president", "gk"),
]


def subject_from(text, table):
    for rx, s in table:
        if re.search(rx, text, re.I):
            return s
    return None


def parse(txt, tag):
    out, cur, subject = [], None, None
    for raw in txt.splitlines():
        line = raw.strip()
        if not line or re.search(r"Page \d+\s*$", line):
            continue
        m = re.match(r"Q\d+[.)]\s+(.*)", line)
        if m:
            cur = [m.group(1)]; continue
        a = re.match(r"Answer:\s*\(?([A-D])\)?\s*(.*)", line)
        if a and cur is not None:
            body = " ".join(" ".join(cur).split())
            parts = re.split(r"\(([A-D])\)\s*", body)
            opts = {parts[i]: parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)}
            if sorted(opts) == list("ABCD"):
                stem = parts[0].strip()
                subj = subject or subject_from(stem, GUESS) or "it"
                out.append({"subject": subj, "topic": "", "difficulty": "medium", "question": stem,
                            "options": [opts[k] for k in "ABCD"], "correct_index": "ABCD".index(a.group(1)),
                            "explanation": "TODO", "source_tag": tag})
            cur = None; continue
        if cur is not None:
            cur.append(line); continue
        if len(line) < 60 and not line.endswith("."):
            s = subject_from(re.sub(r"^(Section|Part)\s+\w+\s*[-:]\s*", "", line), HEADINGS)
            if s:
                subject = s
    return out


def main():
    os.makedirs(os.path.join(ROOT, "sources", "extracted"), exist_ok=True)
    for fn in sorted(os.listdir(FOLDER)):
        if not fn.lower().endswith(".pdf") or fn in manifest["skip"]:
            continue
        txt = subprocess.run(["pdftotext", "-layout", os.path.join(FOLDER, fn), "-"], capture_output=True, text=True).stdout
        items = parse(txt, "pdf:" + os.path.splitext(fn)[0])
        dest = os.path.join(ROOT, "sources", "extracted", os.path.splitext(fn)[0] + ".json")
        json.dump(items, open(dest, "w"), indent=1, ensure_ascii=False)
        print(f"{fn}: {len(items)} MCQs -> {os.path.relpath(dest, ROOT)} (explanations marked TODO)")
        manifest["skip"].append(fn)
    json.dump(manifest, open(MANIFEST, "w"), indent=1)


if __name__ == "__main__":
    main()
