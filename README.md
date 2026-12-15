# AI-Recipe-Recommender

Project Description

AI Recipe Recommender is a web-based application that suggests recipes based on the ingredients available to the user. The project aims to help users decide what to cook by providing personalized meal suggestions.

Project Objectives

* Recommend recipes based on available ingredients.
* Help users reduce food waste.
* Provide simple and accessible cooking instructions.
* Explore the use of artificial intelligence in everyday life.

Features

* Ingredient-based recipe recommendations.
* Recipe descriptions and preparation instructions.
* Estimated preparation and cooking times.
* A simple and user-friendly web interface.
* AI- powered recommendations (planned or implemented depending on the development stage).

Technologies

* Python
* Flask
* HTML
* CSS
* Artificial Intelligence
* Git and GitHub

Installation

1. Clone the repository:

git clone  https://github.com/Kayra-The-KayMira/AI-Recipe-Recommender.git

2. Navigate to the project directory:
cd AI-Recipe-Recommender

3. Install the required packages:
pip install -r requirements.txt

4. Start the application:
python app.py

5. Open the local address displayed in the terminaş in your web browser.
The recipe dataset (`recipes.json`) is included in the project repository. No separate dataset download is required.

Usage

1. Open the web application.
2. Enter the ingredients available at home.
3. Submit the ingredients.
4. Review the recommended recipes and cooking instructions.

Project History

The project is developed incrementally using Git and GitHub.Commits documnet the development of the user interface, recipe recommendation logic, AI inretgration,testing and documentation.

Team Members

* Team Member 1: Ömer Kayra Dündar
* Team Member 2: Ayşenur Aktan
* Team Member 3: Berra Bayındır
* Team Member 4: Ceren Torun

Future Improvements
 
 * Dietary prefence filters.
 * Vegetarian and vegan recipe options.
 * User accounts and favorite recipes.
 * Improved AI-generated recipe suggestions.

 License

 This project was developed for educational purposes.

## Recipe Dataset

The project includes a manually created dataset containing 20 sample recipes.

The dataset is stored in `recipes.json` and includes:

* Recipe name
* Ingredients
* Preparation instructions
* Cooking time
* Category
* Number of servings

All recipe information is written in English.

## Data Processing

The `data_processing.py` module is responsible for loading, validating, and cleaning recipe data.

It performs the following operations:

* Validates recipe information.
* Removes invalid recipes.
* Normalizes ingredient names.
* Removes unnecessary spaces.
* Removes duplicate ingredients.
