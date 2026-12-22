interface ApiMeal {
  [field: string]: string | null | undefined;
  idMeal: string;
  strMeal: string;
  strCategory: string | null;
  strArea: string | null;
  strMealThumb: string | null;
  strInstructions: string | null;
}

interface Meal {
  id: string;
  name: string;
  category: string;
  area: string;
  thumbnail: string;
  instructions: string;
  ingredients: string[];
}

interface MealsResponse {
  meals: ApiMeal[] | null;
}

function toMeal(raw: ApiMeal): Meal {
  const ingredients: string[] = [];

  for (let slot = 1; slot <= 20; slot += 1) {
    const ingredient = raw[`strIngredient${slot}`]?.trim() ?? "";
    const measure = raw[`strMeasure${slot}`]?.trim() ?? "";

    if (ingredient.length === 0) {
      continue;
    }

    ingredients.push(measure ? `${measure} ${ingredient}` : ingredient);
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

const sampleResponse: MealsResponse = {
  meals: [
    {
      idMeal: "900001",
      strMeal: "Garden Tomato Pasta",
      strCategory: "Vegetarian",
      strArea: "Italian",
      strMealThumb: "",
      strInstructions: "",
      strIngredient1: "garlic",
      strMeasure1: "3 cloves",
      strIngredient2: "tomato",
      strMeasure2: "2",
      strIngredient3: "pasta",
      strMeasure3: "200 g",
      strIngredient4: "  ",
      strMeasure4: "1 pinch",
      strIngredient5: "",
      strMeasure5: " ",
    },
  ],
};

const sampleMeal = sampleResponse.meals?.[0];
if (!sampleMeal) {
  throw new Error("The sample response contains no meals.");
}

const meal = toMeal(sampleMeal);
if (meal.ingredients.length !== 3) {
  throw new Error(
    `Expected exactly 3 ingredients, received ${meal.ingredients.length}.`,
  );
}

console.log(JSON.stringify(meal, null, 2));
console.log(`Ingredient count: ${meal.ingredients.length}`);