// A year of Bible study on one A5 page, in black only. `pdf.py` writes the data.

#let data = json(sys.inputs.data)
#let latin = data.lang == "en"
#let hairline = 0.3pt + black
#let gutter = 8mm

#set document(title: data.title + " " + str(data.year), author: data.church)
#set page(width: 148mm, height: 210mm, margin: (x: 13mm, top: 12mm, bottom: 11mm))
#set text(font: data.fonts, size: 9.5pt, lang: data.lang, region: data.region)
#set par(leading: 0.5em, spacing: 0.5em)

// the divine name, as Bibles print it
#show "LORD": [L#smallcaps[ord]]

// a review closes a part of the book: italic, or bold in Chinese, which has no italic
#let review(body) = if latin { emph(body) } else { strong(body) }
#set strong(delta: 200)

#let month(it) = if it.days.len() > 0 {
  // the same height for every script, so that a line shares its baseline
  set text(top-edge: 0.75em, bottom-edge: "baseline")
  grid(
    columns: (10.5mm, 4.5mm, 1fr),
    column-gutter: (0mm, 3mm),
    row-gutter: 1.5mm,
    ..it.days.enumerate().map(((i, day)) => (
      if i == 0 { text(weight: "semibold", it.name) },
      align(right, text(number-width: "tabular", str(day.day))),
      if day.review { review(day.title) } else { day.title },
    )).flatten()
  )
}

// words between asterisks are stressed
#let verse(it) = {
  par(justify: not latin, {
    for (i, part) in it.text.split("*").enumerate() {
      if calc.odd(i) { strong(part) } else { part }
    }
  })
  block(above: 0.75em, text(8.5pt, [#it.title #h(0.3em) #data.bible]))
}

#let sheet = {
  text(23pt, data.title)
  h(1fr)
  text(23pt, number-type: "lining", str(data.year))
  block(above: 3.2mm, below: 4mm, {
    data.church
    h(1fr)
    data.at("meeting", default: none)
  })
  // January beside July, so that the halves of the year line up
  grid(
    columns: (1fr, 1fr),
    column-gutter: gutter,
    inset: (y: 2mm),
    stroke: (_, y) => (top: if y == 0 { 0.8pt + black } else { hairline }),
    ..array.zip(data.months.slice(0, 6), data.months.slice(6)).flatten().map(month)
  )
  if data.verses.len() > 0 {
    v(1fr)
    line(length: 100%, stroke: 0.8pt)
    v(1.2mm)
    set text(9pt)
    grid(columns: (1fr, 1fr), column-gutter: gutter, row-gutter: 4mm, ..data.verses.map(verse))
  }
  v(1fr)
  align(center, text(8.5pt)[sf-ca.org/bible-reading])
}

#layout(size => {
  let height = measure(width: size.width, sheet).height
  assert(height <= size.height, message: "the sheet does not fit on one page")
  block(height: 100%, sheet)
})
