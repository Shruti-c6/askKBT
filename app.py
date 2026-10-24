from flask import Flask, render_template, request, jsonify
import json

app = Flask(__name__)

# Load college information for the chatbot
with open('college_info.json', 'r') as f:
    college_info = json.load(f)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/departments')
def departments():
    return render_template('departments.html')

@app.route('/chatbot', methods=['POST'])
def chatbot():
    user_message = request.json.get('message', '').lower()
    
    # Basic pattern matching for college information
    if 'college name' in user_message or 'institute name' in user_message:
        response = f"The full name of our college is {college_info['name']}, commonly known as {college_info['shortName']}."
    elif 'location' in user_message or 'address' in user_message or 'where is' in user_message:
        response = f"Our college is located at {college_info['location']}."
    elif 'contact' in user_message or 'email' in user_message or 'phone' in user_message:
        response = f"You can contact us at {college_info['contactEmail']} or call us at {college_info['contactPhone']}."
    elif 'course' in user_message or 'department' in user_message or 'branch' in user_message:
        response = f"We offer the following engineering branches: {', '.join(college_info['courses'])}."
    elif 'affiliated' in user_message or 'affiliation' in user_message or 'university' in user_message:
        response = f"We are an {college_info['status']} permanently affiliated to {college_info['affiliation']}."
    elif 'established' in user_message or 'founded' in user_message or 'started' in user_message:
        response = f"Our college was established in {college_info['establishedYear']}."
    elif 'hello' in user_message or 'hi' in user_message or 'hey' in user_message:
        response = f"Hello! How can I assist you with information about {college_info['shortName']}?"
    elif 'thank' in user_message:
        response = f"You're welcome! If you have any more questions about {college_info['shortName']}, feel free to ask."
    elif 'website' in user_message:
        response = f"You can visit our official website at {college_info['website']}"
    else:
        response = "I'm sorry, I don't have information about that. You can ask me about our college name, location, departments, contact details, affiliation, or history."
    
    return jsonify({'response': response})

if __name__ == '__main__':
    app.run(debug=True)
