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
- an [app](https://sf-ca.github.io/bible/app/) to tick off the daily reading

English readers can choose which Bible the passages link to. The list comes from
[biblia.com](https://biblia.com/bible/) each time the site is published.

The page and the feed cover this year and the two after it. Every push to `main`
publishes the site.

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
3. Optionally add `data/study/<year>.toml`, with the meeting time and the key
   verses, for the print and the page. Copy the last one. Never add a meeting ID or a
   passcode.
4. Run `pixi run check <year>`. It rejects passages that do not exist.
5. Push to `main`.

Bible reading needs nothing: it repeats every year and adapts to the number of
weekdays.

## The app

<https://sf-ca.github.io/bible/app/> is a web app, for phones first. It can be added to
the Home Screen and works offline. It is adapted from the
[Navigators reading plan app](https://github.com/ickc/navigators-bible-reading-plan), whose
README explains its links, its Bibles and sync in full. In short:

- It has the daily reading only, not the Bible study.
- It begins in Traditional Chinese, or in the language of the page it was opened from; the
  row at the top switches to English or Simplified Chinese. Until the reader chooses a
  Bible, it follows that language. The names of the books are in the language of the Bible.
- Progress is kept on the device. A reader can back it up to a file, or sync it through a
  secret gist, `sfca-bible-reading.json`, of their own GitHub account. Nothing is sent to
  the church.
- Passages are ordinary links that the Logos app opens on an iPhone, or else biblia.com.
  Those under "In your Logos library" open at `ref.ly/logosres/…`. The LSB and three Bibles
  that number the psalms differently are in both lists, as biblia.com is free for anyone;
  the app converts the numbers in links to biblia.com. "Logos on the web" opens
  `app.logos.com/books/…`, where the New Testament starts at book 61.

`src/sfca_bible/app.py` builds it from `src/sfca_bible/app/`. It works out the days of any
year by itself, so it needs nothing in a new year.

## Develop

Install [pixi](https://pixi.sh). `pixi task list` shows every task with its
description. The main ones:

```sh
pixi run serve       # preview the site on this computer
pixi run pdf 2027    # write build/pdf/2027-*.pdf, calendars and study schedules
pixi run ics 2027    # write build/ics/2027/*.ics
pixi run test
pixi run browser       # once, to install a browser for the next one
pixi run test-browser  # use the app in it
```

| File | Content |
|---|---|
| `data/reading/{ot,nt,psalms}.txt` | the reading plans at their shortest: 365, 260 and 104 days |
| `data/reading/splits.csv` | which reading to split in two when a year has more days |
| `data/study/` | the study plan of each year, and what its printed sheet adds |
| `data/bibles.csv` | the Bibles on biblia.com, and their names in its links; `pixi run bibles` refreshes it |
| `data/app-bibles.csv` | the Bibles offered in the app: `biblia` and `logos` are their names in links, `numbering` is for those with other psalm numbers, and the first of each language is the default |
| `data/books.csv` | book names, also in the other languages of the app, abbreviations, [biblia.com](https://biblia.com) names, and verses in each chapter |

The fonts are subsets of EB Garamond and Noto Serif, under the SIL Open Font
License (`src/sfca_bible/fonts/OFL-*.txt`).
