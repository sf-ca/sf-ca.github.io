// Use the built app in a browser, as an iPhone. ENGINE=webkit tries the engine of Safari.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { after, before, test } from "node:test";
import * as playwright from "playwright";
import { BASE, serve } from "./serve.js";

const engine = playwright[process.env.ENGINE ?? "chromium"];
let browser, server, url;
before(async () => {
  server = await serve();
  url = `http://localhost:${server.address().port}${BASE}`;
  browser = await engine.launch();
});
after(async () => {
  await browser?.close();
  server?.close();
});

async function open(t, { at = "2027-01-05T12:00:00", github, scheme, lang = "en", viewport } = {}) {
  const { defaultBrowserType, ...iphone } = playwright.devices["iPhone 13"];
  const device = viewport ? { viewport } : iphone;
  const context = await browser.newContext({ ...device, colorScheme: scheme, serviceWorkers: github ? "block" : "allow" });
  const page = await context.newPage();
  if (github) await page.route("https://api.github.com/**", github);
  const errors = [];
  page.on("pageerror", (error) => errors.push(error));
  page.on("console", (m) => { if (/Content.Security.Policy/i.test(m.text())) errors.push(m.text()); });
  t.after(async () => {
    await context.close();
    assert.deepEqual(errors, []);
  });
  await page.clock.setFixedTime(new Date(at));
  await page.goto(lang ? `${url}#${lang}` : url);
  await page.locator(".card").first().waitFor();
  return page;
}

const shot = async (page, name) => {
  if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/${name}.png` });
};
const first = (page) => page.locator(".card").first();

async function choose(page, name, lang = "zh-Hant") {
  await page.locator("#bible").click();
  await page.locator("#language").selectOption(lang);
  await page.locator("#bible-list").getByText(name, { exact: true }).click();
  await page.locator("#bibles").waitFor({ state: "hidden" });
}

test("schedule starts at the first unread day, and remembers", async (t) => {
  const page = await open(t);
  assert.equal(await first(page).getAttribute("data-day"), "2027-01-01");
  assert.equal(await page.locator("#status").textContent(), "8 to catch up");
  const link = first(page).locator("a").first();
  assert.equal(await link.textContent(), "Matthew 1");
  await choose(page, "和合本（繁體）");
  assert.equal(await link.textContent(), "馬太福音 1");
  await page.evaluate(() => document.fonts.ready);
  assert.equal(await link.getAttribute("href"), "https://biblia.com/bible/hlybbltrdshndtn/Mt.1");
  await first(page).getByRole("checkbox").first().click();
  await shot(page, "schedule");
  await first(page).getByRole("button", { name: /^Mark all/ }).click();
  assert.equal(await first(page).getAttribute("data-day"), "2027-01-01", "stays until the next visit");
  await choose(page, "和合本修訂版");
  await page.reload();
  assert.equal(await first(page).getAttribute("data-day"), "2027-01-02");
  assert.equal(await page.locator("#status").textContent(), "6 to catch up");
  assert.equal(await first(page).locator("a").first().getAttribute("href"), "https://ref.ly/logosres/rcuv?ref=Bible.Ps1");
});

test("begins in Traditional Chinese, and English is one tap away", async (t) => {
  const page = await open(t, { lang: "" });
  const link = first(page).locator("a").first();
  assert.equal(await page.locator("#status").textContent(), "待補 8 段");
  assert.equal(await link.textContent(), "馬太福音 1");
  await shot(page, "zh-schedule");
  await page.getByRole("button", { name: "月", exact: true }).click();
  await shot(page, "zh-month");
  await page.getByRole("button", { name: "週", exact: true }).click();
  await shot(page, "zh-week");
  await page.getByRole("button", { name: "設定" }).click();
  await shot(page, "zh-settings");
  await page.getByRole("button", { name: "完成" }).click();
  await page.getByRole("button", { name: "简体" }).click();
  assert.equal(await page.locator("#open-settings").textContent(), "设置");
  await shot(page, "hans-week");
  await page.getByRole("button", { name: "English" }).click();
  assert.equal(await page.locator("#status").textContent(), "8 to catch up");
  await page.reload();
  assert.equal(await link.textContent(), "Matthew 1");
  assert.equal(await page.locator("html").getAttribute("lang"), "en");
  // the choice counts more than the page it was opened from
  await page.goto("about:blank");
  await page.goto(`${url}#zh-Hans`);
  assert.equal(await page.locator("#open-settings").textContent(), "Settings");
  // nothing is left out in any language
  assert.equal(await page.locator("[data-text]:empty").count(), 0);
});

