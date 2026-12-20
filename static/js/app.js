/* Shared script: connection badge, tabs, example chips, submit feedback, copy. */
(function () {
  "use strict";

  function paintStatus() {
    var el = document.getElementById("status");
    if (!el) return;
    var text = el.querySelector(".status-text");
    if (navigator.onLine) {
      el.className = "status-pill online";
      if (text) text.textContent = "Online";
    } else {
      el.className = "status-pill offline";
      if (text) text.textContent = "Offline: local model only";
    }
  }

  window.addEventListener("online", paintStatus);
  window.addEventListener("offline", paintStatus);
  paintStatus();

  var tabs = Array.prototype.slice.call(document.querySelectorAll(".tab-btn"));
  function selectTab(button) {
    var mode = button.dataset.mode;
    tabs.forEach(function (other) {
      var active = other === button;
      other.classList.toggle("active", active);
      other.setAttribute("aria-selected", active ? "true" : "false");
    });
    document.querySelectorAll("#mainForm .input-group").forEach(function (group) {
      var active = group.id === mode + "-input";
      group.classList.toggle("active", active);
    });
    var field = document.querySelector("#" + mode + "-input [name]");
    if (field) field.focus();
  }

  tabs.forEach(function (button) {
    button.addEventListener("click", function () {
      selectTab(button);
    });
    button.addEventListener("keydown", function (event) {
      if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
      event.preventDefault();
      var index = tabs.indexOf(button);
      var next = tabs[(index + (event.key === "ArrowRight" ? 1 : tabs.length - 1)) % tabs.length];
      selectTab(next);
    });
  });

  var samples = document.getElementById("samples");
  if (samples) {
    document.querySelectorAll(".sample-chip").forEach(function (chip) {
      chip.addEventListener("click", function () {
        var key = chip.dataset.sample;
        var text = samples.dataset[key];
        if (!text) return;
        var textTab = document.querySelector('.tab-btn[data-mode="text"]');
        if (textTab) selectTab(textTab);
        var area = document.getElementById("news_text");
        if (area) {
          area.value = text;
          area.focus();
        }
      });
    });
  }

  var form = document.getElementById("mainForm");
  if (form) {
    form.addEventListener("submit", function () {
      var button = form.querySelector("button[type=submit]");
      if (!button || button.disabled) return;
      button.disabled = true;
      var label = button.querySelector(".btn-label");
      if (label) {
        label.classList.add("loading");
        label.textContent = "Analysing...";
      }
    });
  }

  document.querySelectorAll("[data-copy]").forEach(function (button) {
    button.addEventListener("click", function () {
      var value = button.getAttribute("data-copy") || "";
      var label = button.querySelector("span");
      function done(message) {
        if (!label) return;
        label.textContent = message;
        window.setTimeout(function () {
          label.textContent = "Copy";
        }, 1600);
      }
      if (navigator.clipboard && navigator.clipboard.writeText && value) {
        navigator.clipboard.writeText(value).then(
          function () {
            done("Copied");
          },
          function () {
            done("Failed");
          }
        );
      } else {
        done("Failed");
      }
    });
  });
})();
