import { API_BASE_URL, REQUEST_TIMEOUT_MS } from "./config.js";

export class ApiError extends Error {
  constructor(message, status = 0) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export function searchParams({ event, query, method, category, mode, top_k }) {
  const params = new URLSearchParams({ event, query: query.trim(), method, top_k: String(top_k) });
  // An empty category is an invalid category ID to the API. Omit it entirely.
  if (category) {
    params.set("category", category);
    params.set("mode", mode);
  }
  return params;
}

function errorMessage(status, detail) {
  if (status === 404) return "This event or category is no longer available. Reload the search options and try again.";
  if (status === 422) return "Some search settings are invalid. Check the event, keywords and result limit, then try again.";
  if (status >= 500) return "The search service could not complete this request. Please try again.";
  return typeof detail === "string" ? detail : "The search could not be completed. Please try again.";
}

export async function requestJson(path, { signal, timeoutMs = REQUEST_TIMEOUT_MS } = {}) {
  const controller = new AbortController();
  let timedOut = false;
  const abort = () => controller.abort();
  if (signal?.aborted) controller.abort();
  else signal?.addEventListener("abort", abort, { once: true });
  const timeout = setTimeout(() => { timedOut = true; controller.abort(); }, timeoutMs);
  try {
    const response = await fetch(`${API_BASE_URL.replace(/\/$/, "")}${path}`, {
      signal: controller.signal,
      headers: { Accept: "application/json" },
    });
    if (!response.ok) {
      const payload = await response.json().catch(() => ({}));
      throw new ApiError(errorMessage(response.status, payload.detail), response.status);
    }
    try {
      return await response.json();
    } catch {
      throw new ApiError("The search service returned an unreadable response. Please try again.");
    }
  } catch (error) {
    if (signal?.aborted) throw new DOMException("Search cancelled", "AbortError");
    if (timedOut) throw new ApiError("The search service took too long to respond. Please try again.");
    if (error instanceof ApiError) throw error;
    throw new ApiError("Cannot connect to the search service. Make sure it is running, then try again.");
  } finally {
    clearTimeout(timeout);
    signal?.removeEventListener("abort", abort);
  }
}

export async function loadOptions(options) {
  const [events, categories] = await Promise.all([
    requestJson("/events", options), requestJson("/categories", options),
  ]);
  if (!Array.isArray(events) || !events.length || events.some(e => typeof e.event_id !== "string" || typeof e.name !== "string") ||
      !Array.isArray(categories) || !categories.length || categories.some(c => typeof c !== "string")) {
    throw new ApiError("Search options are unavailable. Please reload the options.");
  }
  return { events, categories };
}

export async function searchMessages(filters, options) {
  const payload = await requestJson(`/search?${searchParams(filters)}`, options);
  if (!payload || !Array.isArray(payload.results) || payload.results.some(hit =>
    typeof hit.message_id !== "string" || typeof hit.text !== "string" || typeof hit.predicted_category !== "string" ||
    !Number.isInteger(hit.rank) || !Number.isInteger(hit.original_rank) ||
    !Number.isFinite(hit.score) || !Number.isFinite(hit.ranking_score))) {
    throw new ApiError("The search service returned incomplete results. Please try again.");
  }
  return payload;
}
