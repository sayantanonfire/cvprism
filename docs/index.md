![cvprism](assets/banner.svg)

# cvprism

**Your continuous career memory, turned into honest CVs.**

New here? Start with the illustrated [Step by step](guide/step-by-step.md) guide, or read the complete [Handbook](guide/handbook.md).

You pick up new skills nearly every day: a library, an API, a model, a field method. Your CV gets updated once a year, from memory, as one generic document. cvprism closes that gap.

- It **captures** skills, methods and measurable results from your Claude Code sessions, git commits, project files and one-line notes. It never captures code, data or file contents.
- It **deduplicates** what it already knows, so you get one card when you level up, not a hundred.
- It **syncs** cards from every computer to one hub over git, Google Drive/OneDrive/Dropbox, a USB stick or Syncthing, with no conflicts by design.
- It **builds** CVs for a role or a specific job posting as PDF, DOCX and Markdown. Every bullet cites the evidence behind it, and invented numbers are rejected by code.

```mermaid
flowchart LR
    accTitle: cvprism overview
    accDescr: Work on several computers becomes evidence cards, which sync to a hub that builds role-specific CVs.
    work["Your work on any computer"] --> cards["Evidence cards"] --> sync["Sync: git, Drive, USB, Syncthing"] --> hub["Hub"]
    hub --> a["Academic CV"]
    hub --> i["Industry CV"]
    hub --> j["CV for this job posting"]
```

## See it in 30 seconds

```bash
pip install cvprism
cvprism demo --out ~/cvprism-demo
```

`cvprism demo` builds three role CVs and one job-tailored CV for a synthetic person, fully offline, plus the `CV Prism` folder exactly as it would appear in your Google Drive. Open `cv.pdf`, then `evidence.md` to see which card backs each bullet, and `gaps.md` to see what the job asks for that the evidence does not cover.

Next: [Getting started](guide/getting-started.md).
