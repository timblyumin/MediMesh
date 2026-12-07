(function () {
  "use strict";

  var WARN_HOURS = 2;
  var STALE_HOURS = 6;

  function hoursSince(iso) {
    var then = new Date(iso).getTime();
    if (!isFinite(then)) return null;
    return (Date.now() - then) / 3600000;
  }

  function wording(hours) {
    if (hours < 1) return Math.max(1, Math.round(hours * 60)) + " minutes old";
    if (hours < 48) return Math.round(hours) + " hours old";
    return Math.round(hours / 24) + " days old";
  }

  function show(hours) {
    var level = hours >= STALE_HOURS ? "critical" : "warning";
    var band = document.createElement("p");
    band.className = "freshness";
    band.setAttribute("data-level", level);
    band.setAttribute("role", "status");
    band.textContent = "These numbers are " + wording(hours) +
      ". Run the export script again before acting on them.";

    var anchor = document.getElementById("state");
    if (anchor && anchor.parentNode) {
      anchor.parentNode.insertBefore(band, anchor);
    }
  }

  document.addEventListener("medimesh:data", function (event) {
    var existing = document.querySelector(".freshness");
    if (existing) existing.remove();

    var data = event.detail;
    if (!data || !data.generated_at) return;

    var hours = hoursSince(data.generated_at);
    if (hours === null || hours < WARN_HOURS) return;
    show(hours);
  });
})();