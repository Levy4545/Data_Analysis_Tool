import os
import datetime
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# =============================================================================
# CONFIGURATION - Replace with your actual credentials and URL
# =============================================================================
# Stock page URL with credentials (format: https://username:password@domain/path)
STOCK_PAGE_URL = "https://YOUR_USERNAME:YOUR_PASSWORD@YOUR_STOCK_DOMAIN/stock/stock.htm"
# =============================================================================

# Function to extract product data
def extract_data_from_page(driver, url, output_folder):
    driver.get(url)
    print(f"Opening page: {url}")
    WebDriverWait(driver, 20).until(EC.presence_of_element_located((By.TAG_NAME, "body")))

    # Check for "TOATE" links
    links = driver.find_elements(By.TAG_NAME, "a")
    for link in links:
        link_text = link.text
        if "TOATE" in link_text:
            last_link = link.get_attribute("href")
            if last_link:
                print(f"Following TOATE link: {last_link}")
                return extract_data_from_page(driver, last_link, output_folder)

    # Extract data from the table if no TOATE link is found
    try:
        table = driver.find_element(By.TAG_NAME, "table")
        rows = table.find_elements(By.TAG_NAME, "tr")
        extracted_data = []

        for row in rows[1:]:  # Skip header row
            cols = row.find_elements(By.TAG_NAME, "td")
            if len(cols) == 7:
                data = {
                    "Cod": cols[0].text.strip(),
                    "Stoc": cols[3].text.strip()  # Preserve decimals
                }
                extracted_data.append(data)

        return extracted_data

    except Exception as e:
        print(f"Error extracting table data: {e}")
        return []

# Function to perform data comparison
def get_latest_folders(base_path):
    # Define the path for Products folder with backslashes
    products_path = os.path.join(base_path, "Products")

    # Get all folders in the 'Products' directory
    all_folders = os.listdir(products_path)

    # Filter only those that match the 'Products_YYYY-MM-DD' format
    product_folders = []
    for folder in all_folders:
        if folder.startswith("Products_"):
            try:
                date_str = folder.replace("Products_", "")
                datetime.datetime.strptime(date_str, "%Y-%m-%d")  # Validate format
                product_folders.append((date_str, folder))
            except ValueError:
                continue

    # Sort folders by date (latest first)
    product_folders.sort(reverse=True, key=lambda x: x[0])

    if len(product_folders) < 2:
        raise ValueError("Not enough 'Products_<date>' folders found.")

    return product_folders[1][1], product_folders[0][1]  # (past_folder, today_folder)

