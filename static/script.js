// Ingredients that are not suitable for each diet
const MEAT = ["chicken", "tuna", "beef", "meat", "fish"];
const ANIMAL_PRODUCTS = [
    "egg", "cheese", "feta cheese", "milk", "butter",
    "cream", "mayonnaise", "honey"
];

const cards = document.querySelectorAll(".recipe-card");
const timeFilter = document.getElementById("time-filter");
const categoryFilter = document.getElementById("category-filter");
const dietFilter = document.getElementById("diet-filter");
const noResults = document.getElementById("no-filter-results");

// Check whether a recipe card is suitable for the selected diet
function matchesDiet(card, diet) {
    if (diet === "") {
        return true;
    }

    const ingredients = card.dataset.ingredients.split("|");
    const forbidden = diet === "vegan" ? MEAT.concat(ANIMAL_PRODUCTS) : MEAT;

    return !ingredients.some((ingredient) => forbidden.includes(ingredient));
}

// Show only the cards that match all selected filters
function applyFilters() {
    const maxTime = Number(timeFilter.value);
    const category = categoryFilter.value;
    const diet = dietFilter.value;
    let visibleCount = 0;

    cards.forEach((card) => {
        const timeOk = !maxTime || Number(card.dataset.time) <= maxTime;
        const categoryOk = !category || card.dataset.category === category;
        const visible = timeOk && categoryOk && matchesDiet(card, diet);

        card.hidden = !visible;

        if (visible) {
            visibleCount += 1;
        }
    });

    noResults.hidden = visibleCount > 0;
}

// Fill the category list using the categories of the shown recipes
function setUpCategories() {
    const categories = new Set();

    cards.forEach((card) => {
        if (card.dataset.category) {
            categories.add(card.dataset.category);
        }
    });

    if (categories.size === 0) {
        return;
    }

    [...categories].sort().forEach((category) => {
        categoryFilter.add(new Option(category, category));
    });

    document.getElementById("category-group").hidden = false;
}

// The filters exist only when there are search results
if (cards.length > 0) {
    setUpCategories();
    [timeFilter, categoryFilter, dietFilter].forEach((filter) => {
        filter.addEventListener("change", applyFilters);
    });
    applyFilters();
}