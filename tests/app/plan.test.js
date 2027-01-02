import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
// test_app.py builds the app, and gives its folder in APP.
const load = (name) => import(new URL(name, `file://${process.env.APP}/`));
const { BIBLES, PLAN } = await load("data.js");
const plan = await load("plan.js");
const { choose, fresh, mark, merge, parse, restore, serialize, shared } = await load("store.js");
const { LANGS, TEXT } = await load("text.js");

const PASSAGES = [...new Set(Object.values(PLAN).flatMap((part) => Object.values(part).flat()))];
const bible = (id) => BIBLES.find((b) => b.id === id);

test("the plan", () => {
  assert.deepEqual(plan.readings("2027-01-01"), ["Matthew 1", "Genesis 1-2"]);
  assert.deepEqual(plan.readings("2027-01-02"), ["Psalms 1", "Genesis 3-4"]);
  assert.deepEqual(plan.readings("2028-12-31"), ["Psalms 150", "Malachi 3-4"]);
});

test("days", () => {
  assert.equal(plan.addDays("2028-02-28", 1), "2028-02-29");
  assert.equal(plan.addMonths("2027-12-31", 1), "2028-01-01");
  assert.equal(plan.startOfWeek("2027-01-01"), "2026-12-27");
  assert.equal(plan.today(new Date(2027, 0, 1, 23, 59)), "2027-01-01");
  assert.ok(!plan.isDay("2027-02-30"));
});

test("first unread, and how many are missed", () => {
  const done = Object.fromEntries(Array.from({ length: 31 }, (_, i) => [plan.addDays("2027-12-01", i), 3]));
  assert.equal(plan.firstUnread("2027-12-01", done), "2028-01-01");
  done["2027-12-03"] = 2;
  assert.equal(plan.firstUnread("2027-12-01", done), "2027-12-03");
  assert.equal(plan.countUnread("2027-12-01", "2028-01-02", done), 3);
  assert.equal(plan.countUnread("2027-12-01", "2027-12-01", {}), 0);
});

test("labels", () => {
  assert.equal(plan.label("Psalms 1", "en"), "Psalm 1");
  assert.equal(plan.label("Psalms 123-124", "en"), "Psalms 123–124");
  assert.equal(plan.label("Matthew 1:1-17", "zh-Hant"), "馬太福音 1:1–17");
  assert.equal(plan.label("2 John", "en"), "2 John");
  assert.equal(plan.label("Jude", "zh-Hans"), "犹大书");
  assert.equal(plan.label("Psalms 1", "fr"), "Psaume 1");
  assert.equal(plan.label("Psalms 1", "ko"), "시편 1");
  for (const lang of new Set(BIBLES.map((b) => b.lang))) {
    for (const passage of PASSAGES) assert.doesNotMatch(plan.label(passage, lang), /undefined/, lang);
  }
});

test("the Bible follows the language of the app until one is chosen", () => {
  assert.deepEqual([fresh().lang, fresh().bible], ["zh-Hant", "cuv"]);
  const english = choose(fresh(), "lang", "en", 5);
  assert.equal(english.bible, "nkjv");
  assert.equal(choose(english, "lang", "zh-Hans", 6).bible, "cuvs");
  assert.equal(choose(choose(english, "bible", "esv", 6), "lang", "zh-Hant", 7).bible, "esv");
  // on another device too
  const both = merge(fresh(), parse(shared(english)));
  assert.deepEqual([both.lang, both.bible], ["en", "nkjv"]);
});

test("every language says the same things", () => {
  const shape = (lang) => Object.entries(TEXT[lang]).map(([key, value]) => `${key} ${typeof value} ${value.length && typeof value === "function" ? value.length : ""}`);
  for (const lang of LANGS) {
    assert.deepEqual(shape(lang), shape("en"), lang);
    assert.equal(TEXT[lang].weekdays.length, 7);
  }
  const html = readFileSync(`${process.env.APP}/index.html`, "utf8");
  for (const [, key] of html.matchAll(/data-(?:text|label)="(\w+)"/g)) assert.ok(TEXT.en[key], key);
});

test("links", () => {
  assert.equal(plan.link("Matthew 1:1-17", bible("cuv")), "https://biblia.com/bible/hlybbltrdshndtn/Mt.1.1-17");
  assert.equal(plan.link("Jude", bible("esv")), "https://biblia.com/bible/esv/Jud.1.1-25");
  assert.equal(plan.link("Genesis 1-2", bible("rcuv")), "https://ref.ly/logosres/rcuv?ref=Bible.Ge1-2");
  assert.equal(plan.link("Jude", bible("lsb")), "https://ref.ly/logosres/lgcystndrdbblsb?ref=Bible.Jud1.1-25");
  assert.equal(new Set(BIBLES.map((b) => b.id)).size, BIBLES.length);
  assert.equal(plan.link("Jude", bible("lsb-biblia")), "https://biblia.com/bible/lsb/Jud.1.1-25");
  const web = (passage, id) => plan.link(passage, bible(id), "web");
  assert.equal(web("Genesis 1-2", "rcuv"), "https://app.logos.com/books/rcuv/references/bible.1.1.1");
  assert.equal(web("Malachi 1-4", "esv"), "https://app.logos.com/books/esv/references/bible.39.1.1");
  assert.equal(web("Matthew 1:18-25", "esv"), "https://app.logos.com/books/esv/references/bible.61.1.18");
  assert.equal(web("Jude", "esv"), "https://app.logos.com/books/esv/references/bible.86.1.1");
  for (const b of BIBLES) {
    assert.ok(b.logos, b.id);
    for (const passage of PASSAGES) {
      assert.match(plan.link(passage, b), /^https:\/\/(biblia\.com\/bible\/[\w-]+\/\w+\.|ref\.ly\/logosres\/[\w-]+\?ref=Bible\.\w*[a-z])\d+(\.\d+)?(-\d+(\.\d+)?)?$/);
    }
  }
});

