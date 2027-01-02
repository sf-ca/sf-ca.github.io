// Keeps progress in a secret gist of the reader's GitHub account. The token is all it needs:
// the gist is found by the name of its file, so a new device picks up where the old one was.
import { parse, shared } from "./store.js";

const API = "https://api.github.com";
const KEY = "sfca-reading-sync"; // apart from progress, so that no backup or gist holds the token
export const FILE = "sfca-bible-reading.json";

/** The connection, {token, gist, at, refused}, or null. `at` is when it last synced, in ms. */
export function connection() {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY));
    return typeof saved?.token === "string" ? saved : null;
  } catch {
    return null;
  }
}
export const connect = (link) => localStorage.setItem(KEY, JSON.stringify(link));
export const disconnect = () => localStorage.removeItem(KEY);

export class SyncError extends Error {
  constructor(kind, text, status) {
    super(text);
    this.kind = kind; // "offline", "token", "missing" or "other"
    this.text = text; // its name in text.js
    this.status = status;
  }
}

async function request(token, path, method = "GET", body) {
  let response;
  try {
    response = await fetch(API + path, {
      method,
      cache: "no-store",
      signal: AbortSignal.timeout(20_000),
      headers: {
        Accept: "application/vnd.github+json",
        Authorization: `Bearer ${token}`,
        "X-GitHub-Api-Version": "2022-11-28",
      },
      body: body && JSON.stringify(body),
    });
  } catch {
    throw new SyncError("offline", "offline");
  }
  if (response.ok) return response.json();
  if (response.status === 401) {
    throw new SyncError("token", "refused");
  }
  if (response.status === 404 && method === "GET") throw new SyncError("missing", "missing");
  if (response.headers.get("x-ratelimit-remaining") === "0" || response.status === 429) {
    throw new SyncError("other", "wait");
  }
  if (response.status === 403 || response.status === 404) {
    throw new SyncError("token", "scope");
  }
  throw new SyncError("other", "failed", response.status);
}

async function find(token) {
  const found = [];
  for (let page = 1; ; page++) {
    const gists = await request(token, `/gists?per_page=100&page=${page}`);
    found.push(...gists.filter((gist) => gist.files[FILE]));
    if (gists.length < 100) break;
  }
  // every device must settle on the same one
  return found.sort((a, b) => (a.created_at < b.created_at ? -1 : 1))[0]?.id;
}

const files = (state) => ({ files: { [FILE]: { content: shared(state) } } });

/**
 * Bring this device and the gist together. `receive(there)` must add what the gist holds to
 * this device, and return the result. Returns the id of the gist.
 */
export async function sync({ token, gist }, state, receive) {
  let current;
  if (gist) {
    try {
      current = await request(token, `/gists/${gist}`);
    } catch (error) {
      if (error.kind !== "missing") throw error;
    }
  }
  if (!current?.files[FILE]) {
    const id = await find(token);
    if (!id) {
      const made = await request(token, "/gists", "POST", {
        description: "Progress of the SFCA Bible reading app",
        public: false,
        ...files(state),
      });
      return made.id;
    }
    current = await request(token, `/gists/${id}`);
  }
  const file = current.files[FILE];
  let there;
  try {
    if (file.truncated) throw new Error("too long");
    there = parse(file.content);
  } catch {
    // Writing now could destroy progress that only needs a newer app.
    throw new SyncError("other", "unreadable");
  }
  const both = receive(there);
  if (shared(both) !== shared(there)) await request(token, `/gists/${current.id}`, "PATCH", files(both));
  return current.id;
}
