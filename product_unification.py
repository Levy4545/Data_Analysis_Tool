import os
import csv
import re
from datetime import datetime
from typing import Dict, List, Tuple, Optional
import logging

class ProductUnification:
    """
    Product unification system for cross-provider product matching and status tracking.
    Provides green/red status indicators and unified product information.
    """
    
    def __init__(self, base_path: str):
        self.base_path = base_path
        self.provider_a_path = os.path.join(base_path, "ProviderA")
        self.provider_b_path = os.path.join(base_path, "ProviderB")
        
        # Load reference data
        self.listed_refs = self._load_listed_references()
        
        # Product mapping database
        self.product_mapping = {}
        self.provider_status = {}
        
        # Initialize the system
        self._build_product_mapping()
    

    
    def _load_listed_references(self) -> set:
        """Load all listed products from listat.csv"""
        listed_refs = set()
        listat_file = os.path.join(self.base_path, "listat.csv")
        
        try:
            with open(listat_file, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)
                for row in reader:
                    if row and row[0].strip() and row[0] != "Cod produs":
                        listed_refs.add(row[0].strip())
            logging.info(f"Loaded {len(listed_refs)} listed references")
        except FileNotFoundError:
            pass
        except Exception as e:
            logging.error(f"Error loading listat.csv: {e}")
        
        return listed_refs
    
    def _normalize_reference(self, ref: str) -> str:
        """Normalize reference codes for better matching"""
        if not ref:
            return ""
        
        # Remove common prefixes/suffixes and normalize
        normalized = ref.strip().upper()
        
        # Handle common patterns
        # Remove trailing zeros after dash (e.g., "6305005-00" -> "6305005")
        normalized = re.sub(r'-0+$', '', normalized)
        
        # Remove leading zeros (e.g., "000123" -> "123")
        normalized = re.sub(r'^0+', '', normalized)
        
        return normalized
    
    def _build_product_mapping(self):
        """Build the product mapping database"""
        logging.info("Building product mapping database...")
        
        # Create mapping for all listed products
        for ref in self.listed_refs:
            normalized_ref = self._normalize_reference(ref)
            
            self.product_mapping[ref] = {
                "original_ref": ref,
                "normalized_ref": normalized_ref,
                "provider_a_ref": None,
                "provider_b_ref": None,
                "category": "regular",  # All products are now regular since we removed critical classification
                "last_seen": None,
                "status": "unlisted"  # Default status
            }
        
        logging.info(f"Built mapping for {len(self.product_mapping)} products")
    
    def update_provider_status(self, provider_a_refs: set, provider_b_refs: set):
        """Update provider status based on current data feeds"""
        logging.info("Updating provider status...")
        
        # Normalize reference sets for comparison
        normalized_provider_a = {self._normalize_reference(ref): ref for ref in provider_a_refs}
        normalized_provider_b = {self._normalize_reference(ref): ref for ref in provider_b_refs}
        
        today = datetime.now().strftime('%Y-%m-%d')
        
        # Update status for each product
        for ref, mapping in self.product_mapping.items():
            normalized_ref = mapping["normalized_ref"]
            
            # Check ProviderA availability
            if normalized_ref in normalized_provider_a:
                mapping["provider_a_ref"] = normalized_provider_a[normalized_ref]
                mapping["last_seen"] = today
            
            # Check ProviderB availability
            if normalized_ref in normalized_provider_b:
                mapping["provider_b_ref"] = normalized_provider_b[normalized_ref]
                mapping["last_seen"] = today
            
            # Determine status
            if mapping["provider_a_ref"] and mapping["provider_b_ref"]:
                mapping["status"] = "both_providers"
            elif mapping["provider_a_ref"]:
                mapping["status"] = "provider_a_only"
            elif mapping["provider_b_ref"]:
                mapping["status"] = "provider_b_only"
            else:
                mapping["status"] = "unlisted"
        
        logging.info("Provider status updated")
    
    def get_status_summary(self) -> Dict[str, int]:
        """Get summary of product statuses"""
        status_counts = {}
        for mapping in self.product_mapping.values():
            status = mapping["status"]
            status_counts[status] = status_counts.get(status, 0) + 1
        
        return status_counts
    
    def get_all_products_status(self) -> List[Dict]:
        """Get status of all products"""
        all_products = []
        
        for ref, mapping in self.product_mapping.items():
            all_products.append({
                "reference": ref,
                "status": mapping["status"],
                "provider_a_ref": mapping["provider_a_ref"],
                "provider_b_ref": mapping["provider_b_ref"],
                "last_seen": mapping["last_seen"]
            })
        
        return all_products
    
    def get_status_color(self, status: str) -> str:
        """Get color code for status indicators"""
        color_map = {
            "both_providers": "🟢",  # Green - Available everywhere
            "provider_a_only": "🟠", # Orange - Only ProviderA
            "provider_b_only": "🔵", # Blue - Only ProviderB
            "unlisted": "🔴"         # Red - Not found anywhere
        }
        return color_map.get(status, "⚪")  # White for unknown
    
    def get_status_color_code(self, status: str) -> str:
        """Get HTML/CSS color code for status indicators"""
        color_map = {
            "both_providers": "#28a745",  # Green - Available everywhere
            "provider_a_only": "#ffc107", # Orange - Only ProviderA
            "provider_b_only": "#17a2b8", # Blue - Only ProviderB
            "unlisted": "#dc3545"         # Red - Not found anywhere
        }
        return color_map.get(status, "#6c757d")  # Gray for unknown
    
    def get_status_emoji(self, status: str) -> str:
        """Get emoji for status indicators"""
        emoji_map = {
            "both_providers": "✅",  # Check mark - Available everywhere
            "provider_a_only": "⚠️", # Warning - Only ProviderA
            "provider_b_only": "ℹ️", # Info - Only ProviderB
            "unlisted": "❌"         # X mark - Not found anywhere
        }
        return emoji_map.get(status, "❓")  # Question mark for unknown
    
    def generate_unified_report(self, output_file: str):
        """Generate a comprehensive unified product report"""
        logging.info(f"Generating unified report: {output_file}")
        
        with open(output_file, "w", encoding="utf-8") as f:
            f.write("UNIFIED PRODUCT STATUS REPORT\n")
            f.write("=" * 50 + "\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            # Status summary
            status_summary = self.get_status_summary()
            f.write("STATUS SUMMARY\n")
            f.write("-" * 20 + "\n")
            for status, count in sorted(status_summary.items()):
                color = self.get_status_color(status)
                f.write(f"{color} {status.replace('_', ' ').title()}: {count}\n")
            f.write("\n")
            
            # All products status
            all_products = self.get_all_products_status()
            f.write("ALL PRODUCTS STATUS\n")
            f.write("-" * 30 + "\n")
            f.write(f"{'Reference':<20} {'Status':<15} {'ProviderA':<10} {'ProviderB':<10} {'Last Seen':<12}\n")
            f.write("-" * 80 + "\n")
            
            for product in all_products:
                color = self.get_status_color(product["status"])
                status_display = f"{color} {product['status'].replace('_', ' ').title()}"
                provider_a_status = "✓" if product["provider_a_ref"] else "✗"
                provider_b_status = "✓" if product["provider_b_ref"] else "✗"
                last_seen = product["last_seen"] or "Never"
                
                f.write(f"{product['reference']:<20} {status_display:<15} {provider_a_status:<10} {provider_b_status:<10} {last_seen:<12}\n")
            
            f.write("\n")
            
            # Detailed mapping for all products
            f.write("DETAILED PRODUCT MAPPING\n")
            f.write("-" * 30 + "\n")
            f.write(f"{'Reference':<20} {'Category':<10} {'Status':<15} {'ProviderA Ref':<15} {'ProviderB Ref':<15} {'Indicator':<10}\n")
            f.write("-" * 90 + "\n")
            
            for ref, mapping in sorted(self.product_mapping.items()):
                status_display = f"{self.get_status_color(mapping['status'])} {mapping['status'].replace('_', ' ').title()}"
                provider_a_ref = mapping["provider_a_ref"] or "N/A"
                provider_b_ref = mapping["provider_b_ref"] or "N/A"
                
                # Add visual indicator
                if mapping["status"] == "both_providers":
                    indicator = "🟢 GREEN"
                elif mapping["status"] == "unlisted":
                    indicator = "🔴 RED"
                else:
                    indicator = "🟠 ORANGE"
                
                f.write(f"{ref:<20} {mapping['category']:<10} {status_display:<15} {provider_a_ref:<15} {provider_b_ref:<15} {indicator:<10}\n")
        
        logging.info(f"Unified report generated: {output_file}")
    
    def get_product_status(self, reference: str) -> Optional[Dict]:
        """Get status of a specific product"""
        return self.product_mapping.get(reference)
    
    def search_products(self, query: str) -> List[Dict]:
        """Search products by reference or partial match"""
        results = []
        query_lower = query.lower()
        
        for ref, mapping in self.product_mapping.items():
            if (query_lower in ref.lower() or 
                query_lower in mapping["normalized_ref"].lower()):
                results.append({
                    "reference": ref,
                    "status": mapping["status"],
                    "category": mapping["category"],
                    "provider_a_ref": mapping["provider_a_ref"],
                    "provider_b_ref": mapping["provider_b_ref"]
                })
        
        return results
    
    def refresh_data(self):
        """Refresh product data and rebuild mapping"""
        # Reload reference data
        self.listed_refs = self._load_listed_references()
        
        # Rebuild product mapping
        self._build_product_mapping()
        
        logging.info("Product unification data refreshed")

def create_unification_system(base_path: str) -> ProductUnification:
    """Factory function to create and initialize the unification system"""
    return ProductUnification(base_path)
