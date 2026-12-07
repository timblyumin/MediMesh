(function () {
  "use strict";

  var KEY = "medimesh-theme";
  var ORDER = ["auto", "light", "dark"];
  var LABELS = { auto: "Auto", light: "Light", dark: "Dark" };

  function stored() {
    try {
      var value = localStorage.getItem(KEY);
      return ORDER.indexOf(value) === -1 ? "auto" : value;
    } catch (err) {
      return "auto";
    }
  }

  function save(mode) {
    try {
      localStorage.setItem(KEY, mode);
    } catch (err) {
      return;
    }
  }

  function apply(mode) {
    if (mode === "auto") {
      document.documentElement.removeAttribute("data-theme");
    } else {
      document.documentElement.setAttribute("data-theme", mode);
    }
  }

  function build() {
    var host = document.querySelector(".masthead");
    if (!host) return;

    var mode = stored();
    apply(mode);

    var button = document.createElement("button");
    button.type = "button";
    button.className = "theme-toggle";
    button.textContent = LABELS[mode];
    button.setAttribute("aria-label", "Colour theme: " + LABELS[mode] + ". Click to change.");

    button.addEventListener("click", function () {
      mode = ORDER[(ORDER.indexOf(mode) + 1) % ORDER.length];
      apply(mode);
      save(mode);
      button.textContent = LABELS[mode];
      button.setAttribute("aria-label", "Colour theme: " + LABELS[mode] + ". Click to change.");
    });

    var stamp = host.querySelector(".stamp");
    if (stamp) {
      host.insertBefore(button, stamp);
    } else {
      host.appendChild(button);
    }
  }

  apply(stored());

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", build);
  } else {
    build();
  }
})(); 