# ADR-024: A web portfolio from the same evidence

- **Status:** Accepted
- **Date:** 2026-12-09
- **Spec:** [2026-12-09 Web portfolio design](../superpowers/specs/2026-12-09-web-portfolio-design.md)

## Context

A CV is cut down for one job. Multidisciplinary people need one place that shows all their work, and recruiters
increasingly look for a page they can browse. The roadmap listed "a web portfolio export" after cover letters.

## Decision

1. **`cvprism portfolio [--out] [--publish] [--email]`** and a *Web portfolio* app page write one static folder:
   `index.html`, `site.js` (filter chips), `downloads/<role>.pdf` (newest CV of each role, no one-off job-advert
   builds) and `activity.svg`. No AI: the page uses the cards' own words, so it always agrees with the CV.
2. **Grouped by project**, newest first, with experience cards per position and chips per area (card `dom`).
3. **Same privacy as a CV:** display names for confidential projects, *(private repository)* instead of links,
   city only, no phone or street address ever, email only when asked (`portfolio.email` or `--email`).
4. **Publishing reuses the verify page's GitHub Pages site** and puts the portfolio at its root. It never writes in
   the verify page's folder, deletes only files listed in its own `.cvprism-portfolio`, and refuses to replace an
   `index.html` it didn't make.

## Consequences

- One setup gives both a verify page and a portfolio at `https://<user>.github.io/`.
- The page is only as rich as the evidence; there is no AI polish to hide gaps.
- Themes, custom domains and per-role portfolios are left for later.
