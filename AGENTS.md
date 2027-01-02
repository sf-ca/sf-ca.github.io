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
page), `app.py` and `app/` (the app: `plan.js` has the days and links, `text.js` its words in
each language, `store.js` the state and merging, `sync.js` the gist, `app.js` the page, `sw.js` offline use), `fonts/`, `cli.py`.
`tests/app/` has the tests of the app in JavaScript.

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
- The app stays at `/bible/app/`: its address is where a Home Screen app and its offline
  copy belong. Everything on `sf-ca.github.io` shares one storage, so its keys start with
  `sfca-reading`.
- Saved progress in the app must survive every change: `done` has a bit for each of the two
  readings of a date (1: New Testament or Psalms, 2: Old Testament). Never change that, the
  `id` of a Bible in `data/app-bibles.csv`, or the keys and file name it is saved under. If
  the format must change, raise `VERSION` in `store.js` and go on reading the old one.
- The words of the app are in `app/text.js`, never in `index.html`. After changing the Chinese,
  run `pixi run fonts`. "English" at the top must stay readable in every language.
- `renumber` in `plan.js` knows only the passages of this plan. If `data/reading/` changes,
  check those of Psalms and Job in the Vulgate and the Synodal Bible again.
- `plan.js` repeats `plan.reading` in JavaScript; a test compares them for 2020 to 2050.
- Passages in the app must be ordinary links, unlike those on the page: only then does iOS
  open the Logos app.
- WebKit may lack system libraries on a local Linux machine; CI runs the browser tests in
  both engines, and publishes only if they pass.
- "Today" on the page is the date in San Francisco, not the visitor's.
- GitHub stops the monthly schedule after 60 days without activity in a public
  repository. That is harmless as long as something is pushed once a year, such
  as the new study plan.
