import os
import openpyxl
import re
import sys
import time # For ADD_DATE timestamp

def generate_bookmark_html(excel_file_path, start_column_for_top_level_folders=1):
    """
    Converts a structured Excel file (where hierarchy is represented by columns
    and links are embedded hyperlinks) directly into a Chrome-compatible
    HTML bookmarks file, printed to stdout.

    Args:
        excel_file_path (str): Path to the input Excel (.xlsx) file.
        start_column_for_top_level_folders (int): The 1-based column index
                                                  where the top-level folders/items begin.
    """
    
    # --- Part 1: Excel to In-memory Markdown-like Structure (from 0000_excel_to_markdown.py) ---
    if not os.path.exists(excel_file_path):
        sys.stderr.write(f"Error: Excel file not found at '{excel_file_path}'.\n")
        sys.exit(1)

    try:
        workbook = openpyxl.load_workbook(excel_file_path)
        sheet = workbook.active
    except Exception as e:
        sys.stderr.write(f"Error loading Excel file '{excel_file_path}': {e}\n")
        sys.exit(1)

    markdown_lines = []
    
    for row_idx, row in enumerate(sheet.iter_rows()):
        cell_value = None
        hyperlink_url = None
        col_idx = -1

        # Find the first non-empty cell in the row and its column index
        for c_idx, cell in enumerate(row):
            if cell.value is not None and str(cell.value).strip() != "":
                cell_value = str(cell.value).strip()
                col_idx = c_idx + 1 # 1-based index
                
                # Check for hyperlink
                if cell.hyperlink and cell.hyperlink.target:
                    hyperlink_url = cell.hyperlink.target
                break # Found the content for this row

        if cell_value is not None:
            # Calculate indentation level based on the column where the content starts
            # If start_column_for_top_level_folders is 1 (A), then column A (index 1) is level 0, B (index 2) is level 1, etc.
            indentation_level_for_md_list = max(0, col_idx - start_column_for_top_level_folders)
            
            indentation_spaces = "  " * indentation_level_for_md_list
            
            if hyperlink_url:
                # Format as Markdown link if it's a bookmark
                markdown_lines.append(f"{indentation_spaces}- [{cell_value}]({hyperlink_url})")
            else:
                # Format as a folder marker (special suffix) if it's a folder
                markdown_lines.append(f"{indentation_spaces}- {cell_value}_FOLDER_")

    # --- Part 2: In-memory Markdown to Chrome HTML (from 0010_markdown_to_html.py) ---
    html_lines = []
    
    # Chrome Bookmarks HTML Header
    html_lines.append('<!DOCTYPE NETSCAPE-Bookmark-file-1>')
    html_lines.append('<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">')
    html_lines.append('<TITLE>Bookmarks</TITLE>')
    html_lines.append('<H1>Bookmarks</H1>') 
    html_lines.append('<DL><p>') # The root DL tag for all bookmarks

    current_html_depth = 0
    html_indent_step = "    " # 4 spaces for HTML indentation for readability

    for line in markdown_lines:
        match_list_item = re.match(r'^( *)- (.*)', line)
        
        if match_list_item:
            md_indent_level = len(match_list_item.group(1)) // 2 # 2 spaces per level
            content = match_list_item.group(2).strip()
            
            # Adjust HTML depth
            while md_indent_level > current_html_depth:
                html_lines.append(f"{html_indent_step * (current_html_depth + 1)}<DL><p>")
                current_html_depth += 1
            while md_indent_level < current_html_depth:
                html_lines.append(f"{html_indent_step * current_html_depth}</DL><p>")
                current_html_depth -= 1
            
            current_timestamp = int(time.time()) # Unix timestamp for ADD_DATE

            if content.endswith('_FOLDER_'):
                # It's a folder
                folder_name = content[:-len('_FOLDER_')]
                html_lines.append(f"{html_indent_step * (current_html_depth + 1)}<DT><H3 ADD_DATE=\"{current_timestamp}\">{folder_name}</H3>")
            else:
                # It's a bookmark
                match_link = re.match(r'\[(.*?)\]\((.*?)\)', content)
                if match_link:
                    title = match_link.group(1).strip()
                    url = match_link.group(2).strip()
                    html_lines.append(f"{html_indent_step * (current_html_depth + 1)}<DT><A HREF=\"{url}\" ADD_DATE=\"{current_timestamp}\">{title}</A>")
                # else:
                    # Handle malformed markdown link, though previous script ensures correct format

    # Close any remaining open DL tags
    while current_html_depth > 0:
        html_lines.append(f"{html_indent_step * current_html_depth}</DL><p>")
        current_html_depth -= 1

    # Chrome Bookmarks HTML Footer
    html_lines.append('</DL><p>') # Closing the root DL tag

    # CORRECTED LINE TO HANDLE UNICODE ENCODING:
    # Encode the entire HTML string to UTF-8 bytes before writing to stdout.
    # sys.stdout.buffer is used to write bytes directly, bypassing text encoding issues.
    sys.stdout.buffer.write('\n'.join(html_lines).encode('utf-8'))
    sys.stdout.flush() # Ensure all buffered output is written immediately

if __name__ == "__main__":
    if len(sys.argv) > 1:
        input_excel_file_path = sys.argv[1]
        # You can optionally pass start_column_for_top_level_folders as a second argument if needed
        # For now, it uses the default (1)
        generate_bookmark_html(input_excel_file_path)
    else:
        sys.stderr.write("Usage: python your_script_name.py <path_to_excel_file.xlsx>\n")
        sys.exit(1)