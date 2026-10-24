
# KBTCOE College Website

A Flask-based website for Maratha Vidya Prasarak Samaj's Karmaveer Adv. Baburao Ganpatrao Thakare College of Engineering.

## Features

- Responsive design using Bootstrap 5
- Interactive chatbot for college information
- Pages for Home, About, Departments, and Contact
- Contact form
- Location map integration

## Installation

1. Clone this repository:
```
git clone <repository-url>
```

2. Create a virtual environment:
```
python -m venv venv
```

3. Activate the virtual environment:
- On Windows:
```
venv\Scripts\activate
```
- On MacOS/Linux:
```
source venv/bin/activate
```

4. Install dependencies:
```
pip install flask
```

5. Run the application:
```
python app.py
```

6. Visit `http://127.0.0.1:5000` in your browser

## Project Structure

- `app.py` - Main Flask application
- `college_info.json` - College information for the chatbot
- `templates/` - HTML templates
- `static/` - Static files (CSS, JS, images)
  - `css/` - Stylesheets
  - `js/` - JavaScript files
  - `images/` - Image files

## Customizing the Website

To personalize the website:

1. Add your college photos to the `static/images/` directory
2. Update college information in `college_info.json`
3. Modify the HTML templates in the `templates/` directory

## Chatbot Functionality

The chatbot can answer questions about:
- College name and location
- Courses and departments
- Contact information
- Affiliation and status
- Establishment year