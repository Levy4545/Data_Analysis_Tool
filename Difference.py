import os
import re
from collections import defaultdict
from datetime import datetime
import logging

def get_references_stock_prices(file):
    reference_data = {}

    try:
        with open(file, 'r', encoding='utf-8') as f:
            for line in f:  # Read line by line
                line = line.strip()

                # Parsing logic for Reference, Price, and Stock
                if line.startswith("Reference:"):
                    current_ref = line.split("Reference:")[1].strip()

                elif line.startswith("Price:"):
                    price_str = line.split("Price:")[1].strip()
                    price_str = re.sub(r"[^\d,]", "", price_str).replace(",", ".")
                    try:
                        current_price = float(price_str)
                    except ValueError:
                        current_price = None

                elif line.startswith("Stock:"):
                    stock_str = line.split("Stock:")[1].strip()
                    stock_str = re.sub(r"\D", "", stock_str)
                    try:
                        current_stock = int(stock_str)
                    except ValueError:
                        current_stock = None

                    # When all fields are ready, store them in the dictionary
                    if current_ref and current_price is not None and current_stock is not None:
                        reference_data[current_ref] = (current_stock, current_price)
                        current_ref, current_price, current_stock = None, None, None
    except FileNotFoundError:
        print(f"Error: The file '{file}' does not exist.")
    except Exception as e:
        print(f"Error reading file '{file}': {e}")

    return reference_data