test("week and month", async (t) => {
  const page = await open(t);
  await page.getByRole("button", { name: "Week", exact: true }).click();
  assert.equal(await page.locator(".card").count(), 7);
  assert.equal(await first(page).getAttribute("data-day"), "2027-01-03");
  await page.getByRole("button", { name: "Previous week" }).click();
  assert.equal(await first(page).getAttribute("data-day"), "2026-12-27");
  await shot(page, "week");
  await page.getByRole("button", { name: "Month", exact: true }).click();
  assert.equal(await first(page).getAttribute("data-day"), "2027-01-05");
  await page.getByRole("button", { name: /^Sunday, January 3,/ }).click();
  await first(page).getByRole("checkbox").nth(1).click();
  await page.getByRole("button", { name: "Sunday, January 3, 1 of 2 read" }).waitFor();
  await shot(page, "month");
  const wide = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
  assert.ok(!wide, "no sideways scrolling");
});

test("backup and restore", async (t) => {
  const page = await open(t);
  await page.evaluate(() => { navigator.canShare = undefined; });
  await first(page).getByRole("button", { name: /^Mark all/ }).click();
  await page.getByRole("button", { name: "Settings" }).click();
  await shot(page, "settings");
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("button", { name: "Back up" }).click(),
  ]);
  const buffer = await readFile(await download.path());

  const other = await open(t);
  await other.getByRole("button", { name: "Settings" }).click();
  const choose = (name, content) =>
    other.locator("#restore").setInputFiles({ name, mimeType: "application/json", buffer: content });
  await choose("bad.json", Buffer.from("{}"));
  await other.getByText("not a backup").waitFor();
  await choose("good.json", buffer);
  await other.getByText("Restored.").waitFor();
  await other.getByRole("button", { name: "Done" }).click();
  assert.equal(await first(other).getAttribute("data-day"), "2027-01-02");
});

