#!/usr/bin/env python3
"""
Enhanced Main Program - XML Product Data Extraction and Analysis System
Integrates cross-reference detection, low movement tracking, and enhanced GUI.
"""

import os
import sys
import logging
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Set, Optional

# Import existing modules
from Combined import download_and_extract
from Difference import compare_Info
from products import load_important_references

# Import enhanced modules
from enhanced_product_unification import create_enhanced_unification_system
from low_movement_tracker import create_low_movement_tracker
from Enhanced_GUI import EnhancedDataManager

class EnhancedMainProgram:
    """
    Enhanced main program that integrates all features:
    - Data extraction and comparison
    - Cross-reference detection
    - Low movement tracking
    - Enhanced GUI
    """
    
    def __init__(self):
        self.base_path = os.path.expanduser("~/Desktop/Extracted")
        self.provider_a_path = os.path.join(self.base_path, "ProviderA")
        self.setup_logging()
        
        # Initialize enhanced systems
        self.unification_system = None
        self.low_movement_tracker = None
        self.gui_manager = None
        
        # Status tracking
        self.last_run_date = None
        self.processing_status = "idle"
        
        # Create necessary folders
        self.products_folder, self.differences_folder, self.unlisted_folder = self._get_output_folders()
        
        logging.info("Enhanced Main Program initialized")
    
    def setup_logging(self):
        """Setup comprehensive logging"""
        log_dir = os.path.join(self.base_path, "logs")
        os.makedirs(log_dir, exist_ok=True)
        
        log_file = os.path.join(log_dir, f"enhanced_main_{datetime.now().strftime('%Y-%m-%d')}.log")
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file, encoding='utf-8'),
                logging.StreamHandler(sys.stdout)
            ]
        )
    
    def _get_output_folders(self):
        """Get the paths for the 'Products' and 'Differences' folders."""
        products_folder = os.path.join(self.provider_a_path, "Products")
        differences_folder = os.path.join(self.provider_a_path, "Differences")
        unlisted_folder = os.path.join(self.provider_a_path, "Unlisted")
        
        os.makedirs(products_folder, exist_ok=True)
        os.makedirs(differences_folder, exist_ok=True)
        os.makedirs(unlisted_folder, exist_ok=True)
        
        return products_folder, differences_folder, unlisted_folder
    
    def _get_latest_file(self, folder_path, file_prefix, exclude_file=None):
        """Get the latest product file from the specified folder."""
        files = [
            f for f in os.listdir(folder_path)
            if f.startswith(file_prefix) and f.endswith('.txt') and os.path.isfile(os.path.join(folder_path, f))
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
    
    def initialize_systems(self):
        """Initialize all enhanced systems"""
        try:
            logging.info("Initializing enhanced systems...")
            
            # Initialize product unification system
            self.unification_system = create_enhanced_unification_system(self.base_path)
            logging.info("✓ Product unification system initialized")
            
            # Initialize low movement tracker
            self.low_movement_tracker = create_low_movement_tracker(self.base_path)
            logging.info("✓ Low movement tracker initialized")
            
            # Initialize GUI manager
            self.gui_manager = EnhancedDataManager()
            logging.info("✓ Enhanced GUI manager initialized")
            
            return True
            
        except Exception as e:
            logging.error(f"Failed to initialize systems: {e}")
            return False
    
    def run_daily_workflow(self, use_gui: bool = True):
        """Run the complete daily workflow with enhanced features"""
        try:
            self.processing_status = "running"
            logging.info("Starting enhanced daily workflow...")
            
            # Step 1: Download and extract data
            if not self._download_and_extract_data():
                raise Exception("Data download and extraction failed")
            
            # Step 2: Compare data and generate differences
            if not self._compare_data():
                raise Exception("Data comparison failed")
            
            # Step 3: Update enhanced systems
            if not self._update_enhanced_systems():
                raise Exception("Enhanced system update failed")
            
            # Step 4: Generate enhanced reports
            if not self._generate_enhanced_reports():
                raise Exception("Enhanced report generation failed")
            
            # Step 5: Update low movement tracking
            if not self._update_low_movement_tracking():
                raise Exception("Low movement tracking update failed")
            
            # Step 6: Launch GUI if requested
            if use_gui:
                self._launch_enhanced_gui()
            
            self.processing_status = "completed"
            self.last_run_date = datetime.now()
            logging.info("Enhanced daily workflow completed successfully!")
            
            return True
            
        except Exception as e:
            self.processing_status = "failed"
            logging.error(f"Enhanced daily workflow failed: {e}")
            return False
    
    def _download_and_extract_data(self) -> bool:
        """Download and extract data using existing Combined module"""
        try:
            logging.info("Downloading and extracting data...")
            
            # Check if today's file already exists
            today = datetime.now().strftime('%Y-%m-%d')
            product_file_today = os.path.join(self.products_folder, f"product_{today}.txt")
            
            if os.path.exists(product_file_today):
                logging.info(f"Today's product file '{product_file_today}' already exists. Skipping download and extraction.")
                return True
            
            # Use existing download_and_extract function with correct parameter
            download_and_extract(self.products_folder)
            
            logging.info("✓ Data download and extraction completed")
            return True
                
        except Exception as e:
            logging.error(f"Error in data download and extraction: {e}")
            return False
    
    def _compare_data(self) -> bool:
        """Compare data and generate differences using existing Difference module"""
        try:
            logging.info("Comparing data and generating differences...")
            
            today = datetime.now().strftime('%Y-%m-%d')
            product_file_today = os.path.join(self.products_folder, f"product_{today}.txt")
            product_file_past = self._get_latest_file(self.products_folder, "product_", exclude_file=product_file_today)
            
            if not product_file_past:
                logging.warning("No past file found. Only today's data was processed.")
                return True
            
            # Load listed references
            listed_references = load_important_references(os.path.join(self.base_path, 'listat.csv'))
            
            # Get past date from filename
            past_date = os.path.basename(product_file_past).split("_")[1].split(".")[0]
            
            # Create output files
            differences_file = os.path.join(self.differences_folder, f"differences_{past_date}_{today}.txt")
            unlisted_file = os.path.join(self.unlisted_folder, f"unlisted_{past_date}_{today}.txt")
            
            # Use existing compare_Info function with correct parameters
            compare_Info(product_file_past, product_file_today, differences_file, past_date, 
                        listed_references, unlisted_file)
            
            logging.info("✓ Data comparison completed")
            return True
                
        except Exception as e:
            logging.error(f"Error in data comparison: {e}")
            return False
    
    def _update_enhanced_systems(self) -> bool:
        """Update enhanced systems with latest data"""
        try:
            logging.info("Updating enhanced systems...")
            
            if not self.unification_system:
                logging.error("Unification system not initialized")
                return False
            
            # Extract current references from data files
            provider_a_refs = self._extract_provider_a_references()
            provider_b_refs = self._extract_provider_b_references()
            
            logging.info(f"Found {len(provider_a_refs)} ProviderA references and {len(provider_b_refs)} ProviderB references")
            
            # Update the enhanced unification system
            self.unification_system.update_provider_status(provider_a_refs, provider_b_refs)
            
            logging.info("✓ Enhanced systems updated")
            return True
            
        except Exception as e:
            logging.error(f"Error updating enhanced systems: {e}")
            return False
    
    def _extract_provider_a_references(self) -> Set[str]:
        """Extract ProviderA references from latest data files"""
        provider_a_refs = set()
        
        try:
            # Find the most recent product file
            provider_a_files = [f for f in os.listdir(self.products_folder) 
                         if f.startswith("product_") and f.endswith(".txt")]
            
            if provider_a_files:
                provider_a_files.sort(reverse=True)
                latest_file = os.path.join(self.products_folder, provider_a_files[0])
                
                # Extract references from the file
                with open(latest_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if line.startswith("Reference:"):
                            ref = line.split("Reference:")[1].strip()
                            if ref and ref != "N/A":
                                provider_a_refs.add(ref)
            
            logging.info(f"Extracted {len(provider_a_refs)} ProviderA references")
            return provider_a_refs
            
        except Exception as e:
            logging.error(f"Error extracting ProviderA references: {e}")
            return provider_a_refs
    
    def _extract_provider_b_references(self) -> Set[str]:
        """Extract ProviderB references from latest data files"""
        provider_b_refs = set()
        
        try:
            # Check multiple possible ProviderB data locations
            provider_b_locations = [
                os.path.join(self.base_path, "ProviderB", "List"),
                os.path.join(self.base_path, "ProviderB", "Products")
            ]
            
            for location in provider_b_locations:
                if os.path.exists(location):
                    # Look for CSV files
                    csv_files = [f for f in os.listdir(location) if f.endswith(".csv")]
                    for csv_file in csv_files:
                        csv_path = os.path.join(location, csv_file)
                        try:
                            import csv
                            with open(csv_path, 'r', encoding='utf-8') as f:
                                reader = csv.DictReader(f)
                                for row in reader:
                                    # Check barcode field
                                    barcode = row.get('barcode', '').strip()
                                    if barcode and barcode != "N/A":
                                        provider_b_refs.add(barcode)
                        except Exception as e:
                            logging.warning(f"Could not read CSV file {csv_file}: {e}")
            
            logging.info(f"Extracted {len(provider_b_refs)} ProviderB references")
            return provider_b_refs
            
        except Exception as e:
            logging.error(f"Error extracting ProviderB references: {e}")
            return provider_b_refs
    
    def _generate_enhanced_reports(self) -> bool:
        """Generate enhanced reports using the unification system"""
        try:
            logging.info("Generating enhanced reports...")
            
            if not self.unification_system:
                logging.error("Unification system not initialized")
                return False
            
            # Generate enhanced unified report
            report_file = os.path.join(self.base_path, f"enhanced_unified_report_{datetime.now().strftime('%Y-%m-%d')}.txt")
            self.unification_system.generate_enhanced_unified_report(report_file)
            
            # Generate cross-reference summary
            cross_refs = self.unification_system.get_cross_reference_matches()
            logging.info(f"✓ Generated enhanced reports with {len(cross_refs)} cross-references")
            
            return True
            
        except Exception as e:
            logging.error(f"Error generating enhanced reports: {e}")
            return False
    
    def _update_low_movement_tracking(self) -> bool:
        """Update low movement tracking with latest data"""
        try:
            logging.info("Updating low movement tracking...")
            
            if not self.low_movement_tracker:
                logging.error("Low movement tracker not available")
                return False
            
            # Extract stock and price data from the latest product file
            stock_price_data = self._extract_stock_price_data()
            
            if not stock_price_data:
                logging.warning("No stock/price data found for low movement tracking")
                return True  # Not a critical failure
            
            # Update the low movement tracker with actual data
            updated_count = 0
            for ref, data in stock_price_data.items():
                try:
                    stock = data.get('stock', 0)
                    price = data.get('price', 0.0)
                    is_critical = ref in self._get_critical_references()
                    
                    self.low_movement_tracker.update_product_status(ref, stock, price, is_critical)
                    updated_count += 1
                except Exception as e:
                    logging.warning(f"Failed to update tracking for {ref}: {e}")
            
            logging.info(f"Updated low movement tracking for {updated_count} products")
            
            # Generate tracking report
            tracking_report = os.path.join(self.base_path, f"low_movement_report_{datetime.now().strftime('%Y-%m-%d')}.txt")
            self.low_movement_tracker.generate_stagnant_report(tracking_report)
            
            logging.info("✓ Low movement tracking updated")
            return True
                
        except Exception as e:
            logging.error(f"Error updating low movement tracking: {e}")
            return False
    
    def _extract_stock_price_data(self) -> Dict[str, Dict]:
        """Extract stock and price data from the latest product file"""
        stock_price_data = {}
        
        try:
            # Find the most recent product file
            provider_a_files = [f for f in os.listdir(self.products_folder) 
                         if f.startswith("product_") and f.endswith(".txt")]
            
            if not provider_a_files:
                logging.warning("No product files found for stock/price extraction")
                return stock_price_data
            
            provider_a_files.sort(reverse=True)
            latest_file = os.path.join(self.products_folder, provider_a_files[0])
            
            # Extract stock and price data from the file
            current_ref = None
            current_stock = None
            current_price = None
            
            with open(latest_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    
                    if line.startswith("Reference:"):
                        current_ref = line.split("Reference:")[1].strip()
                        current_stock = None
                        current_price = None
                    
                    elif line.startswith("Stock:"):
                        stock_str = line.split("Stock:")[1].strip()
                        try:
                            current_stock = int(stock_str) if stock_str != "N/A" else 0
                        except ValueError:
                            current_stock = 0
                    
                    elif line.startswith("Price:"):
                        price_str = line.split("Price:")[1].strip()
                        try:
                            # Remove non-numeric characters except decimal point
                            import re
                            price_clean = re.sub(r"[^\d.]", "", price_str)
                            current_price = float(price_clean) if price_clean else 0.0
                        except ValueError:
                            current_price = 0.0
                    
                    # When we have all three fields, store the data
                    if current_ref and current_stock is not None and current_price is not None:
                        stock_price_data[current_ref] = {
                            'stock': current_stock,
                            'price': current_price
                        }
                        # Reset for next product
                        current_ref = None
                        current_stock = None
                        current_price = None
            
            logging.info(f"Extracted stock/price data for {len(stock_price_data)} products")
            return stock_price_data
            
        except Exception as e:
            logging.error(f"Error extracting stock/price data: {e}")
            return stock_price_data
    

    
    def _launch_enhanced_gui(self):
        """Launch the enhanced GUI in a separate thread"""
        try:
            logging.info("Launching enhanced GUI...")
            
            if self.gui_manager:
                # Launch GUI in separate thread to avoid blocking
                gui_thread = threading.Thread(target=self.gui_manager.run, daemon=True)
                gui_thread.start()
                
                logging.info("✓ Enhanced GUI launched")
            else:
                logging.error("GUI manager not initialized")
                
        except Exception as e:
            logging.error(f"Error launching enhanced GUI: {e}")
    
    def get_system_status(self) -> Dict:
        """Get current system status"""
        return {
            "status": self.processing_status,
            "last_run": self.last_run_date.isoformat() if self.last_run_date else None,
            "unification_system": "initialized" if self.unification_system else "not_initialized",
            "low_movement_tracker": "initialized" if self.low_movement_tracker else "not_initialized",
            "gui_manager": "initialized" if self.gui_manager else "not_initialized"
        }
    
    def run_headless(self):
        """Run the system without GUI (for automation)"""
        return self.run_daily_workflow(use_gui=False)
    
    def run_with_gui(self):
        """Run the system with GUI"""
        return self.run_daily_workflow(use_gui=True)

def main():
    """Main entry point for the enhanced program"""
    print("=" * 60)
    print("ENHANCED XML PRODUCT DATA EXTRACTION SYSTEM")
    print("=" * 60)
    print("Initializing enhanced systems...")
    
    try:
        # Create and initialize the enhanced main program
        enhanced_main = EnhancedMainProgram()
        
        if not enhanced_main.initialize_systems():
            print("✗ Failed to initialize enhanced systems")
            return False
        
        print("✓ All enhanced systems initialized successfully!")
        print("\nStarting enhanced daily workflow...")
        
        # Run the enhanced workflow
        success = enhanced_main.run_with_gui()
        
        if success:
            print("✓ Enhanced daily workflow completed successfully!")
            print("\nSystem Status:")
            status = enhanced_main.get_system_status()
            for key, value in status.items():
                print(f"  {key}: {value}")
        else:
            print("✗ Enhanced daily workflow failed")
            return False
        
        return True
        
    except Exception as e:
        print(f"✗ Enhanced main program failed: {e}")
        logging.error(f"Main program failed: {e}")
        return False

if __name__ == "__main__":
    success = main()
    if not success:
        sys.exit(1)
