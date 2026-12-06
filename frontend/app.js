import { loadOptions, searchMessages } from "./api.js";

const $ = id => document.getElementById(id);
const form = $("search-form");
const fields = { event: $("event"), query: $("query"), method: $("method"), top_k: $("top-k"), category: $("category"), mode: $("mode") };
const state = { ready: false, events: [], lastPayload: null, lastFilters: null, searchId: 0, searchController: null, optionsController: null, busy: false };

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function categoryLabel(value) {
  const label = value.replaceAll("_", " ");
  return label.charAt(0).toUpperCase() + label.slice(1);
}

function readFilters() {
  return { event: fields.event.value, query: fields.query.value.trim(), method: fields.method.value,
    top_k: Number(fields.top_k.value), category: fields.category.value,
    mode: fields.category.value ? fields.mode.value : null };
}

function syncControls() {
  const category = fields.category.value;
  fields.mode.disabled = !category;
  $("mode-hint").textContent = !category ? "Choose a category to enable filtering or boosting." : fields.mode.value === "boost"
    ? "Prioritize this category while keeping other matching messages."
    : "Keep only messages predicted to belong to this category.";
  $("pending-changes").hidden = state.busy || !state.lastFilters || JSON.stringify(readFilters()) === JSON.stringify(state.lastFilters);
}

function setBusy(busy) {
  state.busy = busy;
  $("loading").hidden = !busy;
  $("results-list").setAttribute("aria-busy", String(busy));
  $("search-button-label").textContent = busy ? "Search again" : "Search messages";
  $("search-button").setAttribute("aria-label", busy ? "Search again with current settings" : "Search messages");
  // Keep the form usable. A newer request cancels and supersedes the old one.
  if (busy) {
    for (const id of ["welcome", "empty", "results-list", "search-error", "previous-results", "result-count", "pending-changes"]) $(id).hidden = true;
    $("result-announcement").textContent = "Searching the selected event.";
  }
}

function renderSummary(filters, payload) {
  const summary = $("applied-filters");
  summary.replaceChildren();
  summary.hidden = false;
  summary.append(element("p", "context-query", `“${filters.query}”`));
  const eventName = state.events.find(event => event.event_id === filters.event)?.name || filters.event;
  let category = "All categories";
  if (filters.category) category = `${filters.mode === "boost" ? "Boost" : "Filter"} · ${categoryLabel(filters.category)}`;
  for (const text of [eventName, filters.method === "bm25" ? "BM25" : "TF-IDF", category, `Up to ${filters.top_k} results`]) summary.append(element("span", "context-chip", text));
  if (filters.category && filters.mode === "boost" && Number.isFinite(payload?.boost_factor)) summary.append(element("span", "context-chip", `Category score × ${payload.boost_factor}`));
}

function renderHit(hit, filters) {
  const item = element("li", "result-card");
  item.dataset.messageId = hit.message_id;
  item.dataset.category = hit.predicted_category;
  item.dataset.rank = String(hit.rank);
  const rank = element("span", "rank", `#${hit.rank}`);
  rank.setAttribute("aria-label", `Rank ${hit.rank}`);
  const content = element("article", "message-content");
  // HumAID text is untrusted text, never HTML.
  content.append(element("p", "message-text", hit.text));
  const meta = element("div", "result-meta");
  meta.append(element("span", "category-tag", `Predicted · ${categoryLabel(hit.predicted_category)}`));
  if (filters.category && filters.mode === "boost" && hit.original_rank !== hit.rank) {
    const change = element("span", `rank-change${hit.rank < hit.original_rank ? " improved" : ""}`, `Baseline #${hit.original_rank} → #${hit.rank}`);
    change.setAttribute("aria-label", `Baseline rank ${hit.original_rank}, current rank ${hit.rank}`);
    meta.append(change);
  }
  content.append(meta);
  const details = element("details", "result-details");
  details.append(element("summary", "", "Scores and message ID"));
  const data = element("dl", "detail-grid");
  const facts = [
    ["Retrieval score", hit.score.toPrecision(6)], ["Ranking score", hit.ranking_score.toPrecision(6)],
    ["Baseline rank", `#${hit.original_rank}`], ["Final rank", `#${hit.rank}`], ["Message ID", hit.message_id],
  ];
  for (const [label, value] of facts) {
    const pair = element("div", label === "Message ID" ? "message-id" : "");
    pair.append(element("dt", "", label), element("dd", "", value));
    data.append(pair);
  }
  details.append(data, element("p", "score-note", "Scores are specific to the selected retrieval method."));
  content.append(details);
  item.append(rank, content);
  return item;
}

