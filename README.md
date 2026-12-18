# PCO Test Simulator (PSCA Safe City, NTS pattern)

A practice simulator for the NTS computer-based test for the **Police Communication Officer** post at the Punjab Safe City Authority. It is a static site: `index.html` plus JSON files, with no build step and no server code.

## Exam pattern (`data/config.json`)

| Subject | Questions |
|---|---|
| English | 20 |
| General Knowledge (Current & Pakistan Affairs) | 10 |
| Basic Computer Knowledge (MS Office etc.) | 30 |
| Artificial Intelligence | 10 |
| Data Sciences | 10 |
| Information Technology | 40 |
| **Total** | **120 MCQs, 150 minutes** |

**Source:** NTS "Approved Content Weightages for Police Communication Officer in Punjab Safe City Authority" (Feb 2026 test).

The typing test (30 marks) is taken separately and is not simulated.

These values are **assumed, not published by NTS**, so check them: no negative marking, a 50% pass mark, and that the same pattern applies to later recruitment rounds.

## Modes

- **Real mock exam:** a random 120-question paper with the official subject split, spread across topics. It has a 150-minute timer and submits automatically when time runs out. Questions you have already seen on this device are picked last.
- **Instructor Papers A and B:** two fixed, topic-balanced papers that share no questions. Each comes with an answer key and explanations.
- **Fresh paper:** uses only questions written for this bank. No past-paper questions and nothing from Papers A or B.

## Question bank

`data/mcqs.json` holds every question with these fields: `{id, subject, topic, difficulty, question, options[4], correct_index, explanation, source_tag}`.

The `source_tag` shows where a question came from:

- `pdf:<file>`: taken from a PDF (past papers or older guides) and rewritten with an explanation.
- `authored:<file>`: written for this bank.

The bank is generated from `sources/`, so edit the sources and rebuild instead of editing `mcqs.json` by hand:

```
sources/authored/*.txt     one question per line:
                           @ subject|topic|difficulty
                           question | correct | wrong | wrong | wrong | explanation
sources/extracted/*.json   questions taken from PDFs
```

Rebuild with:

```
python3 tools/build_bank.py     # writes data/mcqs.json and reports counts per subject
python3 tools/build_papers.py   # writes data/papers.json (Papers A and B)
```

The build:

- removes near-duplicates (the past-paper copy is kept);
- leaves out anything marked `[verify]` or anything without an explanation;
- shuffles option order with a fixed seed, so the order stays the same between builds.

### Adding more PDFs

1. Put the PDFs in the folder above this one, or pass a folder.
2. Run `python3 tools/import_pdfs.py [folder]`. It needs `pdftotext`.
3. Open the new file in `sources/extracted/` and fill in each `explanation` (each one starts as `TODO`). Fix the subject or topic where needed.
4. Run the two build commands above.

Questions still marked `TODO` are left out of the bank until they have an explanation.

## Run locally

```
python3 -m http.server 8000    # then open http://localhost:8000
```

This is an unofficial practice tool, not connected to NTS or PSCA.
