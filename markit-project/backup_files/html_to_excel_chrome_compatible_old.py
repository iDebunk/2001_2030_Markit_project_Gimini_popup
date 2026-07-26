import re
import os
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment
from openpyxl.utils import get_column_letter
import sys

# Constants for numbering
DEFAULT_START_ORDER = 0
DEFAULT_INCREMENT_STEP = 10
DEFAULT_ORDER_DIGITS = 4
DEFAULT_MANUAL_ID = '0000'
DEFAULT_MANUAL_ID_DIGITS = 4
DEFAULT_SEPARATOR = '_'

def parse_html_bookmarks(html_content):
    """
    Parses Chrome HTML bookmark content to extract a hierarchical list of bookmarks and folders.
    Returns a list of dictionaries, where each dict represents a bookmark/folder and its depth.
    Example: [{'type': 'folder', 'name': 'Bookmarks bar', 'depth': 0},
              {'type': 'bookmark', 'name': 'Google', 'url': 'https://www.google.com', 'depth': 1}]
    """
    lines = html_content.splitlines()
    bookmarks_data = []
    
    # Regex for HTML elements
    dt_regex = re.compile(r'^\s*<DT>(.*)</DT>$')
    h3_regex = re.compile(r'<H3[^>]*?>(.*?)</H3>')
    a_regex = re.compile(r'<A HREF="(.*?)"[^>]*?>(.*?)</A>')
    
    current_depth = -1 # Start before the root <DL><p>
    
    for line in lines:
        line_strip = line.strip()

        # Adjust depth based on <DL><p> and </DL><p> tags
        if line_strip == '<DL><p>':
            current_depth += 1
            continue
        elif line_strip == '</DL><p>':
            if current_depth > -1: # Prevent negative depth
                current_depth -= 1
            continue
        
        dt_match = dt_regex.match(line)
        if dt_match:
            content = dt_match.group(1).strip()
            
            h3_match = h3_regex.match(content)
            if h3_match:
                # This is a folder
                folder_name = h3_match.group(1).strip()
                bookmarks_data.append({
                    'type': 'folder',
                    'name': folder_name,
                    'url': None,
                    'depth': current_depth
                })
            else:
                a_match = a_regex.match(content)
                if a_match:
                    # This is a bookmark
                    url = a_match.group(1).strip()
                    name = a_match.group(2).strip()
                    bookmarks_data.append({
                        'type': 'bookmark',
                        'name': name,
                        'url': url,
                        'depth': current_depth
                    })
    return bookmarks_data

def apply_numbering_logic(bookmarks_data, 
                         start_order=DEFAULT_START_ORDER, 
                         increment_step=DEFAULT_INCREMENT_STEP, 
                         order_digits=DEFAULT_ORDER_DIGITS, 
                         default_manual_id=DEFAULT_MANUAL_ID, 
                         manual_id_digits=DEFAULT_MANUAL_ID_DIGITS, 
                         separator=DEFAULT_SEPARATOR):
    """
    Applies the Xxxx_Yyyy_ numbering logic to bookmark and folder names.
    """
    renumbered_data = []
    
    # Stack to manage numbering within each folder level
    # Stores (last_auto_id, last_manual_id, current_folder_id) for each depth
    numbering_stack = [] 
    
    # Initialize for top level
    numbering_stack.append({
        'last_auto_id': start_order - increment_step, 
        'last_manual_id': int(default_manual_id),
        'current_folder_id': "0000" # Top-level "root" doesn't get an explicit folder ID
    })

    for item in bookmarks_data:
        # Pop levels if we are going shallower
        while item['depth'] < len(numbering_stack) - 1:
            numbering_stack.pop()
        
        # Push new level if we are going deeper
        while item['depth'] > len(numbering_stack) - 1:
            # When going deeper, inherit numbering from parent for new manual ID group
            parent_state = numbering_stack[-1]
            numbering_stack.append({
                'last_auto_id': start_order - increment_step, # Reset auto_id for new sub-folder
                'last_manual_id': parent_state['last_manual_id'], # Inherit manual_id from parent
                'current_folder_id': parent_state['current_folder_id'] # This will be updated for the new folder below
            })

        current_state = numbering_stack[-1]

        # Handle numbering for the current item
        new_name = item['name']
        existing_prefix_match = re.match(rf'^(\d{{{manual_id_digits}}})(\d{{{order_digits}}}){re.escape(separator)}(.*)$', new_name)
        
        if item['type'] == 'folder':
            # Folders only use manual ID prefix (Xxxx_0000_) and update current_folder_id
            if existing_prefix_match:
                manual_id_str = existing_prefix_match.group(1)
                clean_name = existing_prefix_match.group(3)
                current_state['last_manual_id'] = int(manual_id_str) # Update last_manual_id to current folder's manual id
            else:
                current_state['last_manual_id'] += 1 # Increment for new folder group
                manual_id_str = str(current_state['last_manual_id']).zfill(manual_id_digits)
                clean_name = new_name
            
            # Update folder ID for children
            current_state['current_folder_id'] = manual_id_str 
            # Reset auto_id for items *within* this new folder
            current_state['last_auto_id'] = start_order - increment_step 

            new_name = f"{manual_id_str}{default_manual_id}{separator}{clean_name}"

        elif item['type'] == 'bookmark':
            if existing_prefix_match:
                # If prefix exists, try to reuse manual ID part, but re-calculate auto ID
                manual_id_str = existing_prefix_match.group(1)
                clean_name = existing_prefix_match.group(3)
            else:
                manual_id_str = current_state['current_folder_id'] # Use parent folder's manual ID
                clean_name = new_name

            current_state['last_auto_id'] += increment_step
            auto_id_str = str(current_state['last_auto_id']).zfill(order_digits)
            new_name = f"{manual_id_str}{auto_id_str}{separator}{clean_name}"
        
        renumbered_data.append({**item, 'name': new_name})
        
    return renumbered_data


