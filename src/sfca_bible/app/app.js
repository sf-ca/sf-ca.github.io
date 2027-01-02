import { BIBLES } from "./data.js";
import {
  ALL, addDays, addMonths, countUnread, firstUnread, isDay, label, link, readings,
  startOfMonth, startOfWeek, today, weekday,
} from "./plan.js";
import { choose, fresh, load, mark, merge, parse, restore, save, serialize } from "./store.js";
import { connect, connection, disconnect, sync } from "./sync.js";
import { LANGS, TEXT } from "./text.js";

const $ = (id) => document.getElementById(id);
const BACKUP_DAYS = 30;
const PAGE = 14; // days of the schedule shown at first, and added by "Show more"

let state = load();
let view = "schedule";
let now = today();
let week, month, selected, from, shown;

/** Return to the present: the first unread day, this week, this month. */
function reset() {
  now = today();
  week = startOfWeek(now);
  month = startOfMonth(now);
  selected = now;
  // Fixed until the next visit, so that a day stays in place when its last reading is ticked.
  from = firstUnread(state.start, state.done);
  shown = PAGE;
}

/** Change the state, keep it, and sync it soon. */
function update(change) {
  keep(change);
  syncSoon();
}

/** Change the state as last stored, since another window may have changed it, and keep it. */
function keep(change) {
  let stored;
  try {
    stored = load();
  } catch {
    stored = state; // storage is blocked
  }
  state = change(stored);
  try {
    save(state);
    $("error").hidden = true;
  } catch {
    $("error").hidden = false;
  }
  render();
}

/** Make an element. Strings become text, never HTML. */
function h(tag, props = {}, ...children) {
  const element = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key.startsWith("on")) element[key] = value;
    else if (value === true) element.setAttribute(key, "");
    else if (value !== false && value != null) element.setAttribute(key, value);
  }
  element.append(...children.filter((c) => c != null));
  return element;
}

/** What the app says, in the chosen language. */
function t(key, ...values) {
  const text = TEXT[state.lang][key];
  return typeof text === "function" ? text(...values) : text;
}
const locale = () => (state.lang === "en" ? "en-US" : state.lang);

const format = (day, options) =>
  new Date(`${day}T00:00:00Z`).toLocaleDateString(locale(), { timeZone: "UTC", ...options });
const longDay = (day) => format(day, { weekday: "long", month: "long", day: "numeric" });
const bible = () => BIBLES.find((b) => b.id === state.bible);

function dayCard(day) {
  const passages = readings(day);
  const done = state.done[day] ?? 0;
  const late = day < now && day >= state.start && done !== ALL;
  const title = h("h2", {}, longDay(day));
  if (day === now) title.append(" ", h("span", { class: "tag" }, t("today")));
  else if (late) title.append(" ", h("span", { class: "tag late" }, t("unread")));
  const card = h("section", { class: "card", "data-day": day });
  const { lang } = bible();
  card.append(
    h("header", {}, title,
      h("button", {
        class: "all",
        "data-focus": `${day}-all`,
        "aria-label": t(done === ALL ? "clearDay" : "markDay", longDay(day)),
        onclick: () => update((s) => mark(s, day, done === ALL ? 0 : ALL)),
      }, t(done === ALL ? "clear" : "mark"))),
    h("ul", {}, ...passages.map((passage, track) => {
      const bit = 1 << track;
      const text = label(passage, lang);
      return h("li", { class: done & bit ? "done" : "" },
        h("button", {
          class: "check",
          role: "checkbox",
          "aria-checked": String(Boolean(done & bit)),
          "aria-label": t("read", text),
          "data-focus": `${day}-${track}`,
          onclick: () => update((s) => mark(s, day, (s.done[day] ?? 0) ^ bit)),
        }),
        // An ordinary link, not a script: only then does iOS hand it to the Logos app.
        h("a", { href: link(passage, bible(), state.opener), target: "_blank", rel: "noopener", lang }, text));
    })),
  );
  return card;
}

