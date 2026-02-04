import requests
import xml.etree.ElementTree as ET
import os
import csv
import re  # Import regex module
from datetime import datetime

# =============================================================================
# CONFIGURATION - Replace with your actual XML feed URL
# =============================================================================
# XML product feed URL (replace with your actual URL)
XML_PRODUCT_FEED_URL = "https://YOUR_B2B_DOMAIN/YOUR_FEED_TOKEN/products.xml"
# =============================================================================

def clean_price(value):
    if value:
        match = re.search(r"[\d,.]+", value)  # Find the first numeric pattern
        return match.group().replace(",", ".") if match else ""  # Replace comma with dot (if needed)
    return ""

def clean_stock(value):
    """Clean and normalize stock values"""
    if value:
        # Convert to lowercase and strip whitespace
        cleaned = value.strip().lower()
        # Map various possible values to standard format
        # Check for "out of stock" patterns first (more specific)
        if "out of stock" in cleaned or "unavailable" in cleaned or "no" in cleaned:
            return "out of stock"
        # Then check for "in stock" patterns
        elif "in stock" in cleaned or "available" in cleaned or "yes" in cleaned:
            return "in stock"
        else:
            # If we can't determine, default to "out of stock" for safety
            return "out of stock"
    return "out of stock"  # Default to out of stock if no value

def main():
    # Base path
    base_path = os.path.expanduser("~/Desktop/Extracted/ProviderB/List")
    os.makedirs(base_path, exist_ok=True)  # Create directory if it doesn't exist

    # Output CSV file name
    today_date = datetime.today().strftime("%Y-%m-%d")
    output_file = os.path.join(base_path, f"product_list_{today_date}.csv")

    if os.path.exists(output_file):
        print(f"📄 CSV file '{output_file}' already exists. Skipping extraction.")
        return

    # XML file URL
    xml_url = XML_PRODUCT_FEED_URL

    # Fields to extract
    desired_fields = ["barcode", "brand", "listprice", "price", "sale_price", "availability"]

    # Fetch XML data
    response = requests.get(xml_url)
    response.raise_for_status()  # Raise error if request fails

    # Parse XML
    root = ET.fromstring(response.content)

    items = root.findall(".//item")[1:]  # Skip first item

    # Extract relevant fields from <item>
    products = []
    in_stock_count = 0
    out_of_stock_count = 0
    
    for item in items:
        product_data = {}

        for field in desired_fields:
            element = item.find(f".//{field}")
            text_value = element.text.strip() if element is not None and element.text else ""

            # Clean 'listprice' field
            if field == "listprice":
                text_value = clean_price(text_value)
            # Clean 'availability' field and store as 'stock'
            elif field == "availability":
                text_value = clean_stock(text_value)

            product_data[field] = text_value

        # Track stock statistics
        if product_data.get("availability") == "in stock":
            in_stock_count += 1
        else:
            out_of_stock_count += 1

        products.append(product_data)

    # Save to CSV
    if products:
        # Define CSV fieldnames (replace 'availability' with 'stock' for output)
        csv_fieldnames = ["barcode", "brand", "listprice", "price", "sale_price", "stock"]
        
        with open(output_file, mode="w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=csv_fieldnames)
            writer.writeheader()
            
            # Write rows with 'stock' field instead of 'availability'
            for product in products:
                csv_row = {
                    "barcode": product.get("barcode", ""),
                    "brand": product.get("brand", ""),
                    "listprice": product.get("listprice", ""),
                    "price": product.get("price", ""),
                    "sale_price": product.get("sale_price", ""),
                    "stock": product.get("availability", "out of stock")  # Map availability to stock
                }
                writer.writerow(csv_row)

        print(f"Saved {len(products)} products to {output_file}")
        print(f"📊 Stock Summary:")
        print(f"   ✅ In Stock: {in_stock_count} products")
        print(f"   ❌ Out of Stock: {out_of_stock_count} products")
    else:
        print("No products found in the XML file.")

if __name__ == "__main__":
    main()
