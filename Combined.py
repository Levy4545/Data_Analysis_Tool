import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import os
import time
import xml.etree.ElementTree as ET
import csv

# =============================================================================
# CONFIGURATION - Replace with your actual feed URL
# =============================================================================
# XML feed URL for product data (replace with your actual URL)
XML_FEED_URL = "https://YOUR_B2B_DOMAIN/product_feed/YOUR_FEED_TOKEN.xml"
# =============================================================================

# Retry logic setup
def create_session():
    session = requests.Session()
    retries = Retry(total=5, backoff_factor=1, status_forcelist=[500, 502, 503, 504])
    session.mount('https://', HTTPAdapter(max_retries=retries))
    return session

# Function to get the last page number from the first page of the XML
def get_last_page_number(session, base_url):
    print("Retrieving last page number...")
    response = download_page_with_retry(session, base_url)
    if response and response.status_code == 200:
        try:
            # Parse the XML response
            root = ET.fromstring(response.content)
            last_page_url = root.find(".//last_page_url")
            if last_page_url is not None and last_page_url.text:
                last_page_number = int(last_page_url.text.split("page=")[-1])
                print(f"Last page number detected: {last_page_number}")
                return last_page_number
        except ET.ParseError as e:
            print(f"Error parsing XML: {e}")
    print("Failed to retrieve the last page number. Defaulting to 1.")
    return 1  # Default to 1 if unable to fetch the last page number

# Optimized download with retry
def download_page_with_retry(session, url):
    try:
        response = session.get(url, timeout=10)
        response.raise_for_status()  # Raise an exception for bad responses
        return response
    except requests.exceptions.RequestException as e:
        print(f"Error downloading page: {e}")
        return None

# Main function to download and extract product data
def download_and_extract(output_dir):
    # Base URL for downloading XML
    base_url = XML_FEED_URL

    # Create a session for reuse
    session = create_session()

    # Retrieve the last page number
    last_page = get_last_page_number(session, base_url)

    # Paths for output files where relevant information will be saved
    combined_file_path = os.path.join(output_dir, f"product_{time.strftime('%Y-%m-%d')}.txt")
    csv_file_path = os.path.join(output_dir, f"product_{time.strftime('%Y-%m-%d')}.csv")

    # Open files to write the relevant content (product info)
    with open(combined_file_path, "w", encoding="utf-8") as combined_file, \
         open(csv_file_path, "w", newline="", encoding="utf-8") as csv_file:
        csv_writer = csv.writer(csv_file)
        # CSV header: Ref, Stock, Price, Name
        csv_writer.writerow(["Ref", "Stock", "Price", "Name"])
        # Download each page in the range
        for page in range(1, last_page + 1):
            url = f"{base_url}?page={page}"
            print(f"Downloading: {url}")
            response = download_page_with_retry(session, url)

            if response and response.status_code == 200:
                # Parse the XML response
                root = ET.fromstring(response.content)

                # Iterate over each product in the XML
                for product in root.findall(".//Product"):
                    name = product.find("name").text if product.find("name") is not None else "N/A"
                    reference = product.find("reference").text if product.find("reference") is not None else "N/A"
                    price = product.find("pret").text if product.find("pret") is not None else "N/A"
                    stock = product.find("stoc").text if product.find("stoc") is not None else "N/A"

                    # Write the relevant information to the output file
                    combined_file.write(f"Name: {name}\n")
                    combined_file.write(f"Reference: {reference}\n")
                    combined_file.write(f"Price: {price}\n")
                    combined_file.write(f"Stock: {stock}\n")
                    combined_file.write("\n")  # Add a blank line between products

                    # Also write to CSV in the order: Ref, Stock, Price, Name
                    csv_writer.writerow([reference, stock, price, name])

                print(f"Added page {page} to {combined_file_path}")
            else:
                print(f"Failed to download page {page}: {response.status_code}")

            # Add a delay to avoid overwhelming the server
            time.sleep(6)

    print(f"Relevant product information saved in '{combined_file_path}'")

# Example of calling the download_and_extract function
# output_directory = "./output"  # Change this to your desired directory
# os.makedirs(output_directory, exist_ok=True)
# download_and_extract(output_directory)
