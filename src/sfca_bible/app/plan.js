// What is read on which day, and how a passage is written and linked to.
// Days are "YYYY-MM-DD" strings, which compare and sort as dates do.
import { BOOKS, PLAN } from "./data.js";

export const ALL = 0b11; // both readings of a day

const utc = (day) => new Date(`${day}T00:00:00Z`);
const iso = (date) => date.toISOString().slice(0, 10);

/** The day in the reader's own time zone. */
export function today(now = new Date()) {
  const two = (n) => String(n).padStart(2, "0");
  return `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())}`;
}

export function addDays(day, n) {
  const date = utc(day);
  date.setUTCDate(date.getUTCDate() + n);
  return iso(date);
}

export const isDay = (day) =>
  typeof day === "string" &&
  /^\d{4}-\d{2}-\d{2}$/.test(day) &&
  !Number.isNaN(+utc(day)) &&
  iso(utc(day)) === day;

/** 0 for Sunday */
export const weekday = (day) => utc(day).getUTCDay();
export const startOfWeek = (day) => addDays(day, -weekday(day));
export const startOfMonth = (day) => `${day.slice(0, 7)}-01`;
/** The first day of the month `n` months away. */
export function addMonths(day, n) {
  const date = utc(startOfMonth(day));
  date.setUTCMonth(date.getUTCMonth() + n);
  return iso(date);
}

const years = new Map();

/** The passages of every day of a year, as `reading` in plan.py. */
function yearOf(year) {
  if (years.has(year)) return years.get(year);
  const days = [];
  for (let day = `${year}-01-01`; day.startsWith(year); day = addDays(day, 1)) days.push(day);
  const isWeekend = (day) => weekday(day) % 6 === 0;
  const weekends = days.filter(isWeekend).length;
  // each part is stretched to the number of its days in the year
  const ot = PLAN.ot[days.length].values();
  const nt = PLAN.nt[days.length - weekends].values();
  const psalms = PLAN.psalms[weekends].values();
  const passages = new Map(
    days.map((day) => [day, [(isWeekend(day) ? psalms : nt).next().value, ot.next().value]]),
  );
  years.set(year, passages);
  return passages;
}

/** The two passages of a day: from the New Testament or Psalms, and from the Old Testament. */
export const readings = (day) => yearOf(day.slice(0, 4)).get(day);

/** The first day, from `start` on, with something left to read. */
export function firstUnread(start, done) {
  let day = start;
  while (done[day] === ALL) day = addDays(day, 1);
  return day;
}

/** How many readings from `start` up to, not including, `end` are unread. */
export function countUnread(start, end, done) {
  let count = 0;
  for (let day = start; day < end; day = addDays(day, 1)) {
    readings(day).forEach((_, track) => (count += done[day] & (1 << track) ? 0 : 1));
  }
  return count;
}

/** The book and the rest, which is empty for a whole book of one chapter, such as "2 John". */
function split(passage) {
  if (BOOKS[passage]) return [BOOKS[passage], ""];
  const at = passage.lastIndexOf(" ");
  return [BOOKS[passage.slice(0, at)], passage.slice(at + 1)];
}

// One psalm, where the name of the book is a plural.
const PSALM = {
  cs: "Žalm", de: "Psalm", en: "Psalm", es: "Salmo", fi: "Psalmi", fr: "Psaume", hu: "Zsoltár",
  it: "Salmo", la: "Psalmus", nl: "Psalm", pt: "Salmo", ru: "Псалом",
};

/** As shown, in the language of the Bible: "Psalm 1", "馬太福音 1:1–17". */
export function label(passage, lang) {
  const [book, ref] = split(passage);
  const one = !ref.includes("-") || ref.includes(":");
  const name = (book.names.en === "Psalms" && one && PSALM[lang]) || book.names[lang];
  return `${name} ${ref.replace("-", "–")}`.trim();
}

/**
 * The link to a passage: "app" is a link that the Logos app opens, "web" is the Logos web app.
 * See "The app" in README.md.
 */
export function link(passage, bible, opener) {
  const [book, ref] = split(passage);
  const full = ref || book.whole; // "Jude 1" could be a verse, so a whole book is "Jude 1:1-25"
  if (opener === "web") {
    const [, chapter, verse = 1] = full.match(/^(\d+)(?::(\d+))?/); // it opens at a verse
    return `https://app.logos.com/books/${bible.logos}/references/bible.${book.number}.${chapter}.${verse}`;
  }
  const dotted = full.replaceAll(":", ".");
  return bible.biblia
    ? `https://biblia.com/bible/${bible.biblia}/${book.abbrev}.${dotted}`
    : `https://ref.ly/logosres/${bible.logos}?ref=Bible.${book.abbrev}${dotted}`;
}
