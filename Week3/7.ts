import {
  connectResultActions,
  renderMeals,
  setStatus,
  showError,
  showLoading,
  type Meal,
} from "./6.js";

const MEAL_API = "https://www.themealdb.com/api/json/v1/1";
const MENU_API = "http://127.0.0.1:8000/menu";

interface ApiMeal {
  [field: string]: string | null | undefined;
  idMeal: string;
  strMeal: string;
  strCategory: string | null;
  strArea: string | null;
  strMealThumb: string | null;
  strInstructions: string | null;
}

interface MealsResponse {
  meals: ApiMeal[] | null;
}

interface FilterMeal {
  idMeal: string;
  strMeal: string;
  strMealThumb: string | null;
}

interface SavedMeal {
  meal_id: string;
  name: string;
  category: string;
  area: string;
  thumbnail: string;
  ingredients: string[];
}

function getElement<T extends HTMLElement>(selector: string): T {
  const element = document.querySelector<T>(selector);
  if (!element) {
    throw new Error(`Required page element not found: ${selector}`);
  }
  return element;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isNullableString(value: unknown): value is string | null {
  return value === null || typeof value === "string";
}

function isApiMeal(value: unknown): value is ApiMeal {
  if (
    !isRecord(value) ||
    typeof value.idMeal !== "string" ||
    typeof value.strMeal !== "string" ||
    !isNullableString(value.strCategory) ||
    !isNullableString(value.strArea) ||
    !isNullableString(value.strMealThumb) ||
    !isNullableString(value.strInstructions)
  ) {
    return false;
  }

  for (let slot = 1; slot <= 20; slot += 1) {
    if (
      !isNullableString(value[`strIngredient${slot}`]) ||
      !isNullableString(value[`strMeasure${slot}`])
    ) {
      return false;
    }
  }
  return true;
}

function isMealsResponse(value: unknown): value is MealsResponse {
  return (
    isRecord(value) &&
    "meals" in value &&
    (value.meals === null ||
      (Array.isArray(value.meals) && value.meals.every(isApiMeal)))
  );
}

function isFilterMeal(value: unknown): value is FilterMeal {
  return (
    isRecord(value) &&
    typeof value.idMeal === "string" &&
    typeof value.strMeal === "string" &&
    isNullableString(value.strMealThumb)
  );
}

function isSavedMeal(value: unknown): value is SavedMeal {
  return (
    isRecord(value) &&
    typeof value.meal_id === "string" &&
    typeof value.name === "string" &&
    typeof value.category === "string" &&
    typeof value.area === "string" &&
    typeof value.thumbnail === "string" &&
    Array.isArray(value.ingredients) &&
    value.ingredients.every(
      (ingredient: unknown) => typeof ingredient === "string",
    )
  );
}

function toMeal(raw: ApiMeal): Meal {
  const ingredients: string[] = [];
  for (let slot = 1; slot <= 20; slot += 1) {
    const ingredient = raw[`strIngredient${slot}`]?.trim() ?? "";
    const measure = raw[`strMeasure${slot}`]?.trim() ?? "";
    if (ingredient.length > 0) {
      ingredients.push(measure ? `${measure} ${ingredient}` : ingredient);
    }
  }

  return {
    id: raw.idMeal,
    name: raw.strMeal.trim(),
    category: raw.strCategory?.trim() ?? "",
    area: raw.strArea?.trim() ?? "",
    thumbnail: raw.strMealThumb?.trim() ?? "",
    instructions: raw.strInstructions?.trim() ?? "",
    ingredients,
  };
}

async function fetchJson(url: string): Promise<unknown> {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`Request failed with HTTP ${response.status}.`);
  }
  return response.json();
}

export async function searchMeals(term: string): Promise<Meal[]> {
  const payload = await fetchJson(
    `${MEAL_API}/search.php?s=${encodeURIComponent(term)}`,
  );
  if (!isMealsResponse(payload)) {
    throw new Error("The recipe service returned an unexpected search response.");
  }
  return payload.meals?.map(toMeal) ?? [];
}

function fromFilterMeal(raw: FilterMeal, category: string): Meal {
  return {
    id: raw.idMeal,
    name: raw.strMeal,
    category,
    area: "",
    thumbnail: raw.strMealThumb ?? "",
    instructions: "",
    ingredients: [],
  };
}

export async function mealsByCategory(category: string): Promise<Meal[]> {
  const payload = await fetchJson(
    `${MEAL_API}/filter.php?c=${encodeURIComponent(category)}`,
  );
  if (
    !isRecord(payload) ||
    !("meals" in payload) ||
    (payload.meals !== null &&
      (!Array.isArray(payload.meals) || !payload.meals.every(isFilterMeal)))
  ) {
    throw new Error("The recipe service returned an unexpected category response.");
  }
  return payload.meals?.map((meal) => fromFilterMeal(meal, category)) ?? [];
}

