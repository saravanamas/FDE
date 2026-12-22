# Answers

1. TheMealDB returns `{"meals": null}` when a search has no matches, so the response needs to become an empty array before rendering. Without that check, mapping the response would fail instead of showing “No meals found.”

2. `ApiMeal` describes the raw TheMealDB response, including its numbered ingredient and measure fields. `Meal` is the normalized shape used by the page, so keeping both lets the rest of the UI avoid depending on the API’s field names.

3. The page and FastAPI run on different origins because they use different ports, so the browser requires CORS permission for frontend requests. The backend sets that permission with `CORSMiddleware` near the top of `main.py`, including the frontend origin in `allow_origins`.

4. Event delegation uses one click listener on the results container and checks the clicked button’s `data-action` and `data-meal-id`. This avoids attaching a separate listener to every card, including cards rendered later.

5. Category results use blank strings and an empty ingredient list for details that `filter.php` does not return. That keeps category browsing to one request, but full ingredients and instructions are unavailable unless the dish is searched by name.

6. The sample response includes whitespace-only ingredient slots, which would become blank entries if checked without trimming. `toMeal` trims each ingredient and skips empty results, and the sample check confirms that only the three real ingredients remain.
