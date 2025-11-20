from flask import Flask, render_template, request, redirect, url_for, Response
from xhtml2pdf import pisa
from io import BytesIO

app = Flask(__name__)

# Pre-defined items available for selection
available_items = {
    "Groceries": ["Milk", "Bread", "Eggs", "Cheese", "Cereal", "Coffee", "Butter"],
    "Fruits and Vegetables": ["Apple", "Banana", "Orange", "Tomato", "Potato", "Onion", "Lettuce"],
    "Others": ["Shampoo", "Soap", "Toilet Paper", "Detergent", "Toothpaste"]
}

# All available units for any item
all_available_units = ["pcs", "kg", "g", "ltr", "ml"]

# Define which units are continuous (manual input) vs discrete (+/- buttons)
# Now includes "pcs" for manual input
continuous_units = ["g", "ml", "kg", "ltr", "pcs"]


# The user's actual shopping list, storing items as dicts with quantity and unit
user_shopping_list = {
    "Groceries": [],
    "Fruits and Vegetables": [],
    "Others": []
}

def find_item_in_list(item_list, item_name):
    """Helper function to find an item dictionary by its name."""
    for item in item_list:
        if item['name'] == item_name:
            return item
    return None

@app.route('/')
def index():
    # Redirect to the first section by default
    first_section = list(available_items.keys())[0]
    return redirect(url_for('show_section', section_name=first_section))

@app.route('/section/<string:section_name>')
def show_section(section_name):
    # Ensure the section exists, otherwise redirect to the first one
    if section_name not in available_items:
        first_section = list(available_items.keys())[0]
        return redirect(url_for('show_section', section_name=first_section))

    user_list_item_names = {item['name'] for item in user_shopping_list.get(section_name, [])}
    
    return render_template('index.html', 
                           section_name=section_name,
                           all_sections=list(available_items.keys()),
                           available_items_in_section=available_items[section_name],
                           user_list_in_section=user_shopping_list[section_name],
                           user_list_item_names_in_section=user_list_item_names,
                           all_available_units=all_available_units,
                           continuous_units=continuous_units)

@app.route('/download_pdf')
def download_pdf():
    # Render the PDF template with the full shopping list
    rendered_html = render_template('pdf_template.html', user_list=user_shopping_list)
    
    # Generate PDF from HTML using xhtml2pdf
    pdf_buffer = BytesIO()
    pisa_status = pisa.CreatePDF(rendered_html, dest=pdf_buffer)
    
    if pisa_status.err:
        return "Error generating PDF", 500

    pdf = pdf_buffer.getvalue()
    pdf_buffer.close()
    
    # Return the PDF as a response
    return Response(pdf,
                    mimetype='application/pdf',
                    headers={'Content-Disposition': 'attachment;filename=shopping_list.pdf'})

def add_item(section, item_name):
    """Helper function to add or increment an item."""
    if section in user_shopping_list:
        existing_item = find_item_in_list(user_shopping_list[section], item_name)
        if existing_item:
            # If item exists, just set quantity to 1 if it's a continuous unit, otherwise increment
            # This logic is now simplified as all units will use manual input
            pass # No automatic increment on add if it's a continuous unit
        else:
            # Assign a default unit when adding a new item
            default_unit = "pcs" # Default to pcs
            if "Milk" in item_name or "Shampoo" in item_name or "Detergent" in item_name:
                default_unit = "ltr"
            elif "Cheese" in item_name or "Cereal" in item_name or "Coffee" in item_name or "Butter" in item_name:
                default_unit = "g"
            
            # Initial quantity is always 1, user can change it manually
            user_shopping_list[section].append({'name': item_name, 'quantity': 1, 'unit': default_unit})

@app.route('/add_predefined', methods=['POST'])
def add_predefined_item():
    section = request.form.get('section')
    item_name = request.form.get('item')
    add_item(section, item_name)
    return redirect(url_for('show_section', section_name=section))

@app.route('/add_custom', methods=['POST'])
def add_custom_item():
    section = request.form.get('section')
    item_name = request.form.get('custom_item')
    if item_name:
        add_item(section, item_name)
    return redirect(url_for('show_section', section_name=section))

@app.route('/delete/<string:section>/<string:item_name>')
def delete_item(section, item_name):
    item_to_remove = find_item_in_list(user_shopping_list.get(section, []), item_name)
    if item_to_remove:
        user_shopping_list[section].remove(item_to_remove)
    return redirect(url_for('show_section', section_name=section))

@app.route('/quantity/<string:action>/<string:section>/<string:item_name>')
def update_quantity(action, section, item_name):
    # This route is now only for discrete units, but since all are continuous, it won't be used
    # However, keeping it for robustness if continuous_units changes later
    item = find_item_in_list(user_shopping_list.get(section, []), item_name)
    if item and item['unit'] not in continuous_units: # Only for discrete units
        if action == 'increase':
            item['quantity'] += 1
        elif action == 'decrease':
            if item['quantity'] > 1:
                item['quantity'] -= 1
            else:
                user_shopping_list[section].remove(item)
    return redirect(url_for('show_section', section_name=section))

@app.route('/update_quantity_manual/<string:section>/<string:item_name>', methods=['POST'])
def update_quantity_manual(section, item_name):
    item = find_item_in_list(user_shopping_list.get(section, []), item_name)
    if item:
        try:
            quantity = int(request.form.get('quantity'))
            if quantity > 0:
                item['quantity'] = quantity
            else:
                user_shopping_list[section].remove(item)
        except (ValueError, TypeError):
            pass
    return redirect(url_for('show_section', section_name=section))

@app.route('/change_unit/<string:section>/<string:item_name>', methods=['POST'])
def change_unit(section, item_name):
    new_unit = request.form.get('unit')
    item = find_item_in_list(user_shopping_list.get(section, []), item_name)
    if item and new_unit in all_available_units:
        item['unit'] = new_unit
    return redirect(url_for('show_section', section_name=section))

if __name__ == '__main__':
    app.run(debug=True)