test("Bibles that number the psalms differently", () => {
  const biblia = (passage, id) => plan.link(passage, bible(id)).split("/").at(-1);
  for (const id of ["rst-biblia", "clementina-biblia", "dr-biblia"]) {
    for (const [passage, expected] of Object.entries({
      "Psalms 9": "Ps.9", "Psalms 10": "Ps.9.22-39", "Psalms 11": "Ps.10", "Psalms 23": "Ps.22",
      "Psalms 112-113": "Ps.111-112", "Psalms 114-115": "Ps.113", "Psalms 116-117": "Ps.114-116",
      "Psalms 118": "Ps.117", "Psalms 119:49-88": "Ps.118.49-88", "Psalms 146": "Ps.145",
      "Psalms 147-148": "Ps.146-148", "Psalms 149": "Ps.149", "Job 36-37": "Job.36-37",
      "Job 38-39": "Job.38.1-39.30", "Matthew 1": "Mt.1",
    })) {
      assert.ok(PASSAGES.includes(passage), passage);
      assert.equal(biblia(passage, id), expected, id);
    }
  }
  assert.equal(biblia("Job 40-42", "dr-biblia"), "Job.39.31-42.16");
  assert.equal(biblia("Job 40-42", "rst-biblia"), "Job.39.31-42.17");
  // the three go through the psalms in order, leaving none out
  const covered = PLAN.psalms[104].flatMap((passage) => {
    const [from, to = from] = plan.renumber("Psalms", passage.slice(7), "vulgate").split(":")[0].split("-").map(Number);
    return Array.from({ length: to - from + 1 }, (_, i) => from + i);
  });
  assert.deepEqual([...new Set(covered)], Array.from({ length: 150 }, (_, i) => i + 1));
  // others, and Logos, are given the usual numbers
  assert.equal(biblia("Psalms 23", "esv"), "Ps.23");
  assert.equal(biblia("Psalms 23", "rst"), "rst?ref=Bible.Ps23");
  assert.equal(plan.link("Psalms 23", bible("rst-biblia"), "web"), "https://app.logos.com/books/rst/references/bible.19.23.1");
});

test("a backup comes back whole, and restoring loses nothing", () => {
  const a = choose(mark(choose(fresh(), "start", "2027-01-01", 5), "2027-01-01", 1, 10), "bible", "cuv", 5);
  assert.deepEqual(parse(serialize(a)), a);
  const b = mark({ ...fresh("en"), start: "2027-02-01" }, "2027-01-01", 2, 20);
  const both = restore(b, a);
  assert.deepEqual([both.done, both.start, both.bible], [{ "2027-01-01": 3 }, "2027-01-01", "cuv"]);
  // even what was cleared after the backup was made
  assert.deepEqual(restore(mark(a, "2027-01-01", 0), a).done, a.done);
});

test("between devices, the later change wins, whichever way they meet", () => {
  const day = "2027-01-01";
  const a = choose(mark(mark(fresh(), day, 3, 10), "2027-01-02", 1, 10), "bible", "esv", 10);
  const b = choose(mark(mark(fresh(), day, 3, 10), day, 0, 20), "bible", "nkjv", 5);
  for (const both of [merge(a, b), merge(b, a)]) {
    assert.deepEqual(both.done, { "2027-01-02": 1 });
    assert.equal(both.bible, "esv");
    assert.equal(parse(shared(both)).at[day], 20, "a cleared day stays cleared");
  }
  assert.equal(shared(merge(a, b)), shared(merge(b, a)));
});

test("a new phone takes over what the gist holds", () => {
  const old = mark({ ...fresh(), start: "2027-01-01" }, "2027-01-01", 3, 10);
  const phone = { ...fresh(), start: "2027-07-01" };
  assert.equal(shared(merge(phone, parse(shared(old)))), shared(old));
});

test("files that are not backups are refused, and bad entries dropped", () => {
  for (const text of ["", "{}", "null", "[]", '{"app":"other","version":1,"done":{}}']) {
    assert.throws(() => parse(text));
  }
  const text = JSON.stringify({ app: "sfca-bible-reading", version: 1, bible: "?", start: "x", done: { "2027-01-01": 4, nope: 1, "2027-01-02": 1 } });
  assert.deepEqual(parse(text).done, { "2027-01-02": 1 });
  assert.equal(parse(text).bible, "cuv");
});