function pager(title, previous, next, unit) { // "Week" or "Month"
  return h("nav", { class: "pager", "aria-label": title },
    h("button", { onclick: previous, "aria-label": t(`previous${unit}`), "data-focus": "previous" }, "‹"),
    h("h1", {}, title),
    h("button", { onclick: next, "aria-label": t(`next${unit}`), "data-focus": "next" }, "›"));
}

const VIEWS = {
  schedule() {
    const cards = [];
    let day = from;
    for (; cards.length < shown; day = addDays(day, 1)) cards.push(dayCard(day));
    const more = h("button", {
      class: "more",
      "data-focus": "more",
      onclick: () => { shown += PAGE; render(); },
    }, t("more"));
    return [...cards, more];
  },

  week() {
    const days = Array.from({ length: 7 }, (_, i) => addDays(week, i));
    // the year comes last in English, and first in Chinese
    const [short, full] = [{ month: "short", day: "numeric" }, { month: "short", day: "numeric", year: "numeric" }];
    const english = state.lang === "en";
    const title = `${format(week, english ? short : full)} – ${format(days[6], english ? full : short)}`;
    const turn = (n) => () => { week = addDays(week, 7 * n); render(); scrollTo(0, 0); };
    return [pager(title, turn(-1), turn(1), "Week"), ...days.map(dayCard)];
  },

  month() {
    const turn = (n) => () => {
      month = addMonths(month, n);
      selected = month === startOfMonth(now) ? now : month;
      render();
    };
    const end = addMonths(month, 1);
    const cells = [...t("weekdays")].map((d) =>
      h("span", { class: "weekday", "aria-hidden": "true" }, d));
    for (let i = 0; i < weekday(month); i++) cells.push(h("span"));
    let read = 0, total = 0;
    for (let day = month; day < end; day = addDays(day, 1)) {
      const passages = readings(day);
      const done = state.done[day] ?? 0;
      const count = passages.filter((_, track) => done & (1 << track)).length;
      read += count;
      total += passages.length;
      cells.push(h("button", {
        class: ["cell", day === now ? "today" : "", done === ALL ? "full" : ""].join(" "),
        "aria-pressed": String(day === selected),
        "aria-label": t("readOf", longDay(day), count, passages.length),
        "data-focus": `cell-${day}`,
        onclick: () => { selected = day; render(); },
      },
      String(Number(day.slice(8))),
      h("span", { class: "dots" }, ...passages.map((_, track) =>
        h("i", { class: done & (1 << track) ? "on" : "" })))));
    }
    return [
      pager(format(month, { month: "long", year: "numeric" }), turn(-1), turn(1), "Month"),
      h("div", { class: "grid" }, ...cells),
      h("p", { class: "count" }, t("monthCount", read, total)),
      dayCard(selected),
    ];
  },
};

/** Put the page itself in the chosen language. */
function translate() {
  if (document.documentElement.lang === state.lang && $("open-settings").textContent) return;
  document.documentElement.lang = state.lang;
  document.title = t("title");
  document.querySelector('[name="apple-mobile-web-app-title"]').content = t("short");
  for (const element of document.querySelectorAll("[data-text]")) element.textContent = t(element.dataset.text);
  for (const element of document.querySelectorAll("[data-label]")) element.setAttribute("aria-label", t(element.dataset.label));
  $("bible").setAttribute("aria-description", t("chooseBible"));
  for (const button of document.querySelectorAll("#languages button")) {
    button.setAttribute("aria-pressed", String(button.lang === state.lang));
  }
}

