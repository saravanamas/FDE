export interface Meal {
  id: string;
  name: string;
  category: string;
  area: string;
  thumbnail: string;
  ingredients: string[];
  instructions: string;
}

const mealsById = new Map<string, Meal>();

function getElement<T extends HTMLElement>(selector: string): T {
  const element = document.querySelector<T>(selector);
  if (!element) {
    throw new Error(`Required page element not found: ${selector}`);
  }
  return element;
}

export function setStatus(
  message: string,
  state: "info" | "error" = "info",
): void {
  const status = getElement<HTMLParagraphElement>("#status");
  status.textContent = message;
  status.dataset.state = state;
}

export function showLoading(): void {
  getElement<HTMLDivElement>("#results").replaceChildren();
  mealsById.clear();
  setStatus("Loading meals…");
}

export function showError(error: unknown): void {
  getElement<HTMLDivElement>("#results").replaceChildren();
  mealsById.clear();
  const message =
    error instanceof Error ? error.message : "An unexpected error occurred.";
  setStatus(`Could not load meals: ${message}`, "error");
}

function createActionButton(
  action: "save" | "details",
  mealId: string,
  label: string,
): HTMLButtonElement {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = label;
  button.dataset.action = action;
  button.dataset.mealId = mealId;
  return button;
}

function createMealCard(meal: Meal): HTMLElement {
  const card = document.createElement("article");
  card.className = "recipe-card";

  const image = document.createElement("img");
  image.className = "recipe-image";
  image.src = meal.thumbnail;
  image.alt = `Photo of ${meal.name}`;
  image.loading = "lazy";
  card.append(image);

  const content = document.createElement("div");
  content.className = "recipe-card-content";

  const title = document.createElement("h3");
  title.textContent = meal.name;
  content.append(title);

  const metadata = document.createElement("p");
  metadata.className = "recipe-meta";
  metadata.textContent =
    `${meal.category || "Category details unavailable"} · ` +
    `${meal.area || "Area details unavailable"}`;
  content.append(metadata);

  const actions = document.createElement("div");
  actions.className = "recipe-actions";
  actions.append(
    createActionButton("save", meal.id, "Save"),
    createActionButton("details", meal.id, "Details"),
  );
  content.append(actions);
  card.append(content);
  return card;
}

export function renderMeals(meals: Meal[]): void {
  const results = getElement<HTMLDivElement>("#results");
  results.replaceChildren();
  mealsById.clear();

  if (meals.length === 0) {
    setStatus("No meals found.");
    return;
  }

  const cards = document.createDocumentFragment();
  for (const meal of meals) {
    mealsById.set(meal.id, meal);
    cards.append(createMealCard(meal));
  }
  results.append(cards);
  setStatus(`Showing ${meals.length} meal${meals.length === 1 ? "" : "s"}.`);
}

export function showMealDetails(meal: Meal): void {
  const dialog = getElement<HTMLDialogElement>("#details-dialog");
  getElement<HTMLHeadingElement>("#details-title").textContent = meal.name;

  const ingredientsList = getElement<HTMLUListElement>("#details-ingredients");
  ingredientsList.replaceChildren();
  const ingredients =
    meal.ingredients.length > 0 ? meal.ingredients : ["Ingredients unavailable."];
  for (const ingredient of ingredients) {
    const item = document.createElement("li");
    item.textContent = ingredient;
    ingredientsList.append(item);
  }

  getElement<HTMLParagraphElement>("#details-instructions").textContent =
    meal.instructions || "Instructions unavailable.";

  if (!dialog.open) {
    dialog.showModal();
  }
}

export function connectResultActions(
  saveMeal: (meal: Meal) => void,
): void {
  const results = getElement<HTMLDivElement>("#results");
  results.addEventListener("click", (event) => {
    if (!(event.target instanceof Element)) {
      return;
    }

    const button = event.target.closest<HTMLButtonElement>(
      "button[data-action][data-meal-id]",
    );
    if (!button || !results.contains(button)) {
      return;
    }

    const mealId = button.dataset.mealId;
    const meal = mealId ? mealsById.get(mealId) : undefined;
    if (!meal) {
      return;
    }

    if (button.dataset.action === "save") {
      saveMeal(meal);
    } else if (button.dataset.action === "details") {
      showMealDetails(meal);
    }
  });

  const closeButton = getElement<HTMLButtonElement>("#details-close");
  const dialog = getElement<HTMLDialogElement>("#details-dialog");
  closeButton.addEventListener("click", () => dialog.close());
}