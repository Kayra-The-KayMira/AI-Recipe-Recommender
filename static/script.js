// The page talks to the backend through the JSON API (docs/api_contract.md)
const form = document.querySelector(".search-form");
const input = form.elements.ingredients;
const timeFilter = document.getElementById("time-filter");
const categoryFilter = document.getElementById("category-filter");
const dietFilter = document.getElementById("diet-filter");
const steps = document.getElementById("steps");
const results = document.getElementById("results");
const statusBox = document.getElementById("status");
const grid = document.getElementById("recipe-grid");

let latestSearch = 0; // ignores slow answers of older searches

// English messages for the error codes of the API (docs/api_contract.md)
const ERROR_MESSAGES = {
    invalid_json: "The request could not be read. Please try again.",
    missing_ingredients: "Enter at least one ingredient.",
    empty_ingredients: "Enter at least one ingredient.",
    invalid_ingredients: "Ingredients must be words separated by commas.",
    too_many_ingredients: "Please enter 50 ingredients or fewer.",
    invalid_max_cooking_time: "Choose a valid cooking time.",
    invalid_category: "That category does not exist.",
    invalid_vegetarian: "The diet filter is not valid.",
    invalid_vegan: "The diet filter is not valid.",
    not_found: "That page does not exist.",
    method_not_allowed: "That action is not allowed.",
    recommendation_failed: "We could not find recipes right now. Please try again.",
    data_unavailable: "The recipe list is unavailable right now. Please try again later.",
};

// Escape text before putting it into HTML
function esc(value) {
    const div = document.createElement("div");
    div.textContent = value ?? "";
    return div.innerHTML;
}

// Call the API and turn error answers into JS errors
async function api(path, options) {
    let response;
    try {
        response = await fetch(path, options);
    } catch {
        throw new Error("Cannot reach the server. Please try again.");
    }

    let data = {};
    try {
        data = await response.json();
    } catch {
        // answer was not JSON
    }

    if (!response.ok) {
        throw new Error(ERROR_MESSAGES[data.error?.code] || "Something went wrong. Please try again.");
    }
    return data;
}

function setStatus(message, isError = false) {
    statusBox.textContent = message;
    statusBox.classList.toggle("error", isError);
}

// Photo file name from the recipe name: "Greek Salad" -> greek-salad.jpg
function photoSlug(name) {
    return String(name).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
}

function cardHtml(recipe, index) {
    const percent = Math.max(0, Math.min(100, Number(recipe.match_percentage) || 0));
    const have = (recipe.matching_ingredients || []).map(esc).join(", ");
    const missing = (recipe.missing_ingredients || []).map(esc).join(", ");
    const category = recipe.category ? `<span>${esc(recipe.category)}</span>` : "";
    const servings = recipe.servings ? `<span>Serves ${esc(recipe.servings)}</span>` : "";

    return `
        <article class="dish${index === 0 ? " dish-top" : ""}">
            <img class="dish-photo" src="/static/images/recipes/${photoSlug(recipe.name)}.jpg" alt="" loading="lazy">
            <div class="dish-body">
            ${index === 0 ? '<p class="top-pick">Top pick</p>' : ""}
            <h3 class="dish-line">
                <span class="dish-name">${esc(recipe.name)}</span>
                <span class="dish-leader" aria-hidden="true"></span>
                <span class="dish-time">${esc(recipe.cooking_time)} min</span>
            </h3>
            <p class="dish-meta">${category}${servings}<span class="dish-match">${Math.round(percent)}% match</span></p>
            ${recipe.instructions ? `<p class="dish-desc">${esc(recipe.instructions)}</p>` : ""}
            ${have ? `<p class="dish-list"><strong>You have</strong> ${have}</p>` : ""}
            ${missing
                ? `<p class="dish-list dish-missing"><strong>Missing</strong> ${missing}</p>`
                : '<p class="dish-list dish-complete">You have everything this recipe needs.</p>'}
            </div>
        </article>`;
}

// Send the ingredients and the selected filters to the backend
async function search() {
    const ingredients = input.value.trim();
    if (!ingredients) {
        return;
    }

    const diet = dietFilter.value;
    const body = {
        ingredients,
        vegetarian: diet === "vegetarian",
        vegan: diet === "vegan",
    };
    if (timeFilter.value) {
        body.max_cooking_time = Number(timeFilter.value);
    }
    if (categoryFilter.value) {
        body.category = categoryFilter.value;
    }

    const searchId = ++latestSearch;
    steps.hidden = true;
    results.hidden = false;
    setStatus("Searching...");

    try {
        const data = await api("/api/recommend", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body),
        });
        if (searchId !== latestSearch) {
            return;
        }

        grid.innerHTML = data.recipes.map(cardHtml).join("");
        // A recipe without a photo file simply shows no picture
        grid.querySelectorAll(".dish-photo").forEach((photo) => {
            photo.addEventListener("error", () => photo.closest(".dish").classList.add("no-photo"));
        });
        setStatus(data.recipes.length ? "" : "No matching recipes found. Try different ingredients or filters.");
    } catch (error) {
        if (searchId !== latestSearch) {
            return;
        }
        grid.innerHTML = "";
        setStatus(error.message, true);
    }
}

// Fill the category list from the backend
async function loadCategories() {
    try {
        const data = await api("/api/categories");
        data.categories.forEach((category) => {
            categoryFilter.add(new Option(category, category));
        });
        document.getElementById("category-group").hidden = data.categories.length === 0;
    } catch {
        // without categories the rest of the page still works
    }
}

form.addEventListener("submit", (event) => {
    event.preventDefault();
    search();
});
[timeFilter, categoryFilter, dietFilter].forEach((filter) => {
    filter.addEventListener("change", search);
});

document.querySelectorAll("[data-example]").forEach((button) => {
    button.addEventListener("click", () => {
        input.value = button.dataset.example;
        search();
    });
});

loadCategories();