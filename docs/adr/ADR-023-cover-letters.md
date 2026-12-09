# ADR-023: Cover letters from the same evidence, through the same gate

- **Status:** Accepted
- **Date:** 2026-12-09

## Context

A cover letter is the document people most often hand to an AI, and the one where invented claims are hardest to
catch: it is prose, not bullets, and nobody checks it against proof. The roadmap listed "cover-letter generation
from the same evidence" as the first post-v1 feature. Until now cvprism only told users to paste their career
context into an AI and ask for a letter, so nothing checked the result.

## Decision

1. **`cvprism letter --role <id> | --jd <file-or-url> [--company] [--to]`**, and a **Cover letter** page in the app.
   The job advert path reuses the CV's job-advert step (`jd.jd_role`), so a letter and a tailored CV see the same
   skills, gaps and reports (`gaps.md`, `jd.json`).
2. **The same honesty gate (ADR-009), sentence by sentence.** The AI returns an opening, body paragraphs of
   sentences that each cite cards, and a closing. Each body sentence passes `check_bullet` (cited cards exist, every
   number traces to them), with one repair attempt like CV bullets. The opening and closing cite nothing, so they
   may contain no number except ones in `facts` or in what the user typed (company, recipient, job title).
3. **No unproven skills, a rule stricter than the CV's.** Prose invites "and I also know Kubernetes". A sentence is
   dropped if it names a job-advert skill with no evidence (a gap), or any skill from the seed taxonomy that the
   person's registry doesn't contain. The gaps are listed separately in `gaps.md`, never claimed.
4. **A letter without an AI.** With `--no-llm`, or when the AI is unavailable, the letter is assembled from the
   cards' own words: a plain opening (the role, the company, the current position), the strongest achievements
   grouped by project, a sentence naming the advert's skills that have evidence, and a closing that points to the
   verify page when one is set. If no AI sentence passes the gate, this version is used instead.
5. **Outputs** in `vault/build/<role>/letters/<stamp>/`: `letter.md`, `letter.txt`, `letter.docx` (python-docx),
   `evidence.md` (each sentence and the cards behind it) and `rejected.md` (what was removed and why). No PDF: people
   edit letters before sending, and Word is what they edit.

## Consequences

- Letters are short (at most 12 achievements are considered), so they cost far less to write than a CV.
- The unproven-skill rule can drop an honest sentence that names a tool the extractor never recorded. The fix is to
  log that work, which also improves the CV; `rejected.md` says which skill caused the drop.
- The verify page and signatures (ADR-015, ADR-017) cover the CV, not the letter. The letter points to the verify
  page instead of having its own manifest.
