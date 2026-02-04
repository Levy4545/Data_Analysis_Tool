from Combined import download_and_extract
from Difference import compare_Info
from datetime import datetime
import os
import time
import logging
from products import load_important_references
import sys
import site_ProviderB
import product_list_providerB

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s', stream=sys.stdout)

def get_output_folders(base_path):
    """
    Get the paths for the 'Products' and 'Differences' folders.
    If they don't exist, they will be created.
    """
    products_folder = os.path.join(base_path, "Products")
    differences_folder = os.path.join(base_path, "Differences")
    unlisted_folder = os.path.join(base_path, "Unlisted")
    os.makedirs(products_folder, exist_ok=True)
    os.makedirs(differences_folder, exist_ok=True)
    os.makedirs(unlisted_folder, exist_ok=True)

    return products_folder, differences_folder, unlisted_folder


def get_latest_file(folder_path, file_prefix, exclude_file=None):
    """
    Get the latest product file from the specified folder.
    """
    files = [
        f for f in os.listdir(folder_path)
        if f.startswith(file_prefix) and os.path.isfile(os.path.join(folder_path, f))
        and (not exclude_file or f != os.path.basename(exclude_file))
    ]

    if not files:
        logging.warning("No matching files found.")
        return None

    # Extract date from filenames assuming the format 'product_YYYY-MM-DD.txt'
    try:
        latest_file = max(
            files,
            key=lambda f: datetime.strptime(f[len(file_prefix):-4], "%Y-%m-%d")
        )
        return os.path.join(folder_path, latest_file)
    except ValueError:
        logging.warning("No valid files with date information.")
        return None


def main():
    start_time = time.time()
    main_path = os.path.join(os.path.expanduser("~"), "Desktop", "Extracted")
    base_path = os.path.join(os.path.expanduser("~"), "Desktop", "Extracted", "ProviderA")

    if not os.path.exists(base_path):
        os.makedirs(base_path)
        print(f"Created ProviderA folder at {base_path}")

    # Get paths for the 'Products' and 'Differences' folders
    products_folder, differences_folder, unlisted_folder = get_output_folders(base_path)

    today = datetime.now().strftime('%Y-%m-%d')

    # Product files
    product_file_today = os.path.join(products_folder, f"product_{today}.txt")
    product_file_past = get_latest_file(products_folder, "product_", exclude_file=product_file_today)

    # Step 1: Download today's product file if it doesn't exist
    if not os.path.exists(product_file_today):
        logging.info("Downloading and extracting today's product data...")
        download_and_extract(products_folder)
    else:
        logging.info(f"Today's product file '{product_file_today}' already exists. Skipping download and extraction.")

    if product_file_past:
        past_date = os.path.basename(product_file_past).split("_")[1].split(".")[0]
        listed_references = load_important_references(os.path.join(main_path, 'listat.csv'))

        # Step 2: Compare Info
        differences_file = os.path.join(differences_folder, f"differences_{past_date}_{today}.txt")
        unlisted_file = os.path.join(unlisted_folder, f"unlisted_{past_date}_{today}.txt")

        logging.info("Comparing Info...")
        try:
            compare_Info(product_file_past, product_file_today, differences_file, past_date, listed_references, unlisted_file)
        except Exception as e:
            logging.error(f"An error occurred during comparison: {e}")
            exit(1)

        logging.info(f"Comparison complete. Results saved to '{differences_file}'.")
    else:
        logging.warning("No past file found. Only today's data was processed.")

    site_ProviderB.main()

    product_list_providerB.main()

    end_time = time.time()
    runtime = end_time - start_time
    logging.info(f"Program runtime: {runtime:.2f} seconds")

    sys.stdout.flush()

    input("Press Enter to exit...")

if __name__ == "__main__":
    main()
