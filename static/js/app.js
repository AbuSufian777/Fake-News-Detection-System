/* Small shared script: connection badge, tab switch and submit feedback. */
(function () {
  "use strict";

  function paintStatus() {
    var el = document.getElementById("status");
    if (!el) return;
    if (navigator.onLine) {
      el.className = "status-pill online";
      el.innerHTML = '<i class="fas fa-bolt" aria-hidden="true"></i> Online';
    } else {
      el.className = "status-pill offline";
      el.innerHTML =
        '<i class="fas fa-circle-xmark" aria-hidden="true"></i> Offline: local model only';
    }
  }

  window.addEventListener("online", paintStatus);
  window.addEventListener("offline", paintStatus);
  paintStatus();

  var tabs = document.querySelectorAll(".tab-btn");
  tabs.forEach(function (button) {
    button.addEventListener("click", function () {
      var mode = button.dataset.mode;
      tabs.forEach(function (other) {
        other.classList.remove("active");
        other.setAttribute("aria-selected", "false");
      });
      button.classList.add("active");
      button.setAttribute("aria-selected", "true");

      document.querySelectorAll(".input-group").forEach(function (group) {
        group.classList.toggle("active", group.id === mode + "-input");
      });
      var field = document.querySelector("#" + mode + "-input [name]");
      if (field) field.focus();
    });
  });

  var form = document.getElementById("mainForm");
  if (form) {
    form.addEventListener("submit", function () {
      var button = form.querySelector("button[type=submit]");
      if (!button) return;
      button.disabled = true;
      button.innerHTML =
        '<i class="fas fa-circle-notch fa-spin" aria-hidden="true"></i> Analysing...';
    });
  }
})();
