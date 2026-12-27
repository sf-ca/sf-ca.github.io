# sf-ca.github.io

The Bible reading and Bible study plans of
[San Francisco Church Assembly](https://sf-ca.org), in English, Traditional
Chinese and Simplified Chinese. The plans are text files. A small Python package
turns them into:

- a web page with a month, a list and a Bible study view: [English](https://sf-ca.github.io/bible/en/),
  [繁體](https://sf-ca.github.io/bible/zh-Hant/),
  [简体](https://sf-ca.github.io/bible/zh-Hans/)
- a calendar to print, one month to an A5 page
- the Bible study schedule to print, on one A5 page, in black only
- a calendar feed (`.ics`) to subscribe to

Every push to `main` publishes the site.

## Embed the page

```html
<iframe src="https://sf-ca.github.io/bible/zh-Hant/" title="聖經進度 Bible Plan"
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
3. Optionally add `data/study/<year>.toml`, with the meeting time and the verses to
   print under the study schedule. Copy the last one. Never add a meeting ID or a
   passcode.
4. Run `pixi run check <year>`. It rejects passages that do not exist.
5. Push to `main`.

Bible reading needs nothing: it repeats every year and adapts to the number of
weekdays.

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
| `data/books.csv` | book names, abbreviations, [biblia.com](https://biblia.com) names, and verses in each chapter |

The fonts are subsets of EB Garamond and Noto Serif, under the SIL Open Font
License (`src/sfca_bible/fonts/OFL-*.txt`).
