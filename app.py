from flask import Flask, render_template, request, jsonify, redirect, url_for, send_file
import json
import os
import csv
from datetime import datetime
import uuid
import threading
import webbrowser
import time
import re
import unicodedata
import socket
from contextlib import closing

app = Flask(__name__)
app.secret_key = 'secret-key'

# Ensure directories exist
os.makedirs('forms', exist_ok=True)
os.makedirs('submissions', exist_ok=True)

FORMS_FILE = 'forms/form_templates.json'
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SUBMISSIONS_DIR = os.path.join(BASE_DIR, 'submissions')

def get_local_ip():
    """Get the local IP address of the machine"""
    try:
        # Method 1: Connect to a remote address to determine local IP
        with closing(socket.socket(socket.AF_INET, socket.SOCK_DGRAM)) as s:
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            return local_ip
    except:
        try:
            # Method 2: Get hostname IP
            hostname = socket.gethostname()
            local_ip = socket.gethostbyname(hostname)
            return local_ip
        except:
            return "localhost"

def slugify(text):
    """Convert text to a URL-safe slug"""
    if not text:
        return ""
    
    # Normalize unicode characters
    text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('ascii')
    
    # Convert to lowercase and replace non-alphanumeric characters with hyphens
    text = re.sub(r'[^\w\s-]', '', text.lower())
    
    # Replace spaces and multiple hyphens with single hyphens
    text = re.sub(r'[-\s]+', '-', text).strip('-')
    
    return text

def generate_unique_slug(title, existing_forms):
    """Generate a unique slug for the form"""
    base_slug = slugify(title)
    if not base_slug:
        base_slug = "form"
    
    # Check if slug already exists
    slug = base_slug
    counter = 1
    for form in existing_forms.values():
        if form.get('slug') == slug:
            slug = f"{base_slug}-{counter}"
            counter += 1
    
    return slug

