import os
import csv
import re
from datetime import datetime
from typing import Dict, List, Tuple, Optional, Set
import logging

class EnhancedProductUnification:
    """
    Enhanced product unification system for cross-provider product matching.
    Specifically handles ProviderA (numeric) vs ProviderB (letter+numeric) reference patterns.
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
        
        # Reference pattern matching
        self.provider_a_pattern = re.compile(r'^(\d+)(?:-\d+)?$')  # Matches "6305005" or "6305005-00"
        self.provider_b_pattern = re.compile(r'^([A-Za-z]+)(\d+)$')  # Matches "ABC123456"
        
        # Initialize the system
        self._build_product_mapping()
        
        logging.info(f"Enhanced product unification system initialized with {len(self.product_mapping)} products")
    

    
    def _load_listed_references(self) -> Set[str]:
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
    
    def _extract_numeric_reference(self, ref: str) -> Optional[str]:
        """Extract numeric part from ProviderA reference (e.g., '6305005-00' -> '6305005')"""
        if not ref:
            return None
        
        # Try to match ProviderA pattern (numeric with optional dash)
        provider_a_match = self.provider_a_pattern.match(ref.strip())
        if provider_a_match:
            return provider_a_match.group(1)  # Return just the numeric part
        
        # If it's already just numbers, return as is
        if ref.strip().isdigit():
            return ref.strip()
        
        return None
    
    def _extract_provider_b_reference(self, ref: str) -> Optional[str]:
        """Extract numeric part from ProviderB reference (e.g., 'ABC123456' -> '123456')"""
        if not ref:
            return None
        
        # Try to match ProviderB pattern (letters + numbers)
        provider_b_match = self.provider_b_pattern.match(ref.strip())
        if provider_b_match:
            return provider_b_match.group(2)  # Return just the numeric part
        
        # If it's already just numbers, return as is
        if ref.strip().isdigit():
            return ref.strip()
        
        return None
    
    def _normalize_reference(self, ref: str, provider: str) -> str:
        """Normalize reference codes for better matching based on provider"""
        if not ref:
            return ""
        
        ref = ref.strip().upper()
        
        if provider == "provider_a":
            numeric_part = self._extract_numeric_reference(ref)
            return numeric_part if numeric_part else ref
        elif provider == "provider_b":
            numeric_part = self._extract_provider_b_reference(ref)
            return numeric_part if numeric_part else ref
        else:
            # For unknown provider, try both patterns
            numeric_part = self._extract_numeric_reference(ref)
            if not numeric_part:
                numeric_part = self._extract_provider_b_reference(ref)
            return numeric_part if numeric_part else ref
    
    def _build_product_mapping(self):
        """Build the product mapping database with enhanced reference handling"""
        logging.info("Building enhanced product mapping database...")
        
        # Create mapping for all listed products
        for ref in self.listed_refs:
            # Try to extract numeric references for both providers
            provider_a_numeric = self._extract_numeric_reference(ref)
            provider_b_numeric = self._extract_provider_b_reference(ref)
            
            self.product_mapping[ref] = {
                "original_ref": ref,
                "provider_a_numeric": provider_a_numeric,
                "provider_b_numeric": provider_b_numeric,
                "provider_a_ref": None,
                "provider_b_ref": None,
                "category": "regular",  # All products are now regular since we removed critical classification
                "last_seen": None,
                "status": "unlisted",  # Default status
                "match_confidence": "none"
            }
        
        logging.info(f"Built mapping for {len(self.product_mapping)} products")
    
    def _find_cross_references(self, provider_a_refs: Set[str], provider_b_refs: Set[str]) -> Dict[str, List[str]]:
        """Find cross-references between ProviderA and ProviderB based on numeric patterns"""
        cross_refs = {}
        
        # Create normalized reference sets
        provider_a_numeric_refs = {}
        provider_b_numeric_refs = {}
        
        # Process ProviderA references
        for ref in provider_a_refs:
            numeric_part = self._extract_numeric_reference(ref)
            if numeric_part:
                provider_a_numeric_refs[numeric_part] = ref
        
        # Process ProviderB references
        for ref in provider_b_refs:
            numeric_part = self._extract_provider_b_reference(ref)
            if numeric_part:
                provider_b_numeric_refs[numeric_part] = ref
        
        # Find matches
        for numeric_ref in set(provider_a_numeric_refs.keys()) & set(provider_b_numeric_refs.keys()):
            provider_a_original = provider_a_numeric_refs[numeric_ref]
            provider_b_original = provider_b_numeric_refs[numeric_ref]
            
            cross_refs[numeric_ref] = [provider_a_original, provider_b_original]
        
        logging.info(f"Found {len(cross_refs)} cross-references between providers")
        return cross_refs
    
    def update_provider_status(self, provider_a_refs: Set[str], provider_b_refs: Set[str]):
        """Update provider status based on current data feeds with enhanced matching"""
        logging.info("Updating enhanced provider status...")
        
        # Find cross-references
        cross_refs = self._find_cross_references(provider_a_refs, provider_b_refs)
        
        today = datetime.now().strftime('%Y-%m-%d')
        
        # Update status for each product
        for ref, mapping in self.product_mapping.items():
            provider_a_found = False
            provider_b_found = False
            provider_a_ref = None
            provider_b_ref = None
            match_confidence = "none"
            
            # Check ProviderA availability
            if mapping["provider_a_numeric"]:
                for provider_a_ref_check in provider_a_refs:
                    if self._extract_numeric_reference(provider_a_ref_check) == mapping["provider_a_numeric"]:
                        provider_a_found = True
                        provider_a_ref = provider_a_ref_check
                        break
            
            # Check ProviderB availability
            if mapping["provider_b_numeric"]:
                for provider_b_ref_check in provider_b_refs:
                    if self._extract_provider_b_reference(provider_b_ref_check) == mapping["provider_b_numeric"]:
                        provider_b_found = True
                        provider_b_ref = provider_b_ref_check
                        break
            
            # Check cross-reference matches
            if mapping["provider_a_numeric"] and mapping["provider_b_numeric"]:
                if mapping["provider_a_numeric"] in cross_refs:
                    match_confidence = "exact"
                elif mapping["provider_a_numeric"] == mapping["provider_b_numeric"]:
                    match_confidence = "numeric_match"
            
            # Update mapping
            mapping["provider_a_ref"] = provider_a_ref if provider_a_found else None
            mapping["provider_b_ref"] = provider_b_ref if provider_b_found else None
            mapping["last_seen"] = today
            mapping["match_confidence"] = match_confidence
            
            # Determine status
            if provider_a_found and provider_b_found:
                mapping["status"] = "both_providers"
            elif provider_a_found:
                mapping["status"] = "provider_a_only"
            elif provider_b_found:
                mapping["status"] = "provider_b_only"
            else:
                mapping["status"] = "unlisted"
        
        logging.info("Enhanced provider status updated")
    
    def get_cross_reference_matches(self) -> List[Dict]:
        """Get products that have cross-references between providers"""
        cross_refs = []
        
        for ref, mapping in self.product_mapping.items():
            if mapping["match_confidence"] in ["exact", "numeric_match"]:
                cross_refs.append({
                    "reference": ref,
                    "provider_a_numeric": mapping["provider_a_numeric"],
                    "provider_b_numeric": mapping["provider_b_numeric"],
                    "provider_a_ref": mapping["provider_a_ref"],
                    "provider_b_ref": mapping["provider_b_ref"],
                    "match_confidence": mapping["match_confidence"],
                    "category": mapping["category"]
                })
        
        return cross_refs
    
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
                "provider_a_numeric": mapping["provider_a_numeric"],
                "provider_b_numeric": mapping["provider_b_numeric"],
                "match_confidence": mapping["match_confidence"],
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
    
    def generate_enhanced_unified_report(self, output_file: str):
        """Generate a comprehensive enhanced unified product report"""
        logging.info(f"Generating enhanced unified report: {output_file}")
        
        with open(output_file, "w", encoding="utf-8") as f:
            f.write("ENHANCED UNIFIED PRODUCT STATUS REPORT\n")
            f.write("=" * 60 + "\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            # Status summary
            status_summary = self.get_status_summary()
            f.write("STATUS SUMMARY\n")
            f.write("-" * 20 + "\n")
            for status, count in sorted(status_summary.items()):
                color = self.get_status_color(status)
                f.write(f"{color} {status.replace('_', ' ').title()}: {count}\n")
            f.write("\n")
            
            # Cross-reference matches
            cross_refs = self.get_cross_reference_matches()
            f.write("CROSS-REFERENCE MATCHES\n")
            f.write("-" * 30 + "\n")
            f.write(f"Total cross-references found: {len(cross_refs)}\n\n")
            
            if cross_refs:
                f.write(f"{'Reference':<20} {'ProviderA Num':<15} {'ProviderB Num':<15} {'Confidence':<15} {'Category':<10}\n")
                f.write("-" * 80 + "\n")
                
                for match in cross_refs:
                    provider_a_num = match["provider_a_numeric"] or "N/A"
                    provider_b_num = match["provider_b_numeric"] or "N/A"
                    confidence = match["match_confidence"].replace("_", " ").title()
                    category = match["category"]
                    
                    f.write(f"{match['reference']:<20} {provider_a_num:<15} {provider_b_num:<15} {confidence:<15} {category:<10}\n")
                
                f.write("\n")
            
            # All products status
            all_products = self.get_all_products_status()
            f.write("ALL PRODUCTS STATUS\n")
            f.write("-" * 30 + "\n")
            f.write(f"{'Reference':<20} {'Status':<15} {'ProviderA':<10} {'ProviderB':<10} {'Match':<10} {'Last Seen':<12}\n")
            f.write("-" * 90 + "\n")
            
            for product in all_products:
                color = self.get_status_color(product["status"])
                status_display = f"{color} {product['status'].replace('_', ' ').title()}"
                provider_a_status = "✓" if product["provider_a_ref"] else "✗"
                provider_b_status = "✓" if product["provider_b_ref"] else "✗"
                match_display = product["match_confidence"].replace("_", " ").title()
                last_seen = product["last_seen"] or "Never"
                
                f.write(f"{product['reference']:<20} {status_display:<15} {provider_a_status:<10} {provider_b_status:<10} {match_display:<10} {last_seen:<12}\n")
            
            f.write("\n")
            
            # Reference pattern analysis
            f.write("REFERENCE PATTERN ANALYSIS\n")
            f.write("-" * 30 + "\n")
            
            provider_a_numeric_count = sum(1 for m in self.product_mapping.values() if m["provider_a_numeric"])
            provider_b_numeric_count = sum(1 for m in self.product_mapping.values() if m["provider_b_numeric"])
            both_numeric_count = sum(1 for m in self.product_mapping.values() if m["provider_a_numeric"] and m["provider_b_numeric"])
            
            f.write(f"Products with ProviderA numeric pattern: {provider_a_numeric_count}\n")
            f.write(f"Products with ProviderB numeric pattern: {provider_b_numeric_count}\n")
            f.write(f"Products with both patterns: {both_numeric_count}\n")
            f.write(f"Cross-reference matches: {len(cross_refs)}\n")
        
        logging.info(f"Enhanced unified report generated: {output_file}")
    
    def search_products(self, query: str) -> List[Dict]:
        """Search products by reference or partial match"""
        results = []
        query_lower = query.lower()
        
        for ref, mapping in self.product_mapping.items():
            if (query_lower in ref.lower() or 
                (mapping["provider_a_numeric"] and query_lower in mapping["provider_a_numeric"].lower()) or
                (mapping["provider_b_numeric"] and query_lower in mapping["provider_b_numeric"].lower())):
                results.append({
                    "reference": ref,
                    "status": mapping["status"],
                    "category": mapping["category"],
                    "provider_a_ref": mapping["provider_a_ref"],
                    "provider_b_ref": mapping["provider_b_ref"],
                    "provider_a_numeric": mapping["provider_a_numeric"],
                    "provider_b_numeric": mapping["provider_b_numeric"],
                    "match_confidence": mapping["match_confidence"]
                })
        
        return results
    
    def get_product_status(self, reference: str) -> Optional[Dict]:
        """Get status of a specific product"""
        return self.product_mapping.get(reference)

def create_enhanced_unification_system(base_path: str) -> EnhancedProductUnification:
    """Factory function to create and initialize the enhanced unification system"""
    return EnhancedProductUnification(base_path)
