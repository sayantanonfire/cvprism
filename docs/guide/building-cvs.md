# Building CVs

CVs are built on the hub from your evidence cards plus `profile.yaml`: the facts cvprism never infers, such as your name, positions, education and publications.

## For a role

```bash
cvprism roles                         # academic, industry-ds, applied-ai, hydrodynamics, geospatial, + yours
cvprism build --role academic
```

Each build writes a timestamped folder in `vault/build/<role>/` containing:

| File | What it is |
| --- | --- |
| `cv.pdf` | Typeset with [RenderCV](https://github.com/rendercv/rendercv), fitted to the role's page limit |
| `cv.docx` | Plain, ATS-friendly Word file |
| `cv.md` | Markdown |
| `evidence.md` | Every bullet with the cards it cites |
| `rejected.md` | Drafted claims removed because no evidence supported them |
| `quality.md` | Repeated verbs varied, duplicates merged, weak openers or buzzwords to fix |
| `ats.md` | The CV read back like an ATS would: contacts, headings, every line, links, size; plus keyword match for job postings |
| `manifest.json` | Proof for every line and file fingerprints ([open spec](../spec/evidence-linked-cv-v1.md)) |
| `cv.rendercv.yaml` | Editable source for one-off layout tweaks |

`--no-llm` uses your card text directly, with no Claude call.

## For a specific job posting

```bash
cvprism build --jd posting.txt        # or a URL
```

You also get `gaps.md`: skills the posting asks for that you have no evidence of, skills with thin evidence, and related evidence you do have. cvprism never adds a skill to your CV without evidence.

## Your own role

Create `roles/<id>.yaml` in your vault and inherit from a starter:

```yaml
v: 1
id: ml-engineer
title: Machine Learning Engineer
extends: applied-ai
vocabulary: [PyTorch, distributed training, inference optimisation]
limits: {pages: 1}
template: sb2nov
```

Themes: `classic`, `ember`, `engineeringclassic`, `engineeringresumes`, `harvard`, `ink`, `moderncv`, `opal`, `sb2nov`.

## Cover letters

The same achievements make a cover letter, checked the same way:

```bash
cvprism letter --role applied-ai --company "Riverline"
cvprism letter --jd posting.txt --company "Riverline" --to "Dr Priya Rao"
cvprism letter --jd posting.txt --no-llm      # from your achievements' own words, no AI
```

Every sentence about your work cites the achievements behind it, and a number they don't contain is removed. A
letter is stricter than a CV in one way: a sentence that names a skill you have no evidence for (for example a tool
the job asks for that you haven't used) is dropped, and the job's gaps are listed in `gaps.md` instead. You get
`letter.docx`, `letter.txt` and `letter.md`, plus `evidence.md` (which achievement each sentence comes from) and
`rejected.md` (what was removed and why), in `vault/build/<role>/letters/`, and the newest letter for each company is copied to `My CVs/Cover letters/`. If you have a verify page, the letter
points to it. In the app: **Cover letter** in the menu. See [ADR-023](../adr/ADR-023-cover-letters.md).

## Mirror the market's language

```bash
cvprism market add applied-ai posting1.txt
cvprism market add applied-ai https://example.com/jobs/456
cvprism market extract applied-ai
```

Phrases that recur in at least 30% of your saved postings are added to the role's vocabulary. They influence which evidence is chosen and how it is worded, never what is claimed.

## Recruiter-ready by default

- **No repetition:** two lines never start with the same verb, and lines that say the same thing are merged (the stronger proof wins).
- **No filler:** weak openers ("Responsible for", "Worked on") and buzzwords ("passionate", "results-driven") are flagged in `quality.md`. With Claude drafting, they're forbidden, and lines follow challenge → action → result.
- **ATS read-back:** cvprism extracts the text of its own PDF or Word file, like an applicant tracking system, and confirms your name and email are read first, the headings are standard, no line is lost, and proof links survive as text. For job postings, `ats.md` also scores keyword coverage. It separates skills you have evidence for but didn't include (opportunities) from real gaps.

## The honesty rule

Every bullet must cite at least one card. Every number in a bullet must appear in a cited card's result, a value derived from it (87.5% from 120 → 15 minutes), the card text, or a fact you wrote in `profile.yaml`. Vague quantities like "dozens" are rejected too. This is enforced by code ([ADR-009](../adr/ADR-009-honesty-gate.md)).

## A web portfolio of all your work

`cvprism portfolio` (or **More → Web portfolio** in the app) makes one web page with all your work, grouped by
project. Every line shows its proof, like your CV: a link for public work, *(private repository)* for private
work. Visitors can filter by area (for example *Applied AI* or *Hydrodynamics*) and download your latest CVs.

- The folder is `vault/build/portfolio/`. Open `index.html` to look at it, or host the folder anywhere.
- `--publish` puts it at `https://YOUR-NAME.github.io/`, the same free site as your verify page (set that up
  first). Your verify page stays at `/cv`.
- Your email is shown only with `--email` (or `portfolio: {email: true}` in your profile). Your phone number and
  street address are never shown.
- Add your own introduction with `portfolio: {intro: "…"}` in your profile.