async function loadCategories(): Promise<void> {
  const categorySelect = getElement<HTMLSelectElement>("#category-select");
  try {
    const payload = await fetchJson(`${MEAL_API}/list.php?c=list`);
    if (
      !isRecord(payload) ||
      !Array.isArray(payload.meals) ||
      !payload.meals.every(
        (category: unknown) =>
          isRecord(category) && typeof category.strCategory === "string",
      )
    ) {
      throw new Error("The recipe service returned an unexpected category list.");
    }

    const allCategories = document.createElement("option");
    allCategories.value = "";
    allCategories.textContent = "All categories";
    categorySelect.replaceChildren(allCategories);
    for (const category of payload.meals) {
      if (isRecord(category) && typeof category.strCategory === "string") {
        const option = document.createElement("option");
        option.value = category.strCategory;
        option.textContent = category.strCategory;
        categorySelect.append(option);
      }
    }
  } catch (error) {
    const unavailable = document.createElement("option");
    unavailable.value = "";
    unavailable.textContent = "Categories unavailable";
    categorySelect.replaceChildren(unavailable);
    setStatus(`Could not load categories: ${errorMessage(error)}`, "error");
  } finally {
    categorySelect.disabled = false;
  }
}

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "An unexpected error occurred.";
}

let savedMeals: SavedMeal[] = [];

function setMenuStatus(message: string, state: "info" | "error" = "info"): void {
  const status = getElement<HTMLParagraphElement>("#menu-status");
  status.textContent = message;
  status.dataset.state = state;
}

function renderSavedMenu(): void {
  const menuList = getElement<HTMLUListElement>("#menu-list");
  const menuCount = getElement<HTMLSpanElement>("#menu-count");
  menuList.replaceChildren();
  menuCount.textContent = String(savedMeals.length);
  menuCount.setAttribute("aria-label", `${savedMeals.length} saved dishes`);

  if (savedMeals.length === 0) {
    const emptyMessage = document.createElement("li");
    emptyMessage.textContent = "No dishes saved yet.";
    menuList.append(emptyMessage);
    return;
  }

  for (const meal of savedMeals) {
    const item = document.createElement("li");
    item.className = "saved-dish";
    const name = document.createElement("strong");
    name.textContent = meal.name;
    const metadata = document.createElement("span");
    metadata.textContent =
      [meal.category, meal.area].filter(Boolean).join(" · ") || "Recipe saved";
    item.append(name, metadata);
    menuList.append(item);
  }
}

async function loadSavedMenu(): Promise<void> {
  try {
    const payload = await fetchJson(MENU_API);
    if (!Array.isArray(payload) || !payload.every(isSavedMeal)) {
      throw new Error("The menu server returned an unexpected response.");
    }
    savedMeals = payload;
    renderSavedMenu();
    setMenuStatus(
      savedMeals.length === 0
        ? "Your saved dishes will appear here."
        : `${savedMeals.length} saved dish${savedMeals.length === 1 ? "" : "es"}.`,
    );
  } catch (error) {
    setMenuStatus(`Could not load your menu: ${errorMessage(error)}`, "error");
  }
}

export async function saveToMenu(meal: Meal): Promise<void> {
  const payload: SavedMeal = {
    meal_id: meal.id,
    name: meal.name,
    category: meal.category,
    area: meal.area,
    thumbnail: meal.thumbnail,
    ingredients: meal.ingredients,
  };

  try {
    const response = await fetch(MENU_API, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    if (response.status === 409) {
      setMenuStatus(`${meal.name} is already on your menu.`);
      return;
    }
    if (response.status !== 201) {
      throw new Error(`The menu server returned HTTP ${response.status}.`);
    }

    const saved: unknown = await response.json();
    if (!isSavedMeal(saved)) {
      throw new Error("The menu server returned an unexpected saved dish.");
    }
    savedMeals = [
      saved,
      ...savedMeals.filter((item) => item.meal_id !== saved.meal_id),
    ];
    renderSavedMenu();
    setMenuStatus(`${meal.name} was saved to your menu.`);
  } catch (error) {
    if (error instanceof TypeError) {
      setMenuStatus(
        "The menu server is not reachable. Start the FastAPI backend and try again.",
        "error",
      );
      return;
    }
    setMenuStatus(`Could not save this dish: ${errorMessage(error)}`, "error");
  }
}

async function handleSearch(): Promise<void> {
  const searchInput = getElement<HTMLInputElement>("#search-input");
  const categorySelect = getElement<HTMLSelectElement>("#category-select");
  const term = searchInput.value.trim();
  if (term.length === 0) {
    setStatus("Enter a dish name to search, or choose a category.");
    return;
  }

  categorySelect.value = "";
  showLoading();
  try {
    renderMeals(await searchMeals(term));
  } catch (error) {
    showError(error);
  }
}

async function handleCategorySearch(category: string): Promise<void> {
  showLoading();
  try {
    renderMeals(await mealsByCategory(category));
  } catch (error) {
    showError(error);
  }
}

getElement<HTMLFormElement>("#search-form").addEventListener(
  "submit",
  (event) => {
    event.preventDefault();
    void handleSearch();
  },
);

getElement<HTMLSelectElement>("#category-select").addEventListener(
  "change",
  (event) => {
    const category = (event.currentTarget as HTMLSelectElement).value;
    if (category.length > 0) {
      getElement<HTMLInputElement>("#search-input").value = "";
      void handleCategorySearch(category);
    }
  },
);

connectResultActions((meal) => void saveToMenu(meal));
void loadCategories();
void loadSavedMenu();