def load_forms():
    """Load form templates from JSON file with proper error handling"""
    try:
        if os.path.exists(FORMS_FILE):
            with open(FORMS_FILE, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                if not content:  # File is empty
                    return {}
                return json.loads(content)
        else:
            # Create the file with empty JSON object
            with open(FORMS_FILE, 'w', encoding='utf-8') as f:
                json.dump({}, f, indent=2)
            return {}
    except json.JSONDecodeError as e:
        print(f"Error reading JSON file: {e}")
        # Backup corrupted file and create new one
        if os.path.exists(FORMS_FILE):
            backup_name = f"{FORMS_FILE}.backup_{int(time.time())}"
            os.rename(FORMS_FILE, backup_name)
            print(f"Backed up corrupted file to: {backup_name}")
        
        # Create new empty file
        with open(FORMS_FILE, 'w', encoding='utf-8') as f:
            json.dump({}, f, indent=2)
        return {}
    except Exception as e:
        print(f"Unexpected error loading forms: {e}")
        return {}

def save_forms(forms):
    """Save form templates to JSON file"""
    try:
        with open(FORMS_FILE, 'w', encoding='utf-8') as f:
            json.dump(forms, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"Error saving forms: {e}")
        return False

def save_submission(form_id, data):
    """Save form submission to CSV"""
    forms = load_forms()
    form = forms.get(form_id)
    if not form:
        return False
    
    # Create CSV filename
    csv_file = f'submissions/{form_id}_submissions.csv'
    
    # Get field names from form structure
    field_names = ['timestamp', 'submission_id']
    for field in form.get('fields', []):
        field_name = field.get('name', '')
        if field_name:  # Only add non-empty field names
            field_names.append(field_name)
    
    # Write header if file doesn't exist
    file_exists = os.path.exists(csv_file)
    
    try:
        with open(csv_file, 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=field_names)
            
            if not file_exists:
                writer.writeheader()
            
            # Prepare row data
            row_data = {
                'timestamp': datetime.now().isoformat(),
                'submission_id': str(uuid.uuid4())
            }
            
            # Add form data
            for field in form.get('fields', []):
                field_name = field.get('name', '')
                if field_name:  # Only process fields with names
                    row_data[field_name] = data.get(field_name, '')
            
            writer.writerow(row_data)
        
        return True
    except Exception as e:
        print(f"Error saving submission: {e}")
        return False

def initialize_sample_form():
    """Create a sample form if no forms exist"""
    forms = load_forms()
    if not forms:
        sample_form_id = str(uuid.uuid4())
        sample_title = "Sample Contact Form"
        forms[sample_form_id] = {
            'id': sample_form_id,
            'title': sample_title,
            'slug': generate_unique_slug(sample_title, forms),
            'description': 'This is a sample form created automatically. You can edit or delete it.',
            'fields': [
                {
                    'id': 'field_1',
                    'type': 'text',
                    'label': 'Full Name',
                    'name': 'full_name',
                    'required': True
                },
                {
                    'id': 'field_2',
                    'type': 'email',
                    'label': 'Email Address',
                    'name': 'email',
                    'required': True
                },
                {
                    'id': 'field_3',
                    'type': 'textarea',
                    'label': 'Message',
                    'name': 'message',
                    'required': False
                },
                {
                    'id': 'field_4',
                    'type': 'select',
                    'label': 'Department',
                    'name': 'department',
                    'required': True,
                    'options': ['Sales', 'Support', 'Technical', 'Other']
                }
            ],
            'created_at': datetime.now().isoformat()
        }
        save_forms(forms)
        print("Created sample form")

def get_form_by_slug(slug):
    """Find form by slug"""
    forms = load_forms()
    for form in forms.values():
        if form.get('slug') == slug:
            return form
    return None

def get_form_by_id_or_slug(identifier):
    """Get form by ID or slug"""
    forms = load_forms()
    
    # First try by ID
    if identifier in forms:
        return forms[identifier]
    
    # Then try by slug
    for form in forms.values():
        if form.get('slug') == identifier:
            return form
    
    return None

# Initialize LOCAL_IP after function definitions
LOCAL_IP = get_local_ip()

@app.context_processor
def inject_ip_address():
    """Make local IP address available in all templates"""
    return {
        'local_ip': LOCAL_IP,
        'is_localhost': LOCAL_IP in ['localhost', '127.0.0.1']
    }

@app.route('/')
def index():
    """Home page - list all forms"""
    try:
        forms = load_forms()
        return render_template('index.html', forms=forms)
    except Exception as e:
        print(f"Error in index route: {e}")
        return render_template('error.html', error=str(e)), 500

@app.route('/builder')
def builder():
    """Form builder page"""
    return render_template('builder.html')

@app.route('/builder/save', methods=['POST'])
def save_form():
    """Save form structure from formbuilder"""
    try:
        form_data = request.get_json()
        
        if not form_data:
            return jsonify({'error': 'No data received'}), 400
        
        forms = load_forms()
        form_id = form_data.get('formId', str(uuid.uuid4()))
        
        # Validate required fields
        if not form_data.get('title'):
            return jsonify({'error': 'Form title is required'}), 400
        
        # Generate slug from title
        title = form_data.get('title', 'Untitled Form')
        slug = generate_unique_slug(title, forms)
        
        forms[form_id] = {
            'id': form_id,
            'title': title,
            'slug': slug,
            'description': form_data.get('description', ''),
            'fields': form_data.get('fields', []),
            'created_at': datetime.now().isoformat()
        }
        
        if save_forms(forms):
            return jsonify({
                'success': True, 
                'formId': form_id,
                'slug': slug,
                'url': f"/form/{slug}"
            })
        else:
            return jsonify({'error': 'Failed to save form'}), 500
            
    except Exception as e:
        print(f"Error saving form: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/form/<identifier>')
def show_form(identifier):
    """Display form for filling - accepts both ID and slug"""
    form = get_form_by_id_or_slug(identifier)
    
    if not form:
        return render_template('error.html', error="Form not found"), 404
    
    # If accessed by ID, redirect to slug URL for better UX
    if identifier == form['id']:
        return redirect(url_for('show_form', identifier=form['slug']))
    
    return render_template('fill_form.html', form=form)

@app.route('/form/<identifier>/submit', methods=['POST'])
def submit_form(identifier):
    """Handle form submission - accepts both ID and slug"""
    form = get_form_by_id_or_slug(identifier)
    
    if not form:
        return render_template('error.html', error="Form not found"), 404
    
    # Save submission using the actual form ID
    success = save_submission(form['id'], request.form)
    
    if success:
        return render_template('success.html', form_title=form.get('title', ''))
    else:
        return render_template('error.html', error="Error saving submission"), 500

@app.route('/forms')
def list_forms():
    """API endpoint to get list of forms"""
    try:
        forms = load_forms()
        return jsonify(forms)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/form/<identifier>/structure')
def get_form_structure(identifier):
    """API endpoint to get form structure for editing"""
    form = get_form_by_id_or_slug(identifier)
    
    if not form:
        return jsonify({'error': 'Form not found'}), 404
    
    return jsonify(form)

@app.route('/form/<identifier>/submissions')
def view_submissions(identifier):
    """View form submissions (admin view) - accepts both ID and slug"""
    try:
        form = get_form_by_id_or_slug(identifier)
        
        if not form:
            return render_template('error.html', 
                                error=f"Form not found. It may have been deleted."), 404
        
        csv_file = f'submissions/{form["id"]}_submissions.csv'
        submissions = []
        
        if os.path.exists(csv_file):
            try:
                with open(csv_file, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    submissions = list(reader)
                    
            except Exception as e:
                print(f"Error reading CSV file {csv_file}: {e}")
                return render_template('error.html', 
                                    error=f"Error reading submissions file: {str(e)}"), 500
        else:
            print(f"CSV file not found: {csv_file}")
        
        return render_template('submissions.html', 
                             form=form, 
                             submissions=submissions,
                             submissions_count=len(submissions))
                             
    except Exception as e:
        print(f"Unexpected error in view_submissions: {e}")
        return render_template('error.html', 
                             error=f"Unexpected error: {str(e)}"), 500

@app.route('/debug/form/<identifier>')
def debug_form(identifier):
    """Debug endpoint to check specific form data"""
    form = get_form_by_id_or_slug(identifier)
    
    if not form:
        return jsonify({'error': 'Form not found'}), 404
        
    csv_file = f'submissions/{form["id"]}_submissions.csv'
    csv_exists = os.path.exists(csv_file)
    
    debug_info = {
        'identifier': identifier,
        'form_exists': True,
        'form_data': form,
        'csv_file_exists': csv_exists,
        'csv_file_path': os.path.abspath(csv_file) if csv_exists else 'N/A',
    }
    
    if csv_exists:
        try:
            with open(csv_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                submissions = list(reader)
                debug_info['submissions_count'] = len(submissions)
                debug_info['submissions_headers'] = reader.fieldnames
        except Exception as e:
            debug_info['csv_error'] = str(e)
    
    forms = load_forms()
    debug_info['all_forms'] = {fid: fdata.get('title') for fid, fdata in forms.items()}
    
    return jsonify(debug_info)

@app.route('/form/<identifier>/download')
def download_submissions(identifier):
    """Download form submissions as CSV"""
    try:
        form = get_form_by_id_or_slug(identifier)
        
        if not form:
            return "Form not found", 404
        
        csv_file = os.path.join(SUBMISSIONS_DIR, f'{form["id"]}_submissions.csv')
        
        if not os.path.exists(csv_file):
            return "No submissions found for this form", 404
        
        # Create a filename based on form title and date
        from datetime import datetime
        date_str = datetime.now().strftime("%Y-%m-%d")
        safe_title = slugify(form['title'])
        filename = f"{safe_title}-responses-{date_str}.csv"
        
        # Return the CSV file as a download
        return send_file(
            csv_file,
            as_attachment=True,
            download_name=filename,
            mimetype='text/csv'
        )
        
    except Exception as e:
        print(f"Error downloading submissions: {e}")
        return f"Error downloading submissions: {str(e)}", 500

@app.route('/reset-forms')
def reset_forms():
    """Reset forms data (for debugging)"""
    try:
        if os.path.exists(FORMS_FILE):
            os.remove(FORMS_FILE)
        initialize_sample_form()
        return jsonify({'success': True, 'message': 'Forms reset successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def open_browser():
    """Open browser when server starts"""
    time.sleep(2)
    webbrowser.open('http://localhost:5000')

if __name__ == '__main__':
    print("Starting Form Builder Application...")
    print("Access the application at:")
    print("Local: http://localhost:5000")
    
    # Initialize sample form if needed
    initialize_sample_form()
    
    print(f"Network: http://{LOCAL_IP}:5000")
    
    print("\nFeatures:")
    print("✓ Forms can be accessed by slug (e.g., /form/my-form-title)")
    print("✓ Old UUID URLs still work and redirect to slug URLs")
    print("✓ Automatic slug generation from form titles")
    print("✓ Network sharing with IP: http://" + LOCAL_IP + ":5000")
    
    # Open browser automatically
    threading.Thread(target=open_browser).start()
    
    # Run on all interfaces
    app.run(host='0.0.0.0', port=5000, debug=False)