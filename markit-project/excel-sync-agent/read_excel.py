# read_excel.py
import pandas as pd

def read_bookmarks_from_excel(file_path):
    """
    Reads bookmarks from an Excel file and returns a list of dictionaries.
    Each row must contain: Title, URL, Folder, ParentID
    """
    try:
        df = pd.read_excel(file_path)
        bookmarks = df.to_dict(orient='records')
        return bookmarks
    except Exception as e:
        print(f"Error reading Excel file: {e}")
        return []

# Example usage:
# bookmarks = read_bookmarks_from_excel("bookmarks.xlsx")
# print(bookmarks)
