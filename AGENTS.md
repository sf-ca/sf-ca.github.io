# AGENTS.md

Read [README.md](README.md) first. This repository is public, and a push to
`main` publishes to the church's website.

## Rules

- Never commit meeting links, passcodes or personal details.
- Run things through pixi. Every task has a `description`; add one to any new
  task.
- Before committing: `pixi run lint` and `pixi run test`.
- Plans live in `data/`, never in code. No hardcoded year; pass it in.
- After a change to the page or the print, look at the result in all three
  languages, and at the page on a phone width.

## Layout

`src/sfca_bible/`: `bible.py` (books, passages, reviews), `plan.py` (what falls
on which day), `text.py` (words in each language), `ics.py` (calendar files),
`pdf.py` with `calendar.typ` and
`study.typ` (prints, with Typst), `site.py` and `page.html` (web
page), `fonts/`, `cli.py`. `app/` has the settings of the app.

## Facts that are easy to get wrong

- Old Testament every day; New Testament Monday to Friday; Psalms on Saturday
  and Sunday.
- Bible study is on Friday in English and on Saturday in Chinese, on purpose.
- A study plan shorter than the year is valid: events stop when it runs out.
- Event UIDs must stay the same between runs, or people who import the file
  again get every event twice.
- `tests/legacy.json` holds digests of the events of an earlier generator. They
  change only if a plan, abbreviation or link is changed on purpose; then update
  them.
- A year can be printed from the page only once it has a study plan.
- The month, list and study views are the same HTML, shown differently by the
  style sheet. The tests do not click: after a change to `page.html`, try every
  view in a browser, inside an iframe, at about 300 and 1000 pixels wide.
- `pixi run bibles` makes one request to biblia.com. Do not crawl further: it soon
  answers "429 Too Many Requests". The calendar feeds link to NKJV and ESV only, on
  purpose.
- The workflow opens an issue if biblia.com lists a second Chinese Bible; the page
  offers no choice in Chinese until then.
- Links to biblia.com go through `bible/open/` on a click, so that an iPhone does not
  open them in the Logos app (biblia.com claims `/bible/*` for it). Confirmed on a
  phone in December 2026; a desktop browser cannot test it. Links in the calendar feed
  are direct and do open in Logos, which is fine: NKJV and ESV load there.
- If a test reports a missing character, run `pixi run fonts`.
- The app is made with a library, `ickc/bible-reading-plans`, pinned in `package.json`. Fix the
  app there, not here. `app/app.json` is ours.
- The app stays at `https://reading.sf-ca.org/app/`: its address is where a Home Screen app, its
  offline copy, the saved progress and the passkeys of readers belong. Moving it loses them. Its `id` names the saved progress of readers: never change it. Progress has a bit for
  each track in the order of `app.json`: never reorder them.
- The database `reading-progress` holds the synced progress of readers. Never drop or recreate it, and never
  log or print its rows. CI brings its table up to date before it publishes.
- No cookies, analytics or other trackers, in Cloudflare either: they would call for a consent banner.
- Readings and prints are files, and only `/sync/` runs code. Do not add `run_worker_first`, which makes
  every request count against the free plan.
- The library repeats `plan.reading` in JavaScript; a test compares them for 2020 to 2050.
- Passages in the app are ordinary links, unlike those on the page: only then does iOS open the
  Logos app.
- "Today" on the page is the date in San Francisco, not the visitor's.
- GitHub stops the monthly schedule after 60 days without activity in a public
  repository. That is harmless as long as something is pushed once a year, such
  as the new study plan.
