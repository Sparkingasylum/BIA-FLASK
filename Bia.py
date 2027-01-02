# This code imports the Flask library and some functions from it.
from flask import Flask,render_template, url_for, request, flash, redirect,session
from flask_wtf import CSRFProtect
from flask_wtf.csrf import generate_csrf
import os
from dotenv import load_dotenv #this code imports the load_dotenv function which must be installed via pip install python-dotenv. It is used to load environment variables from a .env file.
import requests #istall via pip install requests. This code imports the requests library, which is used to make HTTP requests to external APIs.
from werkzeug.security import generate_password_hash, check_password_hash
load_dotenv() # Reads your local .env file
REED_API_KEY = os.getenv("REED_API_KEY") # Gets API key from .env file


# Create a Flask application instance
app = Flask(__name__)
app.secret_key = 'your_secret_key'  # Required for CSRF protection
csrf = CSRFProtect(app)  # This automatically protects all POST routes
# Create the csrf_token global variable
@app.context_processor
def inject_csrf_token():
    return dict(csrf_token=generate_csrf())



# Global variable for site name: Used in templates to display the site name
siteName = "BIA Opportunities" 
# Set the site name in the app context
@app.context_processor
def inject_site_name():
    return dict(siteName=siteName)
# Temporary user storage
users = {}

# Demo admin account
admin_email = "admin@bia.com"
admin_password = generate_password_hash("Admin@123")

users[admin_email] = {
    "name": "Administrator",
    "email": admin_email,
    "password": admin_password,
    "role": "admin"
}

# LOGIN PAGE
# ==========================================
@app.route('/login/', methods=('GET', 'POST'))
def login():

    if request.method == 'POST':

        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        user = users.get(email)
        #Account not registered while login send them to register page
        if user is None:
            flash("No Account found with this email. Please register.", "error")
            return redirect(url_for('register'))
   
        user = users.get(email)

        if user and check_password_hash(user['password'], password):

            session['user_email'] = user['email']
            session['user_name'] = user['name']
            session['user_role'] = user['role']

            flash("Login successful! Welcome back.", "success")

            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))

            return redirect(url_for('index'))

        else:
            flash("Invalid email or password. Please try again.", "error")

    return render_template('login.html', title="Login")
    
   
# REGISTER PAGE
# ==========================================
@app.route('/register/', methods=('GET', 'POST'))
def register():

    if request.method == 'POST':

        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirmPassword', '')

        if not name or not email or not password:
            flash("Please complete all required fields.", "error")

        elif password != confirm_password:
            flash("Passwords do not match.", "error")

        elif len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")

        elif email in users:
            flash("This email is already registered. Please sign in.", "error")

        else:
            users[email] = {
                "name": name,
                "email": email,
                "password": generate_password_hash(password),
                "role": "user"
            }

            flash("Account created successfully! You can now sign in.", "success")
            return redirect(url_for('login'))

    return render_template('register.html', title="Register")

# ==========================================
# ADMIN DASHBOARD
# ==========================================
@app.route('/admin/dashboard')
def admin_dashboard():

    if 'user_email' not in session:
        flash("Please log in to access the dashboard.", "error")
        return redirect(url_for('login'))

    if session.get('user_role') != 'admin':
        flash("Access denied. Admin permission is required.", "error")
        return redirect(url_for('index'))

    return render_template('admin_dashboard.html')


# Home Page
@app.route('/')
def index():
    # This defines a variable 'studentName' that will be passed to the output HTML
    sitename = "BIA Opportunities"
    # Render HTML with the name in a H1 tag
    return render_template('index.html', greeting="Welcome", sitename=sitename)


# About Page
@app.route('/about')
def about():
    # Render HTML with the name in a H1 tag
    return render_template('about.html', title="About")
@app.route('/contact')
def contact():
    # Render HTML with the name in a H1 tag
    return render_template('contact.html', title="Contact")
@app.route('/logout/')
def logout():
#clear the session and redirect to the home page with a flash message
    session.clear()
    flash(category='info', message='You have been logged out.')
    return redirect(url_for('index'))


@app.route('/jobs')
def jobs():
    url = 'https://www.reed.co.uk/api/1.0/search'

    # Gets the keywords the user typed. Empty string '' if nothing is typed
    user_keywords = request.args.get('keyword', '').strip()

    # Gets the location the user typed. Empty string '' if nothing is typed
    user_location = request.args.get('location', '').strip()

    # Gets the distance from location selected by user. 10 if nothing is typed
    user_distance = request.args.get('distance','10', type=int)

    # Gets the role type selected by the user. Selects all if nothing is typed
    user_roles = request.args.get('role_type')

    if not user_roles:
        user_roles = ['graduate', 'placement', 'internship']

    role_filter = f"({' OR '.join(user_roles)})"

    # Combines the users keyword with our own default filter (placements, grad jobs and internships)
    if user_keywords:
        search = f'"{user_keywords}" {role_filter}' 
    else:
        search = role_filter # If they left search blank then this is the default filter

    # The parameters which the user defines that will go into their search
    parameters = {
        'keywords': search,
        'resultsToTake': 20,  # Makes sure only 20 results are taken from the API
    }

    # Reads current page of the URL. Default is page 1
    page = request.args.get('page', 1, type=int)
    if page < 1:
        page = 1

    search_args = request.args.to_dict(flat=False)
    search_args.pop('page',None)

    # API lets us skip job listings. This skips job listings according to the page we are on
    parameters['resultsToSkip'] = (page - 1) * 20 

    # If the location field is blank, no location will be in the parameters
    if user_location:
        parameters['locationName'] = user_location
        parameters['distanceFromLocation'] = user_distance

    response = requests.get(url, params=parameters, auth=(REED_API_KEY, ''))
    print("STATUS:", response.status_code)
    print("URL:", response.url)
    data = response.json()
    total_results = data.get('totalResults', 0)
    has_next = (page * 20) < total_results # Doesn't let user go to the next page if there are no more job listings
    job_list = data.get('results', []) 

    return render_template('jobs.html', title="Jobs", jobs=job_list, page=page, has_next=has_next, search_args=search_args)

# Run application
#=========================================================
# This code executes when the script is run directly.
if __name__ == '__main__':
    print("Starting Flask application...")
    print("Open Your Application in Your Browser: httzp://localhost:81")
    # The app will run on port 81, accessible from any local IP address
    app.run(host='0.0.0.0', port=81, debug=True)
