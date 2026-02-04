import os
import csv
import logging
from datetime import datetime
from typing import Dict, List, Tuple, Optional, Set
from collections import defaultdict

class CrossReferenceSystem:
    """
    Cross-reference system to match products between ProviderA and ProviderB providers
    based on prefix-based ID matching.
    
    Example: A7206AA (ProviderA) matches IDSA7206AA (ProviderB) after removing the "IDS" prefix
    """
    
    def __init__(self, database_path: str):
        self.database_path = database_path
        self.main_database_file = os.path.join(database_path, "A_database_main.csv")
        self.cross_reference_file = os.path.join(database_path, "C_cross_references.csv")
        
        # Known ProviderB prefixes (customize for your business)
        self.provider_b_prefixes = [
            'ART', 'BIS', 'BSC', 'DEF', 'DUR', 'FDSFD', 'GAL', 'GEB', 'GEC', 'GES',
            'GRD', 'GRO', 'HAN', 'IDS', 'IDSA', 'IDSB', 'IDSE', 'IDST', 'IDSW', 
            'IDSR', 'IDSK', 'INDA', 'KAL', 'KER', 'KOL', 'KUM', 'MRM', 'MIR', 
            'MZZ', 'ORS', 'RAK', 'REH', 'SNS', 'TEC', 'UPO'
        ]
        
        # Load existing data
        self.products = self._load_products()
        self.cross_references = {}
        
        logging.info(f"Cross-reference system initialized with {len(self.products)} products")
        logging.info(f"Using {len(self.provider_b_prefixes)} known ProviderB prefixes for matching")
    
    def _load_products(self) -> Dict[str, Dict]:
        """Load all products from the main database"""
        products = {}
        
        if not os.path.exists(self.main_database_file):
            logging.warning(f"Main database file not found: {self.main_database_file}")
            return products
        
        try:
            with open(self.main_database_file, 'r', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    product_id = row['ID']
                    # Handle stock values that can be integers or strings
                    stock_provider_a = row['stock_ProviderA']
                    stock_provider_b = row['stock_ProviderB']
                    
                    # Convert stock_ProviderA to integer if possible
                    try:
                        stock_provider_a = int(stock_provider_a) if stock_provider_a else 0
                    except (ValueError, TypeError):
                        stock_provider_a = 0
                    
                    # Handle stock_ProviderB which can be integer, string, or n/a
                    if not stock_provider_b:
                        stock_provider_b = 0
                    elif stock_provider_b.isdigit():
                        stock_provider_b = int(stock_provider_b)
                    # Otherwise keep as string ("in stock", "out of stock", "n/a")
                    
                    products[product_id] = {
                        'id': product_id,
                        'name': row['brand/name'],
                        'price': float(row['price']) if row['price'] else 0.0,
                        'stock_provider_a': stock_provider_a,
                        'stock_provider_b': stock_provider_b,
                        'provider_a': row['ProviderA'],
                        'provider_b': row['ProviderB'],
                        'status': row['current_status'],
                        'last_updated': row['last_updated']
                    }
            
            logging.info(f"Loaded {len(products)} products from main database")
            
        except Exception as e:
            logging.error(f"Error loading products: {e}")
        
        return products
    
    def _extract_base_id(self, product_id: str) -> str:
        """
        Extract the base ID by removing known ProviderB prefixes.
        
        Examples:
        - IDSA7206AA -> A7206AA
        - GRO123456 -> 123456
        - ART2040 -> 2040
        """
        if not product_id:
            return ""
        
        # Remove known ProviderB prefixes (check longest first to avoid partial matches)
        base_id = product_id.upper()
        for prefix in sorted(self.provider_b_prefixes, key=len, reverse=True):
            if base_id.startswith(prefix):
                base_id = base_id[len(prefix):]
                break
        
        return base_id
    
    def _find_cross_references(self) -> Dict[str, List[str]]:
        """
        Find cross-references between ProviderA and ProviderB products based on prefix-based matching.
        
        Returns:
            Dict mapping base_id to list of matching product IDs
        """
        # Group products by their base ID (after removing prefixes)
        base_id_groups = defaultdict(list)
        
        for product_id, product_data in self.products.items():
            base_id = self._extract_base_id(product_id)
            if base_id:  # Only include if we found a valid base ID
                base_id_groups[base_id].append(product_id)
        
        # Filter to only include base IDs that have products from both providers
        valid_cross_refs = {}
        for base_id, product_ids in base_id_groups.items():
            has_provider_a = any(self.products[pid]['provider_a'] == 'YES' for pid in product_ids)
            has_provider_b = any(self.products[pid]['provider_b'] == 'YES' for pid in product_ids)
            
            if has_provider_a and has_provider_b and len(product_ids) > 1:
                valid_cross_refs[base_id] = product_ids
        
        logging.info(f"Found {len(valid_cross_refs)} cross-reference groups")
        return valid_cross_refs
    
    def _update_provider_flags(self, cross_refs: Dict[str, List[str]]):
        """
        Update ProviderA/ProviderB flags for cross-referenced products to show both providers.
        """
        updated_count = 0
        
        for base_id, product_ids in cross_refs.items():
            # Find ProviderA and ProviderB products in this group
            provider_a_products = [pid for pid in product_ids if self.products[pid]['provider_a'] == 'YES']
            provider_b_products = [pid for pid in product_ids if self.products[pid]['provider_b'] == 'YES']
            
            if provider_a_products and provider_b_products:
                # Choose the primary product (prefer the one with more total stock)
                all_products = provider_a_products + provider_b_products
                
                def get_total_stock(pid):
                    """Get total stock as integer for comparison"""
                    provider_a_stock = self.products[pid]['stock_provider_a']
                    provider_b_stock = self.products[pid]['stock_provider_b']
                    
                    # Convert to integers for comparison
                    provider_a_num = provider_a_stock if isinstance(provider_a_stock, int) else 0
                    provider_b_num = provider_b_stock if isinstance(provider_b_stock, int) else 0
                    
                    return provider_a_num + provider_b_num
                
                primary_product = max(all_products, key=get_total_stock)
                
                # Update the primary product to show both providers
                primary = self.products[primary_product]
                primary['provider_a'] = 'YES'
                primary['provider_b'] = 'YES'
                
                # Combine stock from both providers
                def get_max_provider_a_stock():
                    """Get maximum ProviderA stock value"""
                    stocks = [self.products[pid]['stock_provider_a'] for pid in provider_a_products]
                    return max(stocks)
                
                def get_max_provider_b_stock():
                    """Get maximum ProviderB stock value, handling mixed types"""
                    stocks = [self.products[pid]['stock_provider_b'] for pid in provider_b_products]
                    # Convert to integers for comparison, keep original if not numeric
                    numeric_stocks = []
                    for stock in stocks:
                        if isinstance(stock, int):
                            numeric_stocks.append(stock)
                        elif isinstance(stock, str) and stock.isdigit():
                            numeric_stocks.append(int(stock))
                        else:
                            numeric_stocks.append(0)
                    
                    if numeric_stocks:
                        max_numeric = max(numeric_stocks)
                        # Return the original stock value that corresponds to the max numeric
                        for stock in stocks:
                            if isinstance(stock, int) and stock == max_numeric:
                                return stock
                            elif isinstance(stock, str) and stock.isdigit() and int(stock) == max_numeric:
                                return stock
                        return max_numeric
                    else:
                        return stocks[0] if stocks else 0
                
                primary['stock_provider_a'] = get_max_provider_a_stock()
                primary['stock_provider_b'] = get_max_provider_b_stock()
                
                # Update status to reflect combined availability
                provider_a_has_stock = isinstance(primary['stock_provider_a'], int) and primary['stock_provider_a'] > 0
                provider_b_has_stock = isinstance(primary['stock_provider_b'], int) and primary['stock_provider_b'] > 0
                
                if provider_a_has_stock or provider_b_has_stock:
                    primary['status'] = 'active'
                else:
                    primary['status'] = 'out_of_stock'
                
                updated_count += 1
                logging.info(f"Updated cross-reference group {base_id}: Primary={primary_product}, ProviderA=YES, ProviderB=YES")
                
                # Mark other products in the group as duplicates
                for pid in product_ids:
                    if pid != primary_product:
                        self.products[pid]['status'] = 'duplicate'
        
        logging.info(f"Updated {updated_count} products with cross-reference flags")
        return updated_count
    
    def _save_cross_reference_database(self, cross_refs: Dict[str, List[str]]):
        """Save cross-reference information to a separate database file"""
        try:
            with open(self.cross_reference_file, 'w', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                writer.writerow([
                    'base_id', 'product_count', 'provider_a_products', 'provider_b_products', 
                    'primary_product', 'combined_stock_provider_a', 'combined_stock_provider_b',
                    'discovery_date'
                ])
                
                for base_id, product_ids in cross_refs.items():
                    provider_a_products = [pid for pid in product_ids if self.products[pid]['provider_a'] == 'YES']
                    provider_b_products = [pid for pid in product_ids if self.products[pid]['provider_b'] == 'YES']
                    
                    # Find primary product
                    all_products = provider_a_products + provider_b_products
                    
                    def get_total_stock_for_save(pid):
                        provider_a_stk = self.products[pid]['stock_provider_a']
                        provider_b_stk = self.products[pid]['stock_provider_b']
                        provider_a_n = provider_a_stk if isinstance(provider_a_stk, int) else 0
                        provider_b_n = provider_b_stk if isinstance(provider_b_stk, int) else 0
                        return provider_a_n + provider_b_n
                    
                    primary_product = max(all_products, key=get_total_stock_for_save)
                    
                    # Get combined stock values
                    combined_stock_provider_a = max([self.products[pid]['stock_provider_a'] for pid in provider_a_products]) if provider_a_products else 0
                    combined_stock_provider_b = 0
                    if provider_b_products:
                        stocks = [self.products[pid]['stock_provider_b'] for pid in provider_b_products]
                        numeric_stocks = []
                        for stock in stocks:
                            if isinstance(stock, int):
                                numeric_stocks.append(stock)
                            elif isinstance(stock, str) and stock.isdigit():
                                numeric_stocks.append(int(stock))
                            else:
                                numeric_stocks.append(0)
                        combined_stock_provider_b = max(numeric_stocks) if numeric_stocks else 0
                    
                    writer.writerow([
                        base_id,
                        len(product_ids),
                        ';'.join(provider_a_products),
                        ';'.join(provider_b_products),
                        primary_product,
                        combined_stock_provider_a,
                        combined_stock_provider_b,
                        datetime.now().strftime('%Y-%m-%d')
                    ])
            
            logging.info(f"Saved cross-reference database: {self.cross_reference_file}")
            
        except Exception as e:
            logging.error(f"Error saving cross-reference database: {e}")
    
    def _update_main_database(self):
        """Update the main database with cross-reference information"""
        try:
            # Create backup
            backup_file = self.main_database_file.replace('.csv', '_backup.csv')
            with open(self.main_database_file, 'r', encoding='utf-8') as original:
                with open(backup_file, 'w', encoding='utf-8') as backup:
                    backup.write(original.read())
            
            # Update main database
            with open(self.main_database_file, 'w', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                writer.writerow([
                    'ID', 'brand/name', 'price', 'stock_ProviderA', 'stock_ProviderB', 
                    'ProviderA', 'ProviderB', 'current_status', 'last_updated'
                ])
                
                for product_id, product_data in self.products.items():
                    writer.writerow([
                        product_data['id'],
                        product_data['name'],
                        product_data['price'],
                        product_data['stock_provider_a'],
                        product_data['stock_provider_b'],
                        product_data['provider_a'],
                        product_data['provider_b'],
                        product_data['status'],
                        product_data['last_updated']
                    ])
            
            logging.info(f"Updated main database with cross-reference information")
            logging.info(f"Backup created: {backup_file}")
            
        except Exception as e:
            logging.error(f"Error updating main database: {e}")
    
    def run_cross_reference_analysis(self):
        """
        Run the complete cross-reference analysis and update the databases.
        """
        logging.info("🔍 Starting cross-reference analysis...")
        print("🔍 Starting cross-reference analysis...")
        
        try:
            # Find cross-references
            cross_refs = self._find_cross_references()
            
            if not cross_refs:
                logging.info("No cross-references found")
                print("ℹ️  No cross-references found")
                return
            
            # Display found cross-references
            print(f"🎯 Found {len(cross_refs)} cross-reference groups:")
            for i, (base_id, product_ids) in enumerate(list(cross_refs.items())[:10], 1):
                prov_a_products = [pid for pid in product_ids if self.products[pid]['provider_a'] == 'YES']
                prov_b_products = [pid for pid in product_ids if self.products[pid]['provider_b'] == 'YES']
                print(f"  {i}. Base ID: {base_id}")
                print(f"     ProviderA: {prov_a_products}")
                print(f"     ProviderB: {prov_b_products}")
            
            if len(cross_refs) > 10:
                print(f"     ... and {len(cross_refs) - 10} more groups")
            
            # Update provider flags
            updated_count = self._update_provider_flags(cross_refs)
            
            # Save cross-reference database
            self._save_cross_reference_database(cross_refs)
            
            # Update main database
            self._update_main_database()
            
            logging.info(f"✅ Cross-reference analysis completed!")
            logging.info(f"   - Found {len(cross_refs)} cross-reference groups")
            logging.info(f"   - Updated {updated_count} products")
            
            print(f"✅ Cross-reference analysis completed!")
            print(f"   - Found {len(cross_refs)} cross-reference groups")
            print(f"   - Updated {updated_count} products")
            print(f"   - Cross-reference database: {self.cross_reference_file}")
            
        except Exception as e:
            logging.error(f"Cross-reference analysis failed: {e}")
            print(f"❌ Cross-reference analysis failed: {e}")
            raise e
    
    def get_cross_reference_summary(self) -> Dict:
        """Get a summary of cross-reference analysis results"""
        cross_refs = self._find_cross_references()
        
        summary = {
            'total_groups': len(cross_refs),
            'total_products_involved': sum(len(products) for products in cross_refs.values()),
            'provider_a_products': 0,
            'provider_b_products': 0,
            'both_providers': 0
        }
        
        for product_ids in cross_refs.values():
            has_provider_a = any(self.products[pid]['provider_a'] == 'YES' for pid in product_ids)
            has_provider_b = any(self.products[pid]['provider_b'] == 'YES' for pid in product_ids)
            
            if has_provider_a:
                summary['provider_a_products'] += 1
            if has_provider_b:
                summary['provider_b_products'] += 1
            if has_provider_a and has_provider_b:
                summary['both_providers'] += 1
        
        return summary


def main():
    """Test the cross-reference system"""
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('cross_reference_debug.txt'),
            logging.StreamHandler()
        ]
    )
    
    # Initialize system
    database_path = os.path.expanduser("~/Desktop/Extracted/Database")
    cross_ref_system = CrossReferenceSystem(database_path)
    
    # Run analysis
    cross_ref_system.run_cross_reference_analysis()
    
    # Show summary
    summary = cross_ref_system.get_cross_reference_summary()
    print("\n📊 Cross-Reference Summary:")
    print(f"   - Total cross-reference groups: {summary['total_groups']}")
    print(f"   - Total products involved: {summary['total_products_involved']}")
    print(f"   - ProviderA products: {summary['provider_a_products']}")
    print(f"   - ProviderB products: {summary['provider_b_products']}")
    print(f"   - Products in both providers: {summary['both_providers']}")


if __name__ == "__main__":
    main()