def read_product_data(file_path):
    data = {}
    with open(file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    for line in lines[1:]:  # Skip the first line (header)
        parts = line.strip().split()
        if len(parts) >= 2:  # Ensure valid data
            cod, stoc = parts[0], parts[1]
            try:
                data[cod] = float(stoc)  # Convert stock to float
            except ValueError:
                print(f"Skipping invalid stock value: {stoc} in file {file_path}")

    return data

def compare_product_files(past_file, today_file):
    past_data = read_product_data(past_file)
    today_data = read_product_data(today_file)

    changed_stock = []
    removed_items = []
    new_items = []

    # Check for changed stock, new items, and removed items
    for cod in sorted(set(past_data.keys()).union(set(today_data.keys()))):
        past_stock = past_data.get(cod, None)
        today_stock = today_data.get(cod, None)

        if past_stock is None:
            # New item (no need for !!!!)
            new_items.append(f"NEW ITEM: {cod} (Stock: {today_stock})\n")
        elif today_stock is None:
            # Removed item (no need for !!!!)
            removed_items.append(f"REMOVED ITEM: {cod} (Was: {past_stock})\n")
        elif past_stock != today_stock:
            # Changed stock
            if today_stock <= 2:
                changed_stock.append(f"CHANGED STOCK: {cod} (Was: {past_stock} → Now: {today_stock}) !!!!!\n")
            else:
                changed_stock.append(f"CHANGED STOCK: {cod} (Was: {past_stock} → Now: {today_stock})\n")

    return changed_stock, removed_items, new_items

def should_extract_today():
    """Check if today's extraction should run based on folder existence"""
    base_path = os.path.expanduser(r"~\Desktop\Extracted\ProviderB")
    products_path = os.path.join(base_path, "Products")
    today_date = datetime.datetime.now().strftime("%Y-%m-%d")
    output_folder = os.path.join(products_path, f"Products_{today_date}")
    
    return not os.path.exists(output_folder)

def should_generate_differences():
    """Check if differences should be generated based on file existence"""
    base_path = os.path.expanduser(r"~\Desktop\Extracted\ProviderB")
    differences_folder = os.path.join(base_path, "Differences")
    
    try:
        past_folder, today_folder = get_latest_folders(base_path)
        past_date = past_folder.split("_")[1]
        today_date = today_folder.split("_")[1]
        output_file = os.path.join(differences_folder, f"differences_{past_date}_{today_date}.txt")
        
        return not os.path.exists(output_file)
    except ValueError as e:
        print(f"⚠️  Cannot generate differences: {e}")
        return False
    except Exception as e:
        print(f"⚠️  Error checking differences: {e}")
        return False

def main():
    base_path = os.path.expanduser(r"~\Desktop\Extracted\ProviderB")

    # Create ProviderB and Products directories if they don't exist
    if not os.path.exists(base_path):
        os.makedirs(base_path)
        print(f"Created ProviderB folder at {base_path}")

    products_path = os.path.join(base_path, "Products")
    if not os.path.exists(products_path):
        os.makedirs(products_path)
        print(f"Created Products folder at {products_path}")
    
    # Check if extraction is needed
    if not should_extract_today():
        print("🚫 Today's extraction already completed. Skipping site_ProviderB.py")
        return

    # Extract data
    today_date = datetime.datetime.now().strftime("%Y-%m-%d")
    output_folder = os.path.join(products_path, f"Products_{today_date}")
    
    # Check if today's folder already exists
    if os.path.exists(output_folder):
        print(f"📁 Today's folder '{output_folder}' already exists. Skipping extraction.")
        return
    
    os.makedirs(output_folder)
    print(f"📁 Created folder: {output_folder}")

    # Set up the Selenium WebDriver with options
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")

    # Start the Selenium WebDriver
    with webdriver.Chrome(options=options) as driver:
        try:
            main_page_url = STOCK_PAGE_URL
            driver.get(main_page_url)
            WebDriverWait(driver, 20).until(EC.presence_of_element_located((By.TAG_NAME, "body")))

            links = driver.find_elements(By.TAG_NAME, "a")
            urls = [link.get_attribute("href") for link in links if link.get_attribute("href")]

            for url in urls:
                extracted_data = extract_data_from_page(driver, url, output_folder)

                if extracted_data:
                    filename = f"output_feed_{url.split('/')[-1].replace('.htm', '')}.txt"
                    output_path = os.path.join(output_folder, filename)

                    with open(output_path, "w", encoding="utf-8") as f:
                        f.write(f"{'Cod':<25} {'Stoc':<10}\n")
                        for item in extracted_data:
                            f.write(f"{item['Cod']:<25} {item['Stoc']:<10}\n")

                    print(f"Data extracted successfully to {output_path}!")

        except Exception as e:
            print(f"Error opening the main page: {e}")

    # After extracting data, compare with the previous day's data
    try:
        if should_generate_differences():
            past_folder, today_folder = get_latest_folders(base_path)
            print(f"📊 Comparing: {past_folder} vs {today_folder}")

            differences_folder = os.path.join(base_path, "Differences")
            os.makedirs(differences_folder, exist_ok=True)

            past_date = past_folder.split("_")[1]
            today_date = today_folder.split("_")[1]
            output_file = os.path.join(differences_folder, f"differences_{past_date}_{today_date}.txt")

            past_files = os.listdir(os.path.join(products_path, past_folder))
            today_files = os.listdir(os.path.join(products_path, today_folder))

            common_files = set(past_files).intersection(set(today_files))

            with open(output_file, "w", encoding="utf-8") as f:
                f.write(f"DIFFERENCES REPORT ({past_folder} vs {today_folder})\n")
                f.write("=" * 50 + "\n\n")

                for file in sorted(common_files):
                    past_file = os.path.join(products_path, past_folder, file)
                    today_file = os.path.join(products_path, today_folder, file)

                    changed_stock, removed_items, new_items = compare_product_files(past_file, today_file)

                    if changed_stock or removed_items or new_items:
                        f.write(f"FILE: {file}\n")
                        f.write("-" * 50 + "\n")

                        if changed_stock:
                            f.write("\n--- CHANGED STOCK ---\n")
                            f.write("-" * 50 + "\n\n")
                            for diff in changed_stock:
                                f.write(diff)

                        if removed_items:
                            f.write("\n--- REMOVED ITEMS ---\n")
                            f.write("-" * 50 + "\n\n")
                            for diff in removed_items:
                                f.write(diff)

                        if new_items:
                            f.write("\n--- NEW ITEMS ---\n")
                            f.write("-" * 50 + "\n\n")
                            for diff in new_items:
                                f.write(diff)

                        f.write("\n\n")

            print(f"Differences saved in: {output_file}")
        else:
            print("📊 Differences already generated for today. Skipping comparison.")

    except Exception as e:
        print(f"Error generating differences: {e}")

if __name__ == "__main__":
    main()
