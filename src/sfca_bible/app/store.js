// The reader's choices and progress, kept in localStorage, in backup files and in the gist.
import { BIBLES } from "./data.js";
import { ALL, isDay, startOfMonth, today } from "./plan.js";
import { LANGS } from "./text.js";

const KEY = "sfca-reading";
const APP = "sfca-bible-reading";
const VERSION = 1;

/** Until the reader chooses a Bible, it is the first one in the language of the app. */
const follow = (state) =>
  state.at.bible ? state : { ...state, bible: BIBLES.find((b) => b.lang === state.lang).id };

/**
 * lang: the language of the app
 * bible: id of the chosen Bible
 * start: the day from which readings count
 * done: for each day, a bit for each of its two readings
 * at: when "lang", "bible", "start" and each day last changed, in ms, to tell which device is right
 * opener: where passages open, "app" or "web"; for this device only
 * changed, backedUp: when this device last changed progress and saved a backup, in ms
 */
export const fresh = (lang = LANGS[0]) => follow({
  lang,
  start: startOfMonth(today()),
  done: {},
  at: {},
  opener: "app",
  changed: 0,
  backedUp: 0,
});

const isTime = (ms) => Number.isFinite(ms) && ms > 0;
const isObject = (value) => typeof value === "object" && value !== null;

/** Read saved text. Throws if it is not ours, rather than lose what it may hold. */
export function parse(text) {
  const saved = JSON.parse(text);
  if (saved?.app !== APP || saved.version !== VERSION || !isObject(saved.done)) {
    throw new Error("not a backup of this app");
  }
  const state = fresh();
  for (const key of ["changed", "backedUp"]) if (isTime(saved[key])) state[key] = saved[key];
  const at = isObject(saved.at) ? saved.at : {};
  const keep = (key) => {
    if (isTime(at[key])) state.at[key] = at[key];
  };
  if (saved.opener === "web") state.opener = "web";
  if (LANGS.includes(saved.lang)) {
    state.lang = saved.lang;
    keep("lang");
  }
  if (BIBLES.some((b) => b.id === saved.bible)) {
    state.bible = saved.bible;
    keep("bible");
  }
  if (isDay(saved.start)) {
    state.start = saved.start;
    keep("start");
  }
  for (const [day, mask] of Object.entries(saved.done)) {
    if (isDay(day) && Number.isInteger(mask) && mask > 0 && mask <= ALL) {
      state.done[day] = mask;
      keep(day);
    }
  }
  // days that were cleared
  for (const day of Object.keys(at)) if (isDay(day) && !(day in saved.done)) keep(day);
  return follow(state);
}

export const serialize = (state) => JSON.stringify({ app: APP, version: VERSION, ...state });

/** What devices share, always written the same way, so that equal states are equal texts. */
export function shared({ lang, bible, start, done, at }) {
  const sorted = (o) => Object.fromEntries(Object.entries(o).sort(([a], [b]) => (a < b ? -1 : 1)));
  const content = { app: APP, version: VERSION, lang, bible, start, done: sorted(done), at: sorted(at) };
  return JSON.stringify(content, null, 1);
}

/** Bring two devices together: for each choice and each day, the later change wins. */
export function merge(here, there) {
  const at = { ...here.at };
  const later = (key, mine, theirs, tie) => {
    const [a, b] = [here.at[key] ?? 0, there.at[key] ?? 0];
    if (a || b) at[key] = Math.max(a, b);
    return a > b ? mine : a < b ? theirs : tie;
  };
  const done = { ...here.done };
  for (const day of new Set([...Object.keys(there.done), ...Object.keys(there.at)])) {
    if (!isDay(day)) continue; // "lang", "bible" and "start"
    const [mine, theirs] = [here.done[day] ?? 0, there.done[day] ?? 0];
    const mask = later(day, mine, theirs, mine | theirs);
    if (mask) done[day] = mask;
    else delete done[day];
  }
  // If neither device chose, the gist knows better than a new phone.
  const lang = later("lang", here.lang, there.lang, there.lang);
  const bible = later("bible", here.bible, there.bible, there.bible);
  // If neither device chose a day, the earlier one is when reading began.
  const first = here.start < there.start ? here.start : there.start;
  const start = later("start", here.start, there.start, first);
  return follow({ ...here, lang, bible, start, done, at });
}

/** Add a backup file to what is here: whatever was read in either is read. */
export function restore(state, backup, now = Date.now()) {
  let next = state;
  for (const [day, mask] of Object.entries(backup.done)) {
    const both = (next.done[day] ?? 0) | mask;
    if (both !== next.done[day]) next = mark(next, day, both, now);
  }
  if (backup.start < next.start) next = choose(next, "start", backup.start, now);
  for (const key of ["lang", "bible"]) if (backup.at[key]) next = choose(next, key, backup[key], now);
  return next;
}

/** Set the readings of a day to `mask`. */
export function mark(state, day, mask, now = Date.now()) {
  const done = { ...state.done };
  if (mask) done[day] = mask;
  else delete done[day];
  return { ...state, done, at: { ...state.at, [day]: now }, changed: now };
}

/** Choose the "lang", the "bible" or the "start". */
export const choose = (state, key, value, now = Date.now()) => follow({
  ...state,
  [key]: value,
  at: { ...state.at, [key]: now },
});

export function load() {
  const text = localStorage.getItem(KEY);
  if (!text) return fresh();
  try {
    return parse(text);
  } catch {
    localStorage.setItem(`${KEY}-unreadable`, text); // for rescue by hand
    return fresh();
  }
}

/** Throws if the browser refuses to store. */
export const save = (state) => localStorage.setItem(KEY, serialize(state));
