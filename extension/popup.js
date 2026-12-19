/* Send the current page text to a configured /api/predict endpoint. */
(function () {
  "use strict";

  var urlInput = document.getElementById("api-url");
  var keyInput = document.getElementById("api-key");
  var button = document.getElementById("check");
  var statusEl = document.getElementById("status");
  var resultEl = document.getElementById("result");

  function saveSettings() {
    if (typeof chrome !== "undefined" && chrome.storage) {
      chrome.storage.local.set({
        apiUrl: urlInput.value.trim(),
        apiKey: keyInput.value.trim(),
      });
    }
  }

  function loadSettings() {
    if (typeof chrome === "undefined" || !chrome.storage) return;
    chrome.storage.local.get(["apiUrl", "apiKey"], function (data) {
      if (data.apiUrl) urlInput.value = data.apiUrl;
      if (data.apiKey) keyInput.value = data.apiKey;
    });
  }

  function escapeHtml(value) {
    return String(value || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function render(payload) {
    var labelClass = "real";
    if (payload.label === "Fake") labelClass = "fake";
    if (payload.label === "Satire") labelClass = "satire";
    var html = "";
    html += '<div class="label ' + labelClass + '">' +
      escapeHtml(payload.label) + " (" + escapeHtml(payload.confidence) + "%)</div>";
    html += '<div class="meta">Method: ' + escapeHtml(payload.method) + "</div>";
    if (payload.content_type) {
      html += '<div class="meta">Content type: ' + escapeHtml(payload.content_type) + "</div>";
    }
    if (payload.ai_generated) {
      html += '<div class="meta">AI text: ' + escapeHtml(payload.ai_generated.label) +
        " (" + escapeHtml(payload.ai_generated.ai_probability) + "%)</div>";
    }
    html += '<div class="meta">' + escapeHtml(payload.reason) + "</div>";
    if (payload.evidence && payload.evidence.length) {
      html += '<div class="meta">Evidence:<br>';
      payload.evidence.slice(0, 5).forEach(function (item) {
        html += '<a href="' + escapeHtml(item.url) + '" target="_blank" rel="noopener noreferrer">' +
          escapeHtml(item.source) + "</a> (" + escapeHtml(item.stance) + ")<br>";
      });
      html += "</div>";
    }
    if (payload.audit) {
      html += '<div class="meta">Audit ID: ' + escapeHtml(payload.audit.id) + "</div>";
    }
    resultEl.innerHTML = html;
  }

  button.addEventListener("click", function () {
    saveSettings();
    var apiUrl = urlInput.value.trim().replace(/\/+$/, "");
    if (!apiUrl) {
      statusEl.textContent = "Add the API URL first.";
      return;
    }
    button.disabled = true;
    statusEl.textContent = "Reading page...";
    resultEl.innerHTML = "";

    chrome.tabs.query({ active: true, currentWindow: true }, function (tabs) {
      var tab = tabs && tabs[0];
      if (!tab || !tab.id) {
        button.disabled = false;
        statusEl.textContent = "No active tab found.";
        return;
      }
      chrome.scripting.executeScript(
        { target: { tabId: tab.id }, func: function () { return document.body.innerText; } },
        function (results) {
          var text = results && results[0] ? String(results[0].result || "").trim() : "";
          if (text.length < 40) {
            button.disabled = false;
            statusEl.textContent = "This page has too little readable text.";
            return;
          }
          statusEl.textContent = "Checking...";
          var headers = { "Content-Type": "application/json" };
          if (keyInput.value.trim()) headers["X-API-Key"] = keyInput.value.trim();
          fetch(apiUrl + "/api/predict", {
            method: "POST",
            headers: headers,
            body: JSON.stringify({ text: text }),
          })
            .then(function (response) {
              return response.json().then(function (data) {
                if (!response.ok) throw new Error(data.error || ("HTTP " + response.status));
                return data;
              });
            })
            .then(function (payload) {
              statusEl.textContent = "Done.";
              render(payload);
            })
            .catch(function (error) {
              statusEl.textContent = "Check failed: " + error.message;
            })
            .then(function () {
              button.disabled = false;
            });
        }
      );
    });
  });

  loadSettings();
})();
