"use strict";

const searchInput = document.querySelector("[data-filter-input]");
if (searchInput) {
  const cards = Array.from(document.querySelectorAll("[data-filter-item]"));
  const emptyMessage = document.querySelector("[data-filter-empty]");
  if (emptyMessage) emptyMessage.setAttribute("role", "status");
  searchInput.addEventListener("input", () => {
    const query = searchInput.value.trim().toLocaleLowerCase("ru");
    let matches = 0;
    cards.forEach((card) => {
      const found = card.textContent.toLocaleLowerCase("ru").includes(query);
      card.hidden = !found;
      if (found) matches += 1;
    });
    if (emptyMessage) emptyMessage.hidden = matches !== 0;
  });
}
