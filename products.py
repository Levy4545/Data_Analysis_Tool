import csv

def load_references_from_csv(csv_file):
    """Load references from a CSV file (first column of each row)"""
    references = set()
    try:
        with open(csv_file, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            for row in reader:
                if row:
                    ref = row[0].strip()  # Remove any spaces
                    if ref:  # Ensure it's not an empty value
                        references.add(ref)
    except FileNotFoundError:
        print(f"Warning: The file {csv_file} was not found. Returning an empty set.")
    return references

# Keep the old function name for backward compatibility during transition
def load_important_references(csv_file):
    """Deprecated: Use load_references_from_csv instead"""
    return load_references_from_csv(csv_file)
