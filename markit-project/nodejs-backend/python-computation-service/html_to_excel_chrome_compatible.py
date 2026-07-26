import re
import os
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment
from openpyxl.utils import get_column_letter
from markdown_it import MarkdownIt # For parsing Markdown structure
import sys

# Constants for numbering
DEFAULT_START_ORDER = 0
DEFAULT_INCREMENT_STEP = 10
DEFAULT_ORDER_DIGITS = 4
DEFAULT_MANUAL_ID = '0000'
DEFAULT_MANUAL_ID_DIGITS = 4
DEFAULT_SEPARATOR = '_'

def clean_bookmark_titles_and_renumber_in_memory(html_content_in,
                                                  start_order=DEFAULT_START_ORDER,
                                                  increment_step=DEFAULT_INCREMENT_STEP,
                                                  order_digits=DEFAULT_ORDER_DIGITS,
                                                  default_manual_id=DEFAULT_MANUAL_ID,
                                                  manual_id_digits=DEFAULT_MANUAL_ID_DIGITS,
                                                  separator=DEFAULT_SEPARATOR):
    """
    Cleans any existing Xxxx_Yyyy_ prefixes and renumbers all bookmarks
    with a default prefix (e.g., 0000_YYYY_) based on their order within folders.
    Processes HTML content in memory and returns the modified HTML string.
    """
    sys.stderr.write("Starting re-initialization and numbering of bookmark titles (in memory)...\n")

    lines = html_content_in.splitlines(keepends=True) # keepends=True to preserve newlines
    new_lines = []

    count_stack = [start_order] # Initial counter for the top-level folder

    # CORRECTED REGEX: Added capturing groups for both parts of the prefix
    existing_prefix_pattern = re.compile(
        rf"^(\d{{{manual_id_digits}}}){re.escape(separator)}(\d{{{order_digits}}}){re.escape(separator)}(.*)$"
    )

    bookmark_tag_pattern = re.compile(r'(<A\s+[^>]*>)(.*?)(<\/A>)', re.IGNORECASE)

    for line in lines:
        if '<DL>' in line:
            count_stack.append(start_order)
        elif '</DL>' in line:
            if len(count_stack) > 1:
                count_stack.pop()

        # Process <a> tags (bookmarks)
        if bookmark_tag_pattern.search(line):
            def replace_title(match):
                full_tag_start = match.group(1)
                original_text_content = match.group(2)
                full_tag_end = match.group(3)

                prefix_match = existing_prefix_pattern.match(original_text_content)
                if prefix_match:
                    # Now group(3) correctly captures the part after the prefix
                    clean_title = prefix_match.group(3).strip()
                else:
                    clean_title = original_text_content.strip()

                current_order_id = count_stack[-1]
                formatted_order_id = f"{current_order_id:0{order_digits}d}"

                new_prefix = f"{default_manual_id}{separator}{formatted_order_id}{separator}"

                new_bookmark_name = f"{new_prefix}{clean_title}"

                return f"{full_tag_start}{new_bookmark_name}{full_tag_end}"

            line = re.sub(
                r"(<a\s[^>]*>)(.*?)(</a>)",
                replace_title,
                line,
                flags=re.IGNORECASE
            )

            count_stack[-1] += increment_step

        new_lines.append(line)

    sys.stderr.write("✅ Re-initialization and numbering complete (in memory).\n")
    return "".join(new_lines)


def export_bookmarks_to_markdown_in_memory(html_content):
    """
    Core logic to convert Chrome bookmarks HTML to a Markdown string.
    """
    sys.stderr.write("Starting HTML to Markdown conversion (in memory)...\n")

    lines = html_content.splitlines()
    level = 0
    output_lines = []

    folder_re = re.compile(r'<H3[^>]*>(.*?)</H3>', re.IGNORECASE)
    link_re = re.compile(r'<A\s+[^>]*HREF="([^"]+)"[^>]*>(.*?)</A>', re.IGNORECASE)

    for line in lines:
        line_stripped = line.strip()

        if line_stripped.startswith('<DL>'):
            level += 1
        elif line_stripped.startswith('</DL>'):
            level -= 1
        elif folder_match := folder_re.search(line_stripped):
            folder_name = folder_match.group(1).strip()

            if output_lines and not output_lines[-1].strip().startswith('#') and output_lines[-1] != '':
                output_lines.append('')

            md_heading_level_char = '#' * min(max(1, level), 6)
            md_line_to_append = f'{md_heading_level_char} {folder_name}'
            output_lines.append(md_line_to_append)
            output_lines.append('')

        elif link_match := link_re.search(line_stripped):
            url = link_match.group(1).strip()
            name = link_match.group(2).strip()

            md_line_to_append = f'- [{name}]({url})'
            output_lines.append(md_line_to_append)

    if output_lines and output_lines[-1] != '':
        output_lines.append('')

    sys.stderr.write("✅ HTML to Markdown conversion complete (in memory).\n")
    return "\n".join(output_lines)