function render() {
  translate();
  const focus = document.activeElement?.dataset?.focus;
  $("main").className = view;
  $("main").replaceChildren(...VIEWS[view]());
  if (focus) $("main").querySelector(`[data-focus="${focus}"]`)?.focus({ preventScroll: true });
  for (const tab of document.querySelectorAll("#tabs button")) {
    if (tab.dataset.view === view) tab.setAttribute("aria-current", "page");
    else tab.removeAttribute("aria-current");
  }
  const behind = countUnread(state.start, now, state.done);
  $("status").textContent = behind ? t("behind", behind) : t("onTrack");
  $("bible").textContent = bible().label;
  $("bible").lang = bible().lang;
  $("settings").querySelector(`[value="${state.opener}"]`).checked = true;
  $("start").value = state.start;

  const unsaved = state.changed > state.backedUp;
  const day = 24 * 60 * 60 * 1000;
  // Before the first backup, count from the day reading began.
  const since = state.backedUp || Date.parse(Object.keys(state.done).sort()[0] ?? "") || Date.now();
  $("nudge").hidden = !(!connection() && unsaved && Date.now() - since > BACKUP_DAYS * day);
  $("last").textContent = state.backedUp
    ? t(unsaved ? "lastBackupChanged" : "lastBackup", new Date(state.backedUp).toLocaleDateString(locale(), { dateStyle: "medium" }))
    : t("noBackup");
}

async function backUp() {
  const at = Date.now();
  const text = serialize({ ...state, backedUp: at });
  const file = new File([text], `sfca-bible-reading-${now}.json`, { type: "application/json" });
  if (navigator.canShare?.({ files: [file] })) {
    try {
      await navigator.share({ files: [file] });
    } catch (error) {
      if (error.name === "AbortError") return; // the reader closed the share sheet
      download(file);
    }
  } else {
    download(file);
  }
  keep((s) => ({ ...s, backedUp: at }));
}

function download(file) {
  const url = URL.createObjectURL(file);
  h("a", { href: url, download: file.name }).click();
  setTimeout(() => URL.revokeObjectURL(url), 60_000);
}

async function restoreFile(event) {
  const [file] = event.target.files;
  event.target.value = ""; // so that the same file can be chosen again
  if (!file) return;
  try {
    const backup = parse(await file.text());
    update((s) => restore(s, backup));
    reset();
    render();
    $("restored").textContent = t("restored");
  } catch {
    $("restored").textContent = t("notBackup");
  }
}

let timer, running, again;
function syncSoon() {
  clearTimeout(timer);
  if (connection()) timer = setTimeout(syncNow, 1500);
}

/** Sync once at a time. What changes meanwhile is synced after. */
function syncNow() {
  clearTimeout(timer);
  timer = undefined;
  const link = connection();
  if (!link) return showSync();
  if (running) {
    again = true;
    return running;
  }
  running = syncWith(link).then(() => "", (error) => error).then((error) => {
    running = undefined;
    // Keep asking for a new token until one works: progress is not safe meanwhile.
    if (error.kind === "token" && connection()?.token === link.token) connect({ ...link, refused: true });
    showSync(error);
    if (again) {
      again = false;
      syncSoon();
    }
  });
  showSync();
  return running;
}

async function syncWith(link) {
  const gist = await sync(link, state, (there) => {
    const before = firstUnread(state.start, state.done);
    keep((s) => merge(s, there));
    // Another device read on: begin at the new first unread day.
    if (firstUnread(state.start, state.done) !== before) {
      from = firstUnread(state.start, state.done);
      render();
    }
    return state;
  });
  // unless it was disconnected meanwhile
  if (!link.at || connection()?.token === link.token) connect({ token: link.token, gist, at: Date.now() });
}

const explain = (error) => (error.text ? t(error.text, error.status) : String(error));

function showSync(error) {
  const link = connection();
  const works = link && !link.refused;
  $("connect").hidden = works;
  $("connected").hidden = !works;
  $("sync-error").hidden = !link?.refused;
  if (link?.gist) $("gist").href = `https://gist.github.com/${link.gist}`;
  if (running) $("synced").textContent = t("syncing");
  else if (error) $("synced").textContent = explain(error);
  else if (link) {
    const time = new Date(link.at).toLocaleString(locale(), { dateStyle: "medium", timeStyle: "short" });
    $("synced").textContent = t("synced", time);
  }
  render();
}

