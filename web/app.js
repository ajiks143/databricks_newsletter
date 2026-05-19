const DATA_URL = "/output.json";

const state = {
  items: [],
  errors: [],
  activeTags: new Set(),
  query: "",
  sort: "date-desc",
};

const $ = (id) => document.getElementById(id);

function stripHtml(html) {
  if (!html) return "";
  const doc = new DOMParser().parseFromString(html, "text/html");
  return (doc.body.textContent || "").replace(/\s+/g, " ").trim();
}

function escapeHtml(text) {
  const el = document.createElement("span");
  el.textContent = text;
  return el.innerHTML;
}

function formatDate(iso) {
  if (!iso) return "No date";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "No date";
  return date.toLocaleDateString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

function parseDate(iso) {
  if (!iso) return 0;
  const t = new Date(iso).getTime();
  return Number.isNaN(t) ? 0 : t;
}

function itemSearchText(item) {
  const parts = [
    item.title,
    item.url,
    item.source_name,
    item.source_id,
    item.category,
    item.kind,
    stripHtml(item.summary),
    ...(item.tags || []),
  ];
  return parts.filter(Boolean).join(" ").toLowerCase();
}

function buildTagCounts(items) {
  const counts = new Map();
  for (const item of items) {
    for (const tag of item.tags || []) {
      counts.set(tag, (counts.get(tag) || 0) + 1);
    }
  }
  return [...counts.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
}

function matchesFilters(item) {
  if (state.activeTags.size > 0) {
    const tags = item.tags || [];
    const matchesTag = [...state.activeTags].some((t) => tags.includes(t));
    if (!matchesTag) return false;
  }
  if (state.query) {
    const haystack = itemSearchText(item);
    const terms = state.query.toLowerCase().split(/\s+/).filter(Boolean);
    if (!terms.every((term) => haystack.includes(term))) return false;
  }
  return true;
}

function sortItems(items) {
  const sorted = [...items];
  switch (state.sort) {
    case "date-asc":
      sorted.sort((a, b) => parseDate(a.published_at) - parseDate(b.published_at));
      break;
    case "title-asc":
      sorted.sort((a, b) => a.title.localeCompare(b.title));
      break;
    default:
      sorted.sort((a, b) => parseDate(b.published_at) - parseDate(a.published_at));
  }
  return sorted;
}

function renderTags() {
  const tagList = $("tag-list");
  const counts = buildTagCounts(state.items);
  tagList.innerHTML = counts
    .map(([tag, count]) => {
      const active = state.activeTags.has(tag) ? " active" : "";
      return `<button type="button" class="tag-chip${active}" data-tag="${escapeHtml(tag)}">${escapeHtml(tag)}<span class="count">${count}</span></button>`;
    })
    .join("");

  tagList.querySelectorAll(".tag-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      const tag = chip.dataset.tag;
      if (state.activeTags.has(tag)) {
        state.activeTags.delete(tag);
      } else {
        state.activeTags.add(tag);
      }
      $("clear-tags").classList.toggle("hidden", state.activeTags.size === 0);
      render();
    });
  });
}

function renderAlerts() {
  const alerts = $("alerts");
  if (!state.errors.length) {
    alerts.innerHTML = "";
    return;
  }
  const list = state.errors
    .map((e) => `<li><strong>${escapeHtml(e.source_id)}</strong>: ${escapeHtml(e.message)}</li>`)
    .join("");
  alerts.innerHTML = `<div class="alert alert-error" role="status"><strong>${state.errors.length} source(s) failed during collection</strong><ul style="margin:0.5rem 0 0;padding-left:1.25rem">${list}</ul></div>`;
}

function renderResults() {
  const filtered = sortItems(state.items.filter(matchesFilters));
  const results = $("results");

  $("stats").innerHTML = `Showing <strong>${filtered.length}</strong> of <strong>${state.items.length}</strong> items`;

  if (!filtered.length) {
    results.innerHTML = `
      <div class="empty">
        <h3>No items match</h3>
        <p>Try clearing tag filters or changing your search terms.</p>
      </div>`;
    return;
  }

  results.innerHTML = filtered.map(renderCard).join("");
}

function renderCard(item) {
  const summary = stripHtml(item.summary);
  const tags = (item.tags || [])
    .map((t) => `<span class="item-tag">${escapeHtml(t)}</span>`)
    .join("");
  const kindLabel = (item.kind || "entry").replace(/_/g, " ");

  return `
    <article class="card">
      <h3 class="card-title"><a href="${escapeHtml(item.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(item.title)}</a></h3>
      <div class="card-meta">
        <span>${formatDate(item.published_at)}</span>
        <span>${escapeHtml(item.source_name)}</span>
        <span class="kind">${escapeHtml(kindLabel)}</span>
      </div>
      ${tags ? `<div class="card-tags">${tags}</div>` : ""}
      ${summary ? `<p class="card-summary">${escapeHtml(summary)}</p>` : ""}
    </article>`;
}

function render() {
  renderTags();
  renderAlerts();
  renderResults();
}

async function loadData() {
  $("alerts").innerHTML = `<div class="alert alert-loading">Loading ${DATA_URL}…</div>`;
  const response = await fetch(DATA_URL);
  if (!response.ok) {
    throw new Error(`Failed to load data (${response.status})`);
  }
  const payload = await response.json();
  state.items = payload.items || [];
  state.errors = payload.errors || [];
  render();
}

function bindEvents() {
  $("search").addEventListener("input", (e) => {
    state.query = e.target.value.trim();
    renderResults();
  });

  $("sort").addEventListener("change", (e) => {
    state.sort = e.target.value;
    renderResults();
  });

  $("clear-tags").addEventListener("click", () => {
    state.activeTags.clear();
    $("clear-tags").classList.add("hidden");
    render();
  });
}

bindEvents();
loadData().catch((err) => {
  $("alerts").innerHTML = `<div class="alert alert-error">Could not load data: ${escapeHtml(err.message)}. Run <code>python -m newsletter.serve</code> from the project root.</div>`;
  $("stats").textContent = "—";
});
