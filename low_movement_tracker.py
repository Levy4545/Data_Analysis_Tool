import os
import json
from datetime import datetime, timedelta
from typing import Dict, List, Set, Optional
import logging

class LowMovementTracker:
    """
    Tracks products with low movement and provides exclusion functionality.
    Identifies stagnant products that haven't changed for extended periods.
    """
    
    def __init__(self, base_path: str, tracking_file: str = "low_movement_tracking.json"):
        self.base_path = base_path
        self.tracking_file = os.path.join(base_path, tracking_file)
        self.stagnant_threshold = 7  # Days without changes
        self.exclusion_threshold = 14  # Days to exclude from daily monitoring
        
        # Load existing tracking data
        self.tracking_data = self._load_tracking_data()
        
        # Products to exclude from daily monitoring
        self.excluded_products = self._get_excluded_products()
        
        logging.info(f"Low movement tracker initialized. Tracking {len(self.tracking_data)} products")
    
    def _load_tracking_data(self) -> Dict:
        """Load existing tracking data from file"""
        if os.path.exists(self.tracking_file):
            try:
                with open(self.tracking_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    logging.info(f"Loaded tracking data for {len(data)} products")
                    return data
            except Exception as e:
                logging.error(f"Error loading tracking data: {e}")
                return {}
        return {}
    
    def _save_tracking_data(self):
        """Save tracking data to file"""
        try:
            os.makedirs(os.path.dirname(self.tracking_file), exist_ok=True)
            with open(self.tracking_file, 'w', encoding='utf-8') as f:
                json.dump(self.tracking_data, f, indent=2, ensure_ascii=False)
            logging.info("Tracking data saved")
        except Exception as e:
            logging.error(f"Error saving tracking data: {e}")
    
    def refresh_data(self):
        """Refresh tracking data and recalculate exclusions"""
        # Reload tracking data
        self.tracking_data = self._load_tracking_data()
        
        # Recalculate excluded products
        self.excluded_products = self._get_excluded_products()
        
        logging.info("Low movement tracking data refreshed")
    
    def _get_excluded_products(self) -> Set[str]:
        """Get products that should be excluded from daily monitoring"""
        excluded = set()
        today = datetime.now()
        
        for ref, data in self.tracking_data.items():
            if "last_change" in data:
                last_change = datetime.strptime(data["last_change"], "%Y-%m-%d")
                days_since_change = (today - last_change).days
                
                if days_since_change >= self.exclusion_threshold:
                    excluded.add(ref)
        
        logging.info(f"Identified {len(excluded)} products for exclusion")
        return excluded
    
    def update_product_status(self, reference: str, current_stock: int, current_price: float, 
                            is_critical: bool = False):
        """Update tracking for a specific product"""
        today = datetime.now().strftime("%Y-%m-%d")
        
        if reference not in self.tracking_data:
            # New product
            self.tracking_data[reference] = {
                "first_seen": today,
                "last_change": today,
                "last_stock": current_stock,
                "last_price": current_price,
                "change_count": 0,
                "is_critical": is_critical,
                "excluded": False
            }
        else:
            # Existing product - check for changes
            data = self.tracking_data[reference]
            has_changed = False
            
            # Check stock change
            if data["last_stock"] != current_stock:
                has_changed = True
                data["last_stock"] = current_stock
            
            # Check price change
            if abs(data["last_price"] - current_price) > 0.01:  # Allow for small rounding differences
                has_changed = True
                data["last_price"] = current_price
            
            if has_changed:
                data["last_change"] = today
                data["change_count"] += 1
                data["excluded"] = False  # Reset exclusion if product changed
                
                # Remove from excluded set if it was there
                if reference in self.excluded_products:
                    self.excluded_products.remove(reference)
                    logging.info(f"Product {reference} reactivated due to changes")
        
        # Update exclusion status
        if reference in self.tracking_data:
            last_change = datetime.strptime(self.tracking_data[reference]["last_change"], "%Y-%m-%d")
            days_since_change = (datetime.now() - last_change).days
            
            if days_since_change >= self.exclusion_threshold:
                self.tracking_data[reference]["excluded"] = True
                if reference not in self.excluded_products:
                    self.excluded_products.add(reference)
                    logging.info(f"Product {reference} marked for exclusion")
    
    def get_stagnant_products(self, days_threshold: Optional[int] = None) -> List[Dict]:
        """Get products that haven't changed for the specified number of days"""
        if days_threshold is None:
            days_threshold = self.stagnant_threshold
        
        stagnant_products = []
        today = datetime.now()
        
        for ref, data in self.tracking_data.items():
            if "last_change" in data:
                last_change = datetime.strptime(data["last_change"], "%Y-%m-%d")
                days_since_change = (today - last_change).days
                
                if days_since_change >= days_threshold:
                    stagnant_products.append({
                        "reference": ref,
                        "days_since_change": days_since_change,
                        "last_stock": data["last_stock"],
                        "last_price": data["last_price"],
                        "change_count": data.get("change_count", 0),
                        "is_critical": data.get("is_critical", False),
                        "excluded": data.get("excluded", False)
                    })
        
        # Sort by days since change (most stagnant first)
        stagnant_products.sort(key=lambda x: x["days_since_change"], reverse=True)
        
        return stagnant_products
    
    def get_excluded_products(self) -> Set[str]:
        """Get set of products currently excluded from daily monitoring"""
        return self.excluded_products.copy()
    
    def force_exclude_product(self, reference: str, reason: str = ""):
        """Manually exclude a product from daily monitoring"""
        if reference in self.tracking_data:
            self.tracking_data[reference]["excluded"] = True
            self.tracking_data[reference]["exclusion_reason"] = reason
            self.tracking_data[reference]["exclusion_date"] = datetime.now().strftime("%Y-%m-%d")
            self.excluded_products.add(reference)
            logging.info(f"Product {reference} manually excluded: {reason}")
        else:
            logging.warning(f"Cannot exclude unknown product: {reference}")
    
    def force_include_product(self, reference: str, reason: str = ""):
        """Manually include a product back in daily monitoring"""
        if reference in self.tracking_data:
            self.tracking_data[reference]["excluded"] = False
            if "exclusion_reason" in self.tracking_data[reference]:
                del self.tracking_data[reference]["exclusion_reason"]
            if "exclusion_date" in self.tracking_data[reference]:
                del self.tracking_data[reference]["exclusion_date"]
            
            if reference in self.excluded_products:
                self.excluded_products.remove(reference)
                logging.info(f"Product {reference} manually included: {reason}")
        else:
            logging.warning(f"Cannot include unknown product: {reference}")
    
    def generate_stagnant_report(self, output_file: str):
        """Generate a report of stagnant products"""
        logging.info(f"Generating stagnant products report: {output_file}")
        
        stagnant_products = self.get_stagnant_products()
        excluded_products = self.get_excluded_products()
        
        with open(output_file, "w", encoding="utf-8") as f:
            f.write("STAGNANT PRODUCTS REPORT\n")
            f.write("=" * 40 + "\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Stagnant threshold: {self.stagnant_threshold} days\n")
            f.write(f"Exclusion threshold: {self.exclusion_threshold} days\n\n")
            
            # Summary
            f.write("SUMMARY\n")
            f.write("-" * 20 + "\n")
            f.write(f"Total tracked products: {len(self.tracking_data)}\n")
            f.write(f"Stagnant products: {len(stagnant_products)}\n")
            f.write(f"Excluded products: {len(excluded_products)}\n\n")
            
            # Stagnant products
            if stagnant_products:
                f.write("STAGNANT PRODUCTS\n")
                f.write("-" * 30 + "\n")
                f.write(f"{'Reference':<20} {'Days':<6} {'Stock':<8} {'Price':<10} {'Changes':<8} {'Critical':<9} {'Excluded':<9}\n")
                f.write("-" * 80 + "\n")
                
                for product in stagnant_products:
                    critical_mark = "✓" if product["is_critical"] else "✗"
                    excluded_mark = "✓" if product["excluded"] else "✗"
                    
                    f.write(f"{product['reference']:<20} {product['days_since_change']:<6} "
                           f"{product['last_stock']:<8} {product['last_price']:<10.2f} "
                           f"{product['change_count']:<8} {critical_mark:<9} {excluded_mark:<9}\n")
                
                f.write("\n")
            else:
                f.write("No stagnant products found.\n\n")
            
            # Excluded products
            if excluded_products:
                f.write("EXCLUDED PRODUCTS\n")
                f.write("-" * 30 + "\n")
                for ref in sorted(excluded_products):
                    data = self.tracking_data.get(ref, {})
                    reason = data.get("exclusion_reason", "Automatic (threshold exceeded)")
                    exclusion_date = data.get("exclusion_date", "Unknown")
                    
                    f.write(f"{ref}: {reason} (since {exclusion_date})\n")
                
                f.write("\n")
            else:
                f.write("No excluded products.\n\n")
            
            # Recommendations
            f.write("RECOMMENDATIONS\n")
            f.write("-" * 20 + "\n")
            if stagnant_products:
                f.write("Consider reviewing stagnant products for:\n")
                f.write("- Discontinuation\n")
                f.write("- Price updates\n")
                f.write("- Stock replenishment\n")
                f.write("- Supplier changes\n\n")
            
            if excluded_products:
                f.write("Excluded products are not monitored daily.\n")
                f.write("Consider periodic reviews (weekly/monthly) for these products.\n")
        
        logging.info(f"Stagnant products report generated: {output_file}")
    
    def cleanup_old_data(self, max_age_days: int = 365):
        """Remove tracking data older than specified days"""
        today = datetime.now()
        removed_count = 0
        
        refs_to_remove = []
        for ref, data in self.tracking_data.items():
            if "first_seen" in data:
                first_seen = datetime.strptime(data["first_seen"], "%Y-%m-%d")
                age_days = (today - first_seen).days
                
                if age_days > max_age_days:
                    refs_to_remove.append(ref)
        
        for ref in refs_to_remove:
            del self.tracking_data[ref]
            if ref in self.excluded_products:
                self.excluded_products.remove(ref)
            removed_count += 1
        
        if removed_count > 0:
            logging.info(f"Cleaned up {removed_count} old tracking records")
            self._save_tracking_data()
    
    def get_tracking_stats(self) -> Dict:
        """Get statistics about the tracking system"""
        total_products = len(self.tracking_data)
        excluded_products = len(self.excluded_products)
        stagnant_products = len(self.get_stagnant_products())
        critical_products = sum(1 for data in self.tracking_data.values() if data.get("is_critical", False))
        
        # Calculate average days since change
        total_days = 0
        products_with_changes = 0
        for data in self.tracking_data.values():
            if "last_change" in data:
                last_change = datetime.strptime(data["last_change"], "%Y-%m-%d")
                days_since_change = (datetime.now() - last_change).days
                total_days += days_since_change
                products_with_changes += 1
        
        avg_days_since_change = total_days / products_with_changes if products_with_changes > 0 else 0
        
        return {
            "total_products": total_products,
            "excluded_products": excluded_products,
            "stagnant_products": stagnant_products,
            "critical_products": critical_products,
            "active_products": total_products - excluded_products,
            "avg_days_since_change": round(avg_days_since_change, 1)
        }
    
    def save_and_close(self):
        """Save tracking data and cleanup"""
        self._save_tracking_data()
        logging.info("Low movement tracker saved and closed")

def create_low_movement_tracker(base_path: str) -> LowMovementTracker:
    """Factory function to create and initialize the low movement tracker"""
    return LowMovementTracker(base_path)