/** Keep the token only once GitHub has accepted it. */
async function connectWith(event) {
  event.preventDefault();
  const token = $("token").value.trim();
  if (!token) return;
  $("connect-button").disabled = true;
  $("connect-result").textContent = t("connecting");
  try {
    await syncWith({ token });
    $("token").value = "";
    $("connect-result").textContent = "";
    showSync();
  } catch (error) {
    $("connect-result").textContent = explain(error);
  } finally {
    $("connect-button").disabled = false;
  }
}

for (const lang of new Set(BIBLES.map((b) => b.lang))) {
  const name = new Intl.DisplayNames([lang], { type: "language" }).of(lang);
  $("language").append(h("option", { value: lang }, name[0].toLocaleUpperCase(lang) + name.slice(1)));
}

/** The Bibles in the chosen language. */
function showBibles() {
  const inLanguage = BIBLES.filter((b) => b.lang === $("language").value);
  const groups = [
    [t("onBiblia"), inLanguage.filter((b) => b.biblia)],
    [t("logosOnly"), inLanguage.filter((b) => !b.biblia)],
  ];
  $("bible-list").replaceChildren(...groups.filter(([, bibles]) => bibles.length).flatMap(([name, bibles]) => [
    h("h2", {}, name),
    h("ul", {}, ...bibles.map((b) => h("li", {}, h("button", {
      "aria-pressed": String(b.id === state.bible),
      onclick: () => { update((s) => choose(s, "bible", b.id)); $("bibles").close(); },
    }, h("span", { lang: b.lang }, b.label), " ", b.title === b.label ? null : h("small", { lang: b.lang }, b.title))))),
  ]));
}

$("languages").onclick = (event) => {
  const button = event.target.closest("button");
  if (!button) return;
  update((s) => choose(s, "lang", button.lang));
  showSync();
};
$("language").onchange = showBibles;
$("bible").onclick = () => {
  $("language").value = bible().lang;
  showBibles();
  $("bibles").showModal();
  $("bible-list").querySelector("[aria-pressed=true]")?.scrollIntoView({ block: "center" });
};
$("opener").onchange = (event) => keep((s) => ({ ...s, opener: event.target.value }));
$("start").onchange = (event) => {
  if (!isDay(event.target.value)) return render();
  update((s) => choose(s, "start", event.target.value));
  reset();
  render();
};
$("tabs").onclick = (event) => {
  const tab = event.target.closest("button");
  if (!tab) return;
  view = tab.dataset.view;
  reset();
  render();
  scrollTo(0, 0);
};
$("open-settings").onclick = () => { $("restored").textContent = $("connect-result").textContent = ""; $("settings").showModal(); };
$("nudge-backup").onclick = backUp;
$("backup").onclick = backUp;
$("restore").onchange = restoreFile;
$("connect").onsubmit = connectWith;
$("sync").onclick = syncNow;
$("disconnect").onclick = () => { disconnect(); $("connect-result").textContent = t("disconnected"); showSync(); };
$("fix-sync").onclick = () => $("settings").showModal();

// iOS keeps the app in memory for days: notice a new day, and changes made in another window.
document.addEventListener("visibilitychange", () => {
  if (document.hidden) {
    if (timer) syncNow(); // before iOS suspends the app
    return;
  }
  try { state = load(); } catch {}
  if (now !== today()) reset();
  render();
  syncNow();
});
addEventListener("online", syncNow);
addEventListener("storage", () => { state = load(); render(); });

// Safari and the Home Screen app do not share storage, so settle on the app first.
$("install").hidden = navigator.standalone !== false || !navigator.maxTouchPoints;
navigator.storage?.persist?.().catch(() => {});
navigator.serviceWorker?.register("sw.js").catch(() => {});

// The calendar page says in which language it was read, such as "#en". A choice made here counts more.
const asked = location.hash.slice(1);
if (LANGS.includes(asked) && !state.at.lang && asked !== state.lang) {
  keep((s) => ({ ...s, lang: asked, bible: s.at.bible ? s.bible : fresh(asked).bible }));
}

reset();
render();
syncNow();