/** A stand-in for the gists of a GitHub account. */
function fakeGitHub() {
  const gists = [{ id: "other", created_at: "2020", files: { "notes.txt": { content: "" } } }];
  const github = { gists, writes: 0, token: "ghp_good" };
  github.handle = async (route) => {
    const request = route.request();
    const headers = { "access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "*" };
    const answer = (status, json) => route.fulfill({ status, json, headers });
    if (request.method() === "OPTIONS") return answer(200, {});
    if (request.headers().authorization !== `Bearer ${github.token}`) return answer(401, {});
    const id = new URL(request.url()).pathname.split("/")[2];
    const gist = gists.find((g) => g.id === id);
    if (request.method() === "POST") {
      github.writes++;
      const { files, public: open } = request.postDataJSON();
      gists.push({ id: "ours", created_at: "2027", public: open, files });
      return answer(201, gists.at(-1));
    }
    if (!id) return answer(200, gists);
    if (!gist) return answer(404, {});
    if (request.method() === "PATCH") {
      github.writes++;
      Object.assign(gist.files, request.postDataJSON().files);
    }
    return answer(200, gist);
  };
  github.saved = () => JSON.parse(gists.find((g) => g.id === "ours").files["sfca-bible-reading.json"].content);
  return github;
}

async function connect(page, token) {
  await page.getByRole("button", { name: "Settings" }).click();
  await page.getByLabel("GitHub token").fill(token);
  await page.getByRole("button", { name: "Connect", exact: true }).click();
}

async function until(check) {
  for (let i = 0; i < 100; i++) {
    if (await check()) return;
    await new Promise((resolve) => setTimeout(resolve, 50));
  }
  assert.fail(`never: ${check}`);
}

test("sync: a token alone brings everything back", async (t) => {
  const github = fakeGitHub();
  const page = await open(t, { github: github.handle });
  await first(page).getByRole("button", { name: /^Mark all/ }).click();
  await connect(page, "ghp_bad");
  await page.getByText("no longer accepts the token").waitFor();
  await page.getByLabel("GitHub token").fill("ghp_good");
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  await page.getByText(/^Synced/).waitFor();
  await shot(page, "synced");
  await page.getByRole("button", { name: "Done" }).click();
  assert.equal(github.gists.at(-1).public, false);
  assert.ok(!JSON.stringify(github.gists).includes("ghp_"));

  // a change is sent by itself
  await choose(page, "和合本修訂版");
  await until(() => github.saved().bible === "rcuv");

  // months later, on a new phone
  const other = await open(t, { github: github.handle, at: "2027-03-05T12:00:00" });
  assert.equal(await first(other).getAttribute("data-day"), "2027-03-01");
  const writes = github.writes;
  await connect(other, "ghp_good");
  await other.getByText(/^Synced/).waitFor();
  await other.getByRole("button", { name: "Done" }).click();
  assert.equal(await first(other).getAttribute("data-day"), "2027-01-02");
  assert.equal(await other.locator("#bible").textContent(), "和合本修訂版");
  assert.equal(github.writes, writes, "nothing to write back");
  assert.equal(github.gists.length, 2);

  // what one reads, the other sees when it is opened again
  await first(other).getByRole("button", { name: /^Mark all/ }).click();
  await until(() => github.saved().done["2027-01-02"] === 3);
  await page.reload();
  await page.locator(".card[data-day='2027-01-03']").first().waitFor();
  await until(async () => (await first(page).getAttribute("data-day")) === "2027-01-03");

  // the token expires
  github.token = "ghp_new";
  await page.reload();
  await page.getByText("Sync has stopped").waitFor();
  await page.getByRole("button", { name: "Enter a new one" }).click();
  await page.getByLabel("GitHub token").fill("ghp_new");
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  await page.getByText(/^Synced/).waitFor();
  assert.ok(await page.locator("#sync-error").isHidden());
});

test("sync leaves alone a gist it cannot read", async (t) => {
  const github = fakeGitHub();
  const content = '{"app":"sfca-bible-reading","version":99}';
  github.gists.push({ id: "ours", created_at: "2027", files: { "sfca-bible-reading.json": { content } } });
  const page = await open(t, { github: github.handle });
  await connect(page, "ghp_good");
  await page.getByText("left as it is").waitFor();
  assert.equal(github.writes, 0);
});

test("Bibles in other languages, and the web app", async (t) => {
  const page = await open(t, {});
  const link = first(page).locator("a").first();
  await choose(page, "LSG", "fr");
  assert.equal(await link.textContent(), "Matthieu 1");
  await page.locator("#bible").click();
  await shot(page, "bibles-fr");
  await page.locator("#language").selectOption("en");
  await shot(page, "bibles-en");
  await page.locator("#bible-list").getByText("LSB (Logos)", { exact: true }).click();
  assert.equal(await link.getAttribute("href"), "https://ref.ly/logosres/lgcystndrdbblsb?ref=Bible.Mt1");
  await page.getByRole("button", { name: "Settings" }).click();
  await page.getByLabel("Logos on the web").check();
  await page.getByRole("button", { name: "Done" }).click();
  await page.reload();
  assert.equal(await link.getAttribute("href"), "https://app.logos.com/books/lgcystndrdbblsb/references/bible.61.1.1");
  await page.locator("#bible").click();
  await page.locator("#language").selectOption("ko");
  await page.locator("#bible-list button").first().click();
  await shot(page, "korean");
});

test("no font is fetched unless it is needed", async (t) => {
  const page = await open(t, {});
  const fonts = () => page.evaluate(async () => {
    await document.fonts.ready;
    return [...document.fonts].filter((f) => f.status !== "unloaded").map((f) => f.family);
  });
  assert.deepEqual(await fonts(), []);
  const cached = await page.evaluate(async () => {
    await navigator.serviceWorker.ready;
    const [key] = await caches.keys();
    return (await (await caches.open(key)).keys()).filter((r) => r.url.endsWith(".woff2")).length;
  });
  assert.equal(cached, 0);
});

test("wide screens", async (t) => {
  for (const [width, height, columns] of [[768, 1024, 2], [1280, 800, 3], [1920, 1080, 3]]) {
    const page = await open(t, { viewport: { width, height } });
    const box = (locator) => locator.boundingBox();
    for (const view of ["Month", "Week", "Schedule"]) {
      const tab = page.getByRole("button", { name: view, exact: true });
      await tab.click();
      assert.ok((await box(tab)).y < 100, "the tabs are at the top");
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `${view} at ${width}`);
      await shot(page, `${view}-${width}`);
      if (view === "Month") {
        const [grid, day] = [await box(page.locator(".grid")), await box(first(page))];
        assert.ok(day.x >= grid.x + grid.width, "the day is beside the calendar");
      } else {
        const tops = await page.locator(".card").evaluateAll((all) => all.map((c) => c.offsetTop));
        assert.equal(tops.filter((top) => top === tops[0]).length, columns, `${view} at ${width}`);
      }
    }
    await page.locator("#bible").click();
    await shot(page, `Bibles-${width}`);
  }
});

test("dark", async (t) => {
  const page = await open(t, { scheme: "dark" });
  await first(page).getByRole("checkbox").nth(1).click();
  await shot(page, "dark");
});

test("opens offline", async (t) => {
  const page = await open(t);
  await page.evaluate(() => navigator.serviceWorker.ready.then(() => true));
  const cached = await page.evaluate(async () => {
    const [key] = await caches.keys();
    return (await (await caches.open(key)).keys()).map((r) => new URL(r.url).pathname.split("/").pop());
  });
  for (const name of ["", "app.js", "data.js", "style.css"]) assert.ok(cached.includes(name), name);
  // WebKit's offline mode in Playwright skips service workers, so only Chromium reloads here.
  if (engine.name() === "chromium") {
    await page.waitForFunction(() => navigator.serviceWorker.controller);
    await page.context().setOffline(true);
    await page.reload();
    await first(page).waitFor();
  }
});
