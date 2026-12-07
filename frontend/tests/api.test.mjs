import { test, afterEach } from "node:test";
import assert from "node:assert/strict";
import { requestJson, searchParams, searchMessages, ApiError } from "../api.js";

const originalFetch = globalThis.fetch;
afterEach(() => { globalThis.fetch = originalFetch; });
const filters = { event: "california_wildfires_2018", query: " death toll & injuries ", method: "bm25", top_k: 10, category: "", mode: "boost" };

test("all-category requests omit both category and mode", () => {
  const params = searchParams(filters);
  assert.equal(params.has("category"), false);
  assert.equal(params.has("mode"), false);
  assert.equal(params.get("query"), "death toll & injuries");
  assert.equal(params.get("event"), filters.event);
  assert.equal(params.get("top_k"), "10");
});

test("category mode and special characters round-trip through query encoding", () => {
  const params = new URLSearchParams(searchParams({ ...filters, category: "injured_or_dead_people" }).toString());
  assert.equal(params.get("category"), "injured_or_dead_people");
  assert.equal(params.get("mode"), "boost");
  assert.equal(params.get("query"), "death toll & injuries");
});

test("an empty results array is a successful search", async () => {
  globalThis.fetch = async () => Response.json({ results: [] });
  assert.deepEqual((await searchMessages(filters)).results, []);
});

test("incomplete result records are reported rather than rendered", async () => {
  globalThis.fetch = async () => Response.json({ results: [{ text: "incomplete" }] });
  await assert.rejects(searchMessages(filters), error => error instanceof ApiError && /incomplete/.test(error.message));
});

test("404 and structured validation errors produce useful messages", async () => {
  globalThis.fetch = async () => Response.json({ detail: "Unknown event" }, { status: 404 });
  await assert.rejects(requestJson("/search"), error => error.status === 404 && /Reload/.test(error.message));
  globalThis.fetch = async () => Response.json({ detail: [{ loc: ["query", "top_k"], msg: "invalid" }] }, { status: 422 });
  await assert.rejects(requestJson("/search"), error => error.status === 422 && /settings/.test(error.message));
});

test("connection failure is distinct from zero results", async () => {
  globalThis.fetch = async () => { throw new TypeError("Failed to fetch"); };
  await assert.rejects(searchMessages(filters), /Cannot connect/);
});

function pendingFetch(_url, { signal }) {
  return new Promise((_resolve, reject) => {
    const abort = () => reject(new DOMException("Aborted", "AbortError"));
    if (signal.aborted) abort();
    else signal.addEventListener("abort", abort, { once: true });
  });
}

test("superseded requests remain cancellations, not connection errors", async () => {
  globalThis.fetch = pendingFetch;
  const controller = new AbortController();
  const promise = requestJson("/events", { signal: controller.signal });
  controller.abort();
  await assert.rejects(promise, error => error.name === "AbortError");
});

test("timeout gives a retryable error", async () => {
  globalThis.fetch = pendingFetch;
  await assert.rejects(requestJson("/events", { timeoutMs: 5 }), /too long/);
});
