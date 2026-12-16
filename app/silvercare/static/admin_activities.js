(function () {
  "use strict";
  const list = document.getElementById("sortable");
  if (!list) {
    return;
  }
  let dragged = null;

  function cardFrom(event) {
    const target = event.target.closest ? event.target.closest("[draggable='true']") : null;
    return target && list.contains(target) ? target : null;
  }

  list.addEventListener("dragstart", (event) => {
    const card = cardFrom(event);
    if (!card) {
      return;
    }
    dragged = card;
    card.classList.add("dragging");
    event.dataTransfer.effectAllowed = "move";
    event.dataTransfer.setData("text/plain", card.dataset.id);
  });

  list.addEventListener("dragend", () => {
    if (dragged) {
      dragged.classList.remove("dragging");
    }
    dragged = null;
  });

  list.addEventListener("dragover", (event) => {
    event.preventDefault();
    event.dataTransfer.dropEffect = "move";
    const card = cardFrom(event);
    if (!card || card === dragged) {
      return;
    }
    const rect = card.getBoundingClientRect();
    const before = event.clientY < rect.top + rect.height / 2;
    list.insertBefore(dragged, before ? card : card.nextSibling);
  });

  list.addEventListener("drop", (event) => {
    event.preventDefault();
    if (!dragged) {
      return;
    }
    const ids = Array.from(list.querySelectorAll("[draggable='true']")).map((card) => card.dataset.id);
    const body = new FormData();
    body.set("csrf_token", list.dataset.csrf);
    body.set("order", ids.join(","));
    fetch("/admin/activities/reorder", { method: "POST", body: body })
      .then(() => window.location.reload())
      .catch(() => window.location.reload());
  });
})();
