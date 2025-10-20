import json
import os

def fix_json_file():
    """Fix the JSON file if it's corrupted"""
    forms_file = 'forms/form_templates.json'
    
    if os.path.exists(forms_file):
        try:
            with open(forms_file, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                if content:
                    json.loads(content)  # Try to parse
                    print("JSON file is valid")
                else:
                    print("JSON file is empty, initializing...")
                    with open(forms_file, 'w', encoding='utf-8') as f:
                        json.dump({}, f, indent=2)
        except json.JSONDecodeError as e:
            print(f"JSON file is corrupted: {e}")
            # Create backup
            backup_name = f"{forms_file}.backup"
            os.rename(forms_file, backup_name)
            print(f"Backed up corrupted file to: {backup_name}")
            
            # Create new file
            with open(forms_file, 'w', encoding='utf-8') as f:
                json.dump({}, f, indent=2)
            print("Created new empty JSON file")
    else:
        print("JSON file doesn't exist, creating...")
        os.makedirs('forms', exist_ok=True)
        with open(forms_file, 'w', encoding='utf-8') as f:
            json.dump({}, f, indent=2)
        print("Created new JSON file")

if __name__ == '__main__':
    fix_json_file()