function renderResults(payload, filters) {
  renderSummary(filters, payload);
  const hits = payload.results;
  const list = $("results-list");
  list.replaceChildren(...hits.map(hit => renderHit(hit, filters)));
  list.hidden = !hits.length;
  $("welcome").hidden = true;
  $("empty").hidden = !!hits.length;
  $("result-count").hidden = false;
  $("result-count").textContent = `${hits.length} ${hits.length === 1 ? "message" : "messages"} shown`;
  $("clear-category").hidden = !filters.category;
  $("empty-copy").textContent = filters.category ? "Try broader keywords, another event, or search all categories." : "Try broader keywords or a different event.";
  $("result-announcement").textContent = hits.length ? `${hits.length} ${hits.length === 1 ? "message" : "messages"} found.` : "No matching messages. Try different keywords or categories.";
}

async function runSearch() {
  if (!state.ready) return;
  const filters = readFilters();
  if (!filters.query) {
    $("query-error").textContent = "Enter keywords to search.";
    $("query-error").hidden = false;
    fields.query.setAttribute("aria-invalid", "true");
    $("result-announcement").textContent = "Enter keywords to search.";
    fields.query.focus();
    return;
  }
  if (!filters.event) { fields.event.focus(); return; }
  $("query-error").hidden = true;
  fields.query.removeAttribute("aria-invalid");
  state.searchController?.abort();
  const controller = new AbortController();
  state.searchController = controller;
  const id = ++state.searchId;
  setBusy(true);
  renderSummary(filters);
  try {
    const payload = await searchMessages(filters, { signal: controller.signal });
    if (id !== state.searchId) return;
    state.lastFilters = filters;
    state.lastPayload = payload;
    renderResults(payload, filters);
    if (matchMedia("(max-width: 760px)").matches && JSON.stringify(readFilters()) === JSON.stringify(filters)) {
      $("results-heading").scrollIntoView({ block: "start", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth" });
    }
  } catch (error) {
    if (id !== state.searchId || error.name === "AbortError") return;
    if (state.lastPayload) {
      renderResults(state.lastPayload, state.lastFilters);
      $("previous-results").hidden = false;
    } else {
      $("applied-filters").hidden = true;
    }
    $("search-error-message").textContent = error.message;
    $("search-error").hidden = false;
    $("result-announcement").textContent = "The search could not be completed.";
  } finally {
    if (id === state.searchId) { setBusy(false); syncControls(); }
  }
}

async function initializeOptions() {
  state.searchController?.abort();
  ++state.searchId;
  setBusy(false);
  state.optionsController?.abort();
  const controller = new AbortController();
  state.optionsController = controller;
  state.ready = false;
  $("search-fields").disabled = true;
  $("reload-options").disabled = true;
  $("connection-error").hidden = true;
  $("example-search").disabled = true;
  $("catalog-status").textContent = "Loading search options…";
  try {
    const { events, categories } = await loadOptions({ signal: controller.signal });
    if (controller.signal.aborted) return;
    const selectedEvent = fields.event.value;
    const selectedCategory = fields.category.value;
    state.events = events;
    fields.event.replaceChildren(...events.map(event => new Option(event.name, event.event_id)));
    fields.category.replaceChildren(new Option("All categories", ""), ...categories.map(category => new Option(categoryLabel(category), category)));
    if (events.some(event => event.event_id === selectedEvent)) fields.event.value = selectedEvent;
    if (categories.includes(selectedCategory)) fields.category.value = selectedCategory;
    state.ready = true;
    $("search-fields").disabled = false;
    $("catalog-status").textContent = `${events.length} events · ${categories.length} categories`;
    const canShowExample = events.some(event => event.event_id === "california_wildfires_2018");
    $("example-search").hidden = !canShowExample;
    $("example-caption").hidden = !canShowExample;
    $("example-search").disabled = false;
    syncControls();
  } catch (error) {
    if (controller.signal.aborted) return;
    $("connection-message").textContent = error.message;
    $("connection-error").hidden = false;
    $("catalog-status").textContent = "Search service unavailable";
  } finally {
    if (state.optionsController === controller) $("reload-options").disabled = false;
  }
}

form.addEventListener("submit", event => { event.preventDefault(); runSearch(); });
form.addEventListener("input", () => {
  $("query-error").hidden = true;
  fields.query.removeAttribute("aria-invalid");
  syncControls();
});
form.addEventListener("change", syncControls);
$("reload-options").addEventListener("click", initializeOptions);
$("retry-search").addEventListener("click", runSearch);
$("clear-category").addEventListener("click", () => { fields.category.value = ""; syncControls(); runSearch(); });
$("example-search").addEventListener("click", () => {
  fields.event.value = "california_wildfires_2018";
  fields.query.value = "death toll and injuries";
  fields.method.value = "bm25";
  fields.top_k.value = "10";
  fields.category.value = "";
  syncControls();
  runSearch();
});
$("help-open").addEventListener("click", () => $("help-dialog").showModal());
$("help-close").addEventListener("click", () => $("help-dialog").close());
initializeOptions();