def write_to_excel(bookmarks_data, output_excel_path, start_column_for_top_level_folders=1):
    """
    Writes the hierarchical bookmarks data to an Excel file with column-based indentation.
    """
    wb = Workbook()
    ws = wb.active
    ws.title = "Bookmarks"

    current_row = 1
    
    for item in bookmarks_data:
        # Calculate the column based on depth
        # Depth 0 means first column (A if start_column=1), Depth 1 means second column (B if start_column=1)
        column_index = start_column_for_top_level_folders + item['depth']
        col_letter = get_column_letter(column_index)

        cell = ws[f"{col_letter}{current_row}"]
        cell.value = item['name']
        
        # Apply hyperlink directly to the cell if it's a bookmark
        if item['type'] == 'bookmark' and item['url']:
            cell.hyperlink = item['url']
            cell.font = Font(color="0000FF", underline="single") # Make it look like a link

        current_row += 1
    
    try:
        wb.save(output_excel_path)
        sys.stderr.write(f"✅ Bookmarks exported to Excel: '{output_excel_path}'\n")
        return True
    except Exception as e:
        sys.stderr.write(f"Error saving Excel file '{output_excel_path}': {e}\n")
        return False

if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.stderr.write("Usage: python script_name.py <input_html_file.html> <output_excel_file.xlsx> [start_column_for_top_level_folders]\n")
        sys.exit(1)

    input_html_file = sys.argv[1]
    output_excel_file = sys.argv[2]
    
    start_column = 1
    if len(sys.argv) > 3:
        try:
            start_column = int(sys.argv[3])
        except ValueError:
            sys.stderr.write("Warning: Invalid start_column_for_top_level_folders. Using default of 1.\n")

    sys.stderr.write(f"Starting Chrome HTML to Excel conversion for '{input_html_file}' to '{output_excel_file}'...\n")

    if not os.path.exists(input_html_file):
        sys.stderr.write(f"Error: Input HTML file not found at '{input_html_file}'.\n")
        sys.exit(1)

    try:
        with open(input_html_file, 'r', encoding='utf-8') as f:
            html_content = f.read()
    except Exception as e:
        sys.stderr.write(f"Error reading HTML file '{input_html_file}': {e}\n")
        sys.exit(1)

    # Step 1: Parse the HTML bookmarks
    parsed_data = parse_html_bookmarks(html_content)
    # sys.stderr.write(f"Parsed {len(parsed_data)} items from HTML.\n") # For debugging

    # Step 2: Apply the numbering logic
    renumbered_data = apply_numbering_logic(parsed_data)
    # sys.stderr.write(f"Applied numbering logic to {len(renumbered_data)} items.\n") # For debugging

    # Step 3: Write to Excel
    success = write_to_excel(renumbered_data, output_excel_file, start_column)

    if success:
        sys.exit(0)
    else:
        sys.exit(1)
