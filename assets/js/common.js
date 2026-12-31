document.addEventListener("DOMContentLoaded", function () {
  document.querySelectorAll(".publication-toggle").forEach(function (button) {
    button.addEventListener("click", function () {
      const panel = document.getElementById(button.getAttribute("aria-controls"));
      if (!panel) return;
      const expanded = button.getAttribute("aria-expanded") !== "true";
      button.setAttribute("aria-expanded", String(expanded));
      panel.hidden = !expanded;
    });
  });
  document.querySelectorAll("button.more-authors").forEach(function (button) {
    button.addEventListener("click", function () {
      const expanded = button.getAttribute("aria-expanded") !== "true";
      button.setAttribute("aria-expanded", String(expanded));
      button.textContent = expanded ? button.dataset.expanded : button.dataset.collapsed;
    });
  });
  document.querySelectorAll("a.waves-effect, a.waves-light").forEach(function (link) {
    link.classList.remove("waves-effect", "waves-light");
  });
});
