# bible-reading

The Bible reading and Bible study plans of
[San Francisco Church Assembly](https://sf-ca.org), in English, Traditional
Chinese and Simplified Chinese. The plans are text files. A small Python package
turns them into:

- a web page with a month, a list and a Bible study view: [English](https://reading.sf-ca.org/en/),
  [繁體](https://reading.sf-ca.org/zh-Hant/),
  [简体](https://reading.sf-ca.org/zh-Hans/)
- a calendar to print, one month to an A5 page
- the Bible study schedule to print, on one A5 page, in black only
- a calendar feed (`.ics`) to subscribe to
- an [app](https://reading.sf-ca.org/app/) to tick off the daily reading

English readers can choose which Bible the passages link to. The list comes from
[biblia.com](https://biblia.com/bible/) each time the site is published.

The page and the feed cover this year and the two after it. Every push to `main`
tests, builds and publishes the site at <https://reading.sf-ca.org>. It is a Cloudflare Worker, set up in
`wrangler.jsonc`; the domain is connected to it in Cloudflare. GitHub Actions needs the secret
`CLOUDFLARE_API_TOKEN`, which may edit Workers and D1 in the account of the church and nothing else.

## Embed the page

```html
<iframe src="https://reading.sf-ca.org/zh-Hant/" title="聖經進度 Bible Plan"
  style="width:100%;height:740px;border:0"></iframe>
```

## A new year

1. Write `data/study/<year>.txt`, one line per week, from the first Friday
   (English) or Saturday (Chinese) of the year. Use full English book names:

   ```
   Luke 3
   Luke 1:57-2:20
   Review Luke 1-4
   Review
   ```

2. If the Chinese plan differs, add `data/study/<year>-zh.txt`.
3. Optionally add `data/study/<year>.toml`, with the meeting time and the key
   verses, for the print and the page. Copy the last one. Never add a meeting ID or a
   passcode.
4. Run `pixi run check <year>`. It rejects passages that do not exist.
5. Push to `main`.

Bible reading needs nothing: it repeats every year and adapts to the number of
weekdays.

## The app

<https://reading.sf-ca.org/app/> is a web app to tick off the daily reading, for phones
first. It is made with [bible-reading-plans](https://github.com/ickc/bible-reading-plans), whose
README explains its links, its Bibles and how progress is kept. `app/app.json` has what is ours:
the words, the colours, and which plan in `data/reading/` is read on which days.

It has the daily reading only, not the Bible study. It begins in the language of the
page it was opened from, or else of the device: English, if that is not Chinese. It works out the
days of any year by itself, so it needs nothing in a new year.

Readers can turn on sync. It needs no account: the server, which comes with the library too, keeps
encrypted progress in a D1 database, `reading-progress`, and cannot read it. There are no cookies and
no analytics, so no consent banner is needed. Keep it so.

To move to a new version of the library, run `pixi run npm install <address of the package>`,
then `pixi run test` and look at the app.

## Develop

Install [pixi](https://pixi.sh). `pixi task list` shows every task with its
description. The main ones:

```sh
pixi run serve       # preview the site on this computer
pixi run pdf 2027    # write build/pdf/2027-*.pdf, calendars and study schedules
pixi run ics 2027    # write build/ics/2027/*.ics
pixi run test
```

| File | Content |
|---|---|
| `data/reading/{ot,nt,psalms}.txt` | the reading plans at their shortest: 365, 260 and 104 days |
| `data/reading/splits.csv` | which reading to split in two when a year has more days |
| `data/study/` | the study plan of each year, and what its printed sheet adds |
| `data/bibles.csv` | the Bibles on biblia.com, and their names in its links; `pixi run bibles` refreshes it |
| `wrangler.jsonc` | how the site and the sync server run at Cloudflare |
| `app/app.json` | the words, colours and tracks of the app |
| `data/books.csv` | book names, abbreviations, [biblia.com](https://biblia.com) names, and verses in each chapter |

The fonts are subsets of EB Garamond and Noto Serif, under the SIL Open Font
License (`src/sfca_bible/fonts/OFL-*.txt`).
