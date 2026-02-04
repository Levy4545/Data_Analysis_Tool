import os
import csv
from datetime import datetime, timedelta
from typing import Dict, List, Set, Optional
import logging

class LowMovementTracker:
    """
    Tracks products with significant stock movements based on B_database_changelog.csv.
    Identifies products with stock changes > 5 in the last 7 days.
    """
    
    def __init__(self, base_path: str):
        self.base_path = base_path
        self.changelog_path = os.path.join(base_path, "Database", "B_database_changelog.csv")
        self.movement_folder = os.path.join(base_path, "Movement")
        
        # Create Movement folder if it doesn't exist
        os.makedirs(self.movement_folder, exist_ok=True)
        
        # Threshold for significant stock movement
        self.stock_change_threshold = 5
        
        # Days to look back for changes
        self.lookback_days = 7
        
        logging.info(f"Low movement tracker initialized. Changelog: {self.changelog_path}")
        logging.info(f"Movement folder: {self.movement_folder}")
    
    def _parse_date(self, date_str: str) -> datetime:
        """Parse date string from changelog"""
        try:
            return datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            # Try alternative format if needed
            return datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
    
    def _get_recent_changes(self) -> List[Dict]:
        """Get all changes from the last 7 days"""
        if not os.path.exists(self.changelog_path):
            logging.error(f"Changelog file not found: {self.changelog_path}")
            return []
        
        cutoff_date = datetime.now() - timedelta(days=self.lookback_days)
        recent_changes = []
        
        try:
            with open(self.changelog_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                for row in reader:
                    try:
                        event_date = self._parse_date(row['event_date'])
                        
                        # Only include changes from the last 7 days
                        if event_date >= cutoff_date:
                            # Handle stock values that might be text
                            stock_value = row['stock']
                            if stock_value in ['out of stock', 'in stock']:
                                stock_value = 0 if stock_value == 'out of stock' else 1
                            else:
                                try:
                                    stock_value = int(stock_value) if stock_value else 0
                                except ValueError:
                                    stock_value = 0
                            
                            recent_changes.append({
                                'event_id': row['event_id'],
                                'product_id': row['product_id'],
                                'event_type': row['event_type'],
                                'event_date': event_date,
                                'provider': row['provider'],
                                'name': row['name'],
                                'price': float(row['price']) if row['price'] else 0.0,
                                'stock': stock_value,
                                'previous_status': row['previous_status'],
                                'new_status': row['new_status']
                            })
                    except (ValueError, KeyError) as e:
                        logging.warning(f"Error parsing changelog row: {e}")
                        continue
        
        except Exception as e:
            logging.error(f"Error reading changelog: {e}")
            return []
        
        logging.info(f"Found {len(recent_changes)} changes in the last {self.lookback_days} days")
        return recent_changes
    
    def _find_significant_stock_changes(self, changes: List[Dict]) -> List[Dict]:
        """Find products with significant stock changes (> 5)"""
        # Group changes by product_id to track stock movements
        product_changes = {}
        
        for change in changes:
            product_id = change['product_id']
            
            if product_id not in product_changes:
                product_changes[product_id] = {
                    'product_id': product_id,
                    'changes': [],
                    'max_stock': 0,
                    'min_stock': float('inf'),
                    'latest_price': 0.0,
                    'latest_status': '',
                    'latest_date': None
                }
            
            # Track stock values
            stock = change['stock']
            product_changes[product_id]['max_stock'] = max(product_changes[product_id]['max_stock'], stock)
            product_changes[product_id]['min_stock'] = min(product_changes[product_id]['min_stock'], stock)
            
            # Update latest values
            if (product_changes[product_id]['latest_date'] is None or 
                change['event_date'] > product_changes[product_id]['latest_date']):
                product_changes[product_id]['latest_price'] = change['price']
                product_changes[product_id]['latest_status'] = change['new_status']
                product_changes[product_id]['latest_date'] = change['event_date']
            
            product_changes[product_id]['changes'].append(change)
        
        # Find products with significant stock changes
        significant_changes = []
        
        for product_id, data in product_changes.items():
            stock_range = data['max_stock'] - data['min_stock']
            
            if stock_range >= self.stock_change_threshold:
                significant_changes.append({
                    'product_id': product_id,
                    'stock_range': stock_range,
                    'max_stock': data['max_stock'],
                    'min_stock': data['min_stock'],
                    'latest_price': data['latest_price'],
                    'latest_status': data['latest_status'],
                    'latest_date': data['latest_date'],
                    'change_count': len(data['changes'])
                })
        
        # Sort by stock range (highest changes first)
        significant_changes.sort(key=lambda x: x['stock_range'], reverse=True)
        
        logging.info(f"Found {len(significant_changes)} products with significant stock changes (>= {self.stock_change_threshold})")
        return significant_changes
    
    def generate_low_movement_report(self) -> str:
        """Generate low movement report and return the file path"""
        today = datetime.now()
        filename = f"low_movement_{today.strftime('%Y-%m-%d')}.csv"
        filepath = os.path.join(self.movement_folder, filename)
        
        # Get recent changes
        recent_changes = self._get_recent_changes()
        if not recent_changes:
            logging.warning("No recent changes found")
            return filepath
        
        # Find significant stock changes
        significant_changes = self._find_significant_stock_changes(recent_changes)
        
        # Write the report
        try:
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                
                # Write header
                writer.writerow(['ID', 'date', 'stock', 'price', 'status'])
                
                # Write data rows
                for change in significant_changes:
                    writer.writerow([
                        change['product_id'],
                        change['latest_date'].strftime('%Y-%m-%d'),
                        change['max_stock'],  # Use max stock as current stock
                        change['latest_price'],
                        change['latest_status']
                    ])
            
            logging.info(f"Low movement report generated: {filepath}")
            logging.info(f"Report contains {len(significant_changes)} products with significant stock changes")
            
        except Exception as e:
            logging.error(f"Error writing low movement report: {e}")
        
        return filepath
    
    def get_movement_stats(self) -> Dict:
        """Get statistics about stock movements"""
        recent_changes = self._get_recent_changes()
        significant_changes = self._find_significant_stock_changes(recent_changes)
        
        # Calculate statistics
        total_products_changed = len(set(change['product_id'] for change in recent_changes))
        significant_products = len(significant_changes)
        
        # Stock change distribution
        stock_ranges = [change['stock_range'] for change in significant_changes]
        avg_stock_change = sum(stock_ranges) / len(stock_ranges) if stock_ranges else 0
        max_stock_change = max(stock_ranges) if stock_ranges else 0
        
        return {
            'total_products_changed': total_products_changed,
            'significant_products': significant_products,
            'lookback_days': self.lookback_days,
            'stock_threshold': self.stock_change_threshold,
            'avg_stock_change': round(avg_stock_change, 2),
            'max_stock_change': max_stock_change,
            'report_date': datetime.now().strftime('%Y-%m-%d')
        }
    
    def get_latest_report_path(self) -> Optional[str]:
        """Get the path to the most recent low movement report"""
        if not os.path.exists(self.movement_folder):
            return None
        
        # Find the most recent low_movement_*.csv file
        csv_files = [f for f in os.listdir(self.movement_folder) if f.startswith('low_movement_') and f.endswith('.csv')]
        
        if not csv_files:
            return None
        
        # Sort by filename (which includes date) to get the latest
        csv_files.sort(reverse=True)
        return os.path.join(self.movement_folder, csv_files[0])
    
    def read_latest_report(self) -> List[Dict]:
        """Read the latest low movement report"""
        report_path = self.get_latest_report_path()
        
        if not report_path or not os.path.exists(report_path):
            logging.warning("No low movement report found")
            return []
        
        try:
            with open(report_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                return list(reader)
        except Exception as e:
            logging.error(f"Error reading latest report: {e}")
            return []

def create_low_movement_tracker(base_path: str) -> LowMovementTracker:
    """Factory function to create and initialize the low movement tracker"""
    return LowMovementTracker(base_path)
