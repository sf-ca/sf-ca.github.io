// A month to a page, on A5 landscape. `pdf.py` writes the data.

#let data = json(sys.inputs.data)
#let accent = rgb("#1b6b6e")
#let soft = luma(38%)
#let hairline = 0.4pt + luma(70%)

#set document(title: data.title + " " + str(data.year), author: data.church)
#set page(
  width: 210mm,
  height: 148mm,
  margin: (x: 10mm, top: 9mm, bottom: 14mm),
  footer-descent: 5mm,
  footer: {
    set text(7.5pt, fill: soft)
    data.church
    h(1fr)
    [sf-ca.org/bible-reading]
  },
)
#set text(
  font: data.fonts,
  size: data.size * 1pt,
  lang: data.lang,
  region: data.region,
)
#set par(leading: 0.42em, spacing: 0.5em)

#let study = text.with(fill: accent, weight: "semibold")

// one line, set smaller if it is too wide: wrapped, it would run into the next week
#let line(body) = layout(size => {
  let ratio = calc.min(1, size.width / measure(body).width)
  assert(ratio > 0.75, message: "too wide: " + repr(body))
  text(size: ratio * 1em, body)
})

#let day(it) = if it == none { none } else {
  block(below: 0.45em, height: 0.75em * 13 / 8.5, {
    text(13pt, str(it.day))
    if it.review { h(0.5em) + study(data.review) }
  })
  for title in it.reading { line(title) }
  for title in it.study { line(study(title)) }
}

#for month in data.months {
  pagebreak(weak: true)
  block(below: 5mm, {
    text(25pt, month.name)
    h(0.35em)
    text(25pt, fill: soft, str(data.year))
    h(1fr)
    text(9pt, data.reading)
    if month.study {
      h(0.9em)
      study(9pt, data.study)
    }
  })
  grid(
    columns: (1fr,) * 7,
    rows: (auto,) + (1fr,) * month.weeks.len(),
    inset: (x, y) => (
      left: if x == 0 { 0pt } else { 1.2mm },
      right: 1mm,
      top: if y == 0 { 0mm } else { 1.3mm },
      bottom: if y == 0 { 1.2mm } else { 0mm },
    ),
    stroke: (_, y) => if y > 0 {
      (top: if y == 1 { 0.8pt + black } else { hairline })
    },
    ..data.weekdays.map(name => text(8pt, fill: soft, name)),
    ..month.weeks.flatten().map(day)
  )
}
