# AI-Recipe-Recommender

## Project Description

AI Recipe Recommender is a web-based application that suggests recipes based on the ingredients available to the user. The project aims to help users decide what to cook by providing personalized meal suggestions.

## Project Objectives

- Recommend recipes based on available ingredients.
- Help users reduce food waste.
- Provide simple and accessible cooking instructions.
- Explore the use of artificial intelligence in everyday life.

## Features

- Ingredient-based recipe recommendations.
- Recipe descriptions and preparation instructions.
- Estimated preparation and cooking times.
- A simple and user-friendly web interface.
- AI-powered recommendations.

## Technologies

- Python
- Flask
- HTML
- CSS
- Artificial Intelligence
- Git and GitHub

## Installation

1. Clone the repository:

   ```bash
   git clone https://github.com/Kayra-The-KayMira/AI-Recipe-Recommender.git
   ```

2. Navigate to the project directory:

   ```bash
   cd AI-Recipe-Recommender
   ```

3. Install the required packages:

   ```bash
   pip install -r requirements.txt
   ```

4. Start the application:

   ```bash
   python app.py
   ```

5. Open the local address displayed in the terminal in your web browser.

The project currently includes 20 sample recipes stored in `recipes.json`. The Open Recipe Corpus dataset will be integrated separately to expand the recipe collection.

## Usage

1. Open the web application.
2. Enter the ingredients available at home.
3. Submit the ingredients.
4. Review the recommended recipes and cooking instructions.
5. The interface also lets you filter results by cooking time, category and diet
(vegetarian or vegan). See [docs/user-guide.md](docs/user-guide.md) for
screenshots and a step-by-step guide.

## Project History

The project is developed incrementally using Git and GitHub. Commits document the development of the user interface, recipe recommendation logic, AI integration, testing, and documentation.

## Team Members

- Team Member 1: Ömer Kayra Dündar
- Team Member 2: Ayşenur Aktan
- Team Member 3: Berra Bayındır
- Team Member 4: Ceren Torun

## Future Improvements
 
- User accounts and favorite recipes.
- Improved AI-generated recipe suggestions.

## License

This project was developed for educational purposes.

## Recipe Dataset

The project initially includes a manually created dataset containing 20 sample recipes.

An additional open-source dataset, Open Recipe Corpus, has been selected to expand the recipe collection.

The English version of Open Recipe Corpus contains 1,561 recipes. Its data is provided in JSONL format and includes recipe names, summaries, ingredients, and cooking instructions.

The dataset is licensed under CC BY-SA 4.0. Appropriate source attribution and license requirements must be preserved when using and distributing the data.

The external dataset will be processed and converted into the project's recipe format before being integrated into the recommendation system.

The target is to expand the project dataset to approximately 1,000–1,500 recipes.

## Data Processing

The `data_processing.py` module is responsible for loading, validating, and cleaning recipe data.

It performs the following operations:

- Validates recipe information.
- Removes invalid recipes.
- Normalizes ingredient names.
- Removes unnecessary spaces.
- Removes duplicate ingredients.
