// cvprism app: makes "Browse…" open the system folder window and fill the box without a reload.
// Without this script every Browse… link still works: it opens the in-page folder browser.
(function () {
  "use strict";
  var meta = document.querySelector('meta[name="csrf"]');
  var csrf = meta ? meta.getAttribute("content") : "";
  document.addEventListener("click", function (e) {
    var a = e.target.closest ? e.target.closest("a[data-browse]") : null;
    if (!a || !window.fetch) return;
    e.preventDefault();
    var input = document.getElementById(a.getAttribute("data-browse"));
    var label = a.textContent;
    a.textContent = "Opening…";
    a.setAttribute("aria-busy", "true");
    var body = new URLSearchParams();
    body.set("csrf", csrf);
    body.set("title", a.getAttribute("data-title") || "Choose a folder");
    body.set("start", input ? input.value : "");
    fetch("/pick", { method: "POST", body: body, credentials: "same-origin" })
      .then(function (r) { return r.json(); })
      .then(function (j) {
        if (j.path && input) {
          var cur = input.value.trim();
          input.value = a.hasAttribute("data-append") && cur && cur.indexOf(j.path) < 0
            ? cur.replace(/[,\s]+$/, "") + ", " + j.path : j.path;
          input.focus();
        } else if (j.fallback) {
          window.location.href = a.href;
        }
      })
      .catch(function () { window.location.href = a.href; })
      .then(function () { a.textContent = label; a.removeAttribute("aria-busy"); });
  });
})();
