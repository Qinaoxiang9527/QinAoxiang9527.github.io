(function () {
  "use strict";

  function normalizeTitle(title) {
    return title.normalize("NFKC").toLowerCase().replace(/[\u2010-\u2015]/g, "-")
      .replace(/\s+/g, " ").trim();
  }

  function isCount(value) {
    return Number.isSafeInteger(value) && value >= 0;
  }

  function validate(data, profileId) {
    if (!data || data.schema_version !== 1 || data.scholar_id !== profileId ||
        !isCount(data.citedby) || typeof data.updated !== "string" ||
        !Number.isFinite(Date.parse(data.updated)) || !data.publications ||
        Array.isArray(data.publications) || typeof data.publications !== "object" ||
        !Object.keys(data.publications).length) {
      throw new Error("Invalid Scholar snapshot");
    }
    Object.keys(data.publications).forEach(function (id) {
      var paper = data.publications[id];
      if (!id.startsWith(profileId + ":") || !paper ||
          typeof paper.title !== "string" || !paper.title.trim() || !isCount(paper.num_citations)) {
        throw new Error("Invalid publication in Scholar snapshot");
      }
    });
    return data;
  }

  function citationFor(data, title, id) {
    var matches = id ? [data.publications[id]].filter(Boolean) :
      Object.values(data.publications).filter(function (paper) {
        return normalizeTitle(paper.title) === normalizeTitle(title);
      });
    return matches.length === 1 && isCount(matches[0].num_citations) ? matches[0].num_citations : null;
  }

  function render(root, data) {
    var total = root.querySelector("[data-scholar-total]");
    var updated = root.querySelector("[data-scholar-updated]");
    if (total) total.textContent = String(data.citedby);
    if (updated) {
      updated.textContent = data.updated.slice(0, 10);
      updated.dateTime = data.updated;
      updated.title = "Last successful sync (UTC): " + data.updated;
    }
    root.querySelectorAll("[data-scholar-title]").forEach(function (element) {
      var citations = citationFor(data, element.dataset.scholarTitle, element.dataset.scholarId);
      element.textContent = "Citations: " + (citations === null ? "—" : citations);
    });
  }

  async function fetchSnapshot(url, profileId) {
    var controller = new AbortController();
    var timeout = setTimeout(function () { controller.abort(); }, 8000);
    try {
      var response = await fetch(url, {signal: controller.signal, credentials: "omit", cache: "no-cache"});
      if (!response.ok) throw new Error("Citation snapshot unavailable");
      return validate(await response.json(), profileId);
    } finally {
      clearTimeout(timeout);
    }
  }

  if (typeof module === "object" && module.exports) {
    module.exports = {validate: validate, citationFor: citationFor, render: render};
    return;
  }
  var script = document.currentScript;
  if (!script || !document.querySelector("[data-scholar-total]")) return;
  var newest = -Infinity;
  // Load the bundled snapshot immediately, then accept a newer daily snapshot.
  // If GitHub/Scholar is unavailable, leave the last successfully rendered data.
  [script.dataset.fallbackUrl, script.dataset.statsUrl].forEach(function (url) {
    fetchSnapshot(url, script.dataset.profileId).then(function (data) {
      var timestamp = Date.parse(data.updated);
      if (timestamp >= newest) {
        render(document, data);
        newest = timestamp;
      }
    }).catch(function () { /* Keep the dated snapshot, or the original em dash. */ });
  });
}());