def compare_Info(file1, file2, output_file, past_date, listed_ref, unlisted_file):
    """
    Compare references in two files, including stock level changes and price changes.
    Checks for removed products and price changes for all products.
    Creates separate categorized output files for better organization.
    """
    if not os.path.exists(file1) or not os.path.exists(file2):
        print(f"Error: One or both of the files '{file1}' or '{file2}' do not exist.")
        return
    
    # Create categorized output folders
    base_output_dir = os.path.dirname(output_file)
    # Derive today's date from the second file's name (e.g., product_YYYY-MM-DD.txt)
    try:
        today = os.path.basename(file2).split("_")[1].split(".")[0]
    except Exception:
        today = datetime.now().strftime('%Y-%m-%d')
    
    categorized_folders = {
        'new_products': os.path.join(base_output_dir, 'New_Products'),
        'removed_products': os.path.join(base_output_dir, 'Removed_Products'), 
        'stock_changes': os.path.join(base_output_dir, 'Stock_Changes'),
        'price_changes': os.path.join(base_output_dir, 'Price_Changes'),
        'summary': os.path.join(base_output_dir, 'Summary')
    }
    
    # Create folders if they don't exist
    for folder in categorized_folders.values():
        os.makedirs(folder, exist_ok=True)

    # Get reference data (stock + price) from both files
    reference_data1 = get_references_stock_prices(file1)
    reference_data2 = get_references_stock_prices(file2)

    references1 = set(reference_data1.keys())
    references2 = set(reference_data2.keys())

    # Removed and New products
    only_in_file1 = references1 - references2
    only_in_file2 = references2 - references1

    # Common references
    common_references = references1 & references2

    filtered_ref = listed_ref.intersection(references2)

    missing_references = references2 - filtered_ref



    stock_increased = {
        ref: (reference_data1[ref][0], reference_data2[ref][0])
        for ref in common_references
        if reference_data1[ref][0] == 0 and reference_data2[ref][0] > 0
    }

    stock_decreased = {
        ref: (reference_data1[ref][0], reference_data2[ref][0])
        for ref in common_references
        if reference_data1[ref][0] > 0 and reference_data2[ref][0] == 0
    }

    # Price changes for all references
    price_changes = {
        ref: (reference_data1[ref][1], reference_data2[ref][1])
        for ref in common_references
        if reference_data1[ref][1] != reference_data2[ref][1]
    }

    today = datetime.now().strftime('%Y-%m-%d')

    # Create categorized output files
    categorized_files = {
        'new_products': os.path.join(categorized_folders['new_products'], f"new_products_{past_date}_{today}.txt"),
        'removed_products': os.path.join(categorized_folders['removed_products'], f"removed_products_{past_date}_{today}.txt"),
        'stock_changes': os.path.join(categorized_folders['stock_changes'], f"stock_changes_{past_date}_{today}.txt"),
        'price_changes': os.path.join(categorized_folders['price_changes'], f"price_changes_{past_date}_{today}.txt"),
        'summary': os.path.join(categorized_folders['summary'], f"summary_{past_date}_{today}.txt")
    }

    # Write NEW PRODUCTS to separate file
    with open(categorized_files['new_products'], "w", encoding="utf-8") as f:
        f.write(f"NEW PRODUCTS - {past_date} to {today}\n")
        f.write("=" * 50 + "\n\n")
        f.write("---------------------------------\n")
        f.write("Reference          Stock Level  Price\n")
        f.write("---------------------------------\n")
        if only_in_file2:
            for ref in sorted(only_in_file2):
                stock, price = reference_data2[ref]
                f.write(f"{ref:<18} {stock:<12} {price:<10.2f}\n")
        else:
            f.write("No new products.\n")
        f.write("---------------------------------\n")

    # Write REMOVED PRODUCTS to separate file
    with open(categorized_files['removed_products'], "w", encoding="utf-8") as f:
        f.write(f"REMOVED PRODUCTS - {past_date} to {today}\n")
        f.write("=" * 50 + "\n\n")
        if only_in_file1:
            for ref in sorted(only_in_file1):
                f.write(f"{ref}\n")
        else:
            f.write("No removed products.\n")

    # Write STOCK CHANGES to separate file
    with open(categorized_files['stock_changes'], "w", encoding="utf-8") as f:
        f.write(f"STOCK CHANGES - {past_date} to {today}\n")
        f.write("=" * 50 + "\n\n")
        
        # Stock increased
        f.write("STOCK INCREASED (0 -> >0)\n")
        f.write("---------------------------------------\n")
        f.write("Reference             Old Stock  New Stock\n")
        f.write("---------------------------------------\n")
        if stock_increased:
            for ref, (old_stock, new_stock) in sorted(stock_increased.items()):
                f.write(f"{ref:<21} {old_stock:<11} {new_stock:<9}\n")
        else:
            f.write("No stock increases.\n")
        f.write("---------------------------------------\n\n")

        # Stock decreased
        f.write("STOCK DECREASED (>0 -> 0)\n")
        f.write("---------------------------------------\n")
        f.write("Reference             Old Stock  New Stock\n")
        f.write("---------------------------------------\n")
        if stock_decreased:
            for ref, (old_stock, new_stock) in sorted(stock_decreased.items()):
                f.write(f"{ref:<21} {old_stock:<11} {new_stock:<9}\n")
        else:
            f.write("No stock decreases.\n")
        f.write("---------------------------------------\n")

    # Write PRICE CHANGES to separate file
    with open(categorized_files['price_changes'], "w", encoding="utf-8") as f:
        f.write(f"PRICE CHANGES - {past_date} to {today}\n")
        f.write("=" * 60 + "\n\n")
        f.write("---------------------------------------\n")
        f.write("Reference             Old Price   New Price\n")
        f.write("---------------------------------------\n")
        if price_changes:
            for ref, (old_price, new_price) in sorted(price_changes.items()):
                f.write(f"{ref:<21} {old_price:<10.2f} {new_price:<10.2f}\n")
        else:
            f.write("No price changes.\n")
        f.write("---------------------------------------\n")

    # Write SUMMARY to separate file
    with open(categorized_files['summary'], "w", encoding="utf-8") as f:
        f.write(f"DAILY COMPARISON SUMMARY - {past_date} to {today}\n")
        f.write("=" * 60 + "\n\n")
        f.write(f"Total removed products: {len(only_in_file1)}\n")
        f.write(f"Total new products: {len(only_in_file2)}\n")
        f.write(f"Total stock increases: {len(stock_increased)}\n")
        f.write(f"Total stock decreases: {len(stock_decreased)}\n")
        f.write(f"Total price changes: {len(price_changes)}\n\n")
        
        # All products affected summary
        f.write("ALL PRODUCTS AFFECTED:\n")
        f.write("-" * 30 + "\n")
        f.write(f"New products: {len(only_in_file2)}\n")
        f.write(f"Removed products: {len(only_in_file1)}\n")
        f.write(f"Stock increases: {len(stock_increased)}\n")
        f.write(f"Stock decreases: {len(stock_decreased)}\n")
        f.write(f"Price changes: {len(price_changes)}\n")

    # Write original comprehensive differences file (for backwards compatibility)
    with open(output_file, "w", encoding="utf-8") as outfile:
        outfile.write(f"Date: {past_date} - {today}\n\n")

        # Removed products
        outfile.write("REMOVED PRODUCTS\n\n")
        if only_in_file1:
            for ref in sorted(only_in_file1):
                outfile.write(f"{ref}\n")
        else:
            outfile.write("No removed products.\n")
        outfile.write("\n")

        # New products
        outfile.write("NEW PRODUCTS\n\n")
        outfile.write("---------------------------------\n")
        outfile.write("Reference          Stock Level  Price\n")
        outfile.write("---------------------------------\n")
        if only_in_file2:
            for ref in sorted(only_in_file2):
                stock, price = reference_data2[ref]
                outfile.write(f"{ref:<18} {stock:<12} {price:<10.2f}\n")
        else:
            outfile.write("No new products.\n")
        outfile.write("---------------------------------\n\n")

        # Stock increased
        outfile.write("STOCK INCREASED (0 -> >0)\n\n")
        outfile.write("---------------------------------------\n")
        outfile.write("Reference             Old Stock  New Stock\n")
        outfile.write("---------------------------------------\n")
        if stock_increased:
            for ref, (old_stock, new_stock) in sorted(stock_increased.items()):
                outfile.write(f"{ref:<21} {old_stock:<13} {new_stock:<5}\n")
        else:
            outfile.write("No stock increases.\n")
        outfile.write("---------------------------------------\n\n")

        # Stock decreased
        outfile.write("STOCK DECREASED (>0 -> 0)\n\n")
        outfile.write("---------------------------------------\n")
        outfile.write("Reference             Old Stock  New Stock\n")
        outfile.write("---------------------------------------\n")
        if stock_decreased:
            for ref, (old_stock, new_stock) in sorted(stock_decreased.items()):
                outfile.write(f"{ref:<21} {old_stock:<13} {new_stock:<5}\n")
        else:
            outfile.write("No stock decreases.\n")
        outfile.write("---------------------------------------\n\n")

        # Price changes for all references
        outfile.write("PRICE CHANGES\n\n")
        outfile.write("---------------------------------------\n")
        outfile.write("Reference             Old Price   New Price\n")
        outfile.write("---------------------------------------\n")
        if price_changes:
            for ref, (old_price, new_price) in sorted(price_changes.items()):
                outfile.write(f"{ref:<21} {old_price:<10.2f} {new_price:<10.2f}\n")
        else:
            outfile.write("No price changes.\n")
        outfile.write("---------------------------------------\n")

        # Summary
        outfile.write(f"\nSummary:\n")
        outfile.write(f"Total removed products: {len(only_in_file1)}\n")
        outfile.write(f"Total new products: {len(only_in_file2)}\n")
        outfile.write(f"Total price changes: {len(price_changes)}\n")

    logging.info(f"Differences saved to {output_file}")
    logging.info(f"Categorized files created in: {base_output_dir}")
    for category, file_path in categorized_files.items():
        logging.info(f"  {category}: {file_path}")

    with open(unlisted_file, "w", encoding="utf-8") as f:
        f.write(f"Unlisted products {past_date} - {today}\n")
        if missing_references:
            f.writelines(f"{ref}\n" for ref in sorted(missing_references))
        else:
            f.write("No unlisted products found.\n")