def transform_markdown_to_indexed_excel_logic(
    markdown_content: str,
    excel_file_path: str,
    max_level: int = 5,
    start_column_for_top_level_folders: int = 1
) -> None:
    """
    Transforms a Markdown content string into an Excel file.
    """
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Markdown Index"

    md = MarkdownIt().enable(['heading', 'list', 'lheading', 'link', 'paragraph'])

    current_excel_row = 1

    def add_to_excel(
        text: str,
        column_index: int,
        is_link: bool = False,
        url: str = None,
        bold: bool = False
    ):
        nonlocal current_excel_row
        cell = sheet.cell(row=current_excel_row, column=column_index)
        cell.value = text

        if is_link and url:
            cell.hyperlink = url
            cell.font = Font(color="0000FF", underline="single", bold=bold)
        elif bold:
            cell.font = Font(bold=True)
        else:
            cell.font = Font(color="000000")

        cell.alignment = Alignment(horizontal='left', indent=column_index - 1)

        current_excel_row += 1

    sys.stderr.write("Starting Markdown to Excel conversion for generated content...\n")
    try:
        tokens = md.parse(markdown_content)
        sys.stderr.write(f"Parsing complete. Processing {len(tokens)} Markdown tokens...\n")

        list_level = 0
        heading_level = 0
        current_active_folder_col = start_column_for_top_level_folders

        for token in tokens:
            if token.type == 'heading_open':
                heading_level = token.markup.count('#')
                current_heading_col = start_column_for_top_level_folders + (heading_level - 1)
                current_heading_col = max(1, current_heading_col)

                current_active_folder_col = current_heading_col

            elif token.type == 'heading_close':
                pass

            elif token.type == 'list_item_open':
                list_level += 1

            elif token.type == 'list_item_close':
                list_level -= 1

            elif token.type == 'inline':
                link_found_in_inline = False
                current_text = ""

                if heading_level > 0:
                    heading_text_content = "".join([t.content for t in token.children if t.type == 'text'])
                    if heading_text_content.strip():
                        add_to_excel(heading_text_content.strip(), current_active_folder_col, bold=True)
                    heading_level = 0
                    continue

                target_col = current_active_folder_col + 1 + (list_level - 1 if list_level > 0 else 0)
                target_col = max(1, target_col)

                for child_token in token.children:
                    if child_token.type == 'link_open':
                        url = child_token.attrGet('href')
                        link_text = ""
                        link_open_idx = token.children.index(child_token)
                        for i in range(link_open_idx + 1, len(token.children)):
                            t = token.children[i]
                            if t.type == 'text':
                                link_text += t.content
                            elif t.type == 'link_close':
                                break

                        if link_text.strip() and url:
                            add_to_excel(
                                link_text.strip(),
                                target_col,
                                is_link=True,
                                url=url,
                                bold=False
                            )
                            link_found_in_inline = True
                            break # Assume only one link per list item for simplicity here
                    elif child_token.type == 'text':
                        current_text += child_token.content

                if not link_found_in_inline and current_text.strip():
                    add_to_excel(
                        current_text.strip(),
                        target_col,
                        bold=False
                    )

            elif token.type == 'hr':
                add_to_excel('---', 1, bold=True)

    except Exception as e:
        sys.stderr.write(f"An unexpected error occurred during Markdown to Excel conversion: {e}\n")
        return

    for col_idx in range(1, sheet.max_column + 1):
        sheet.column_dimensions[get_column_letter(col_idx)].width = 30

    try:
        workbook.save(excel_file_path)
        sys.stderr.write(f"✅ Successfully created Excel file: '{excel_file_path}'\n")
        sys.stderr.write(f"Processed {current_excel_row - 1} rows in Excel.\n")
    except Exception as e:
        sys.stderr.write(f"Error saving Excel file: {e}\n")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.stderr.write("Usage: python html_to_excel_chrome_compatible.py <input_html_file.html> <output_excel_file.xlsx> [start_column_for_top_level_folders]\n")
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
            original_html_content = f.read()
    except Exception as e:
        sys.stderr.write(f"Error reading HTML file '{input_html_file}': {e}\n")
        sys.exit(1)

    # Step 1: Apply Clean Numbering (re-initializes prefixes) in memory
    cleaned_html_content = clean_bookmark_titles_and_renumber_in_memory(
        original_html_content,
        start_order=DEFAULT_START_ORDER,
        increment_step=DEFAULT_INCREMENT_STEP,
        order_digits=DEFAULT_ORDER_DIGITS,
        default_manual_id=DEFAULT_MANUAL_ID,
        manual_id_digits=DEFAULT_MANUAL_ID_DIGITS,
        separator=DEFAULT_SEPARATOR
    )

    # Step 2: Convert Cleaned HTML to Markdown in memory
    markdown_content = export_bookmarks_to_markdown_in_memory(cleaned_html_content)

    # Step 3: Transform Markdown to Excel
    transform_markdown_to_indexed_excel_logic(
        markdown_content,
        output_excel_file,
        start_column_for_top_level_folders=start_column
    )

    sys.exit(0) # Indicate success