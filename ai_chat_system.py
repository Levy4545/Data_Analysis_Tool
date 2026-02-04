import os
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional
import re

class AIChatSystem:
    """
    Simple AI chat system for product management assistance.
    Provides intelligent responses based on product data and user queries.
    """
    
    def __init__(self, base_path: str):
        self.base_path = base_path
        self.chat_history = []
        self.product_data = {}
        self.response_patterns = self._load_response_patterns()
        
        # Load existing product data
        self._load_product_data()
        
        logging.info("AI Chat System initialized")
    
    def _load_response_patterns(self) -> Dict:
        """Load predefined response patterns for common queries"""
        return {
            "stock_query": {
                "patterns": [
                    r"stock.*(\w+)",
                    r"(\w+).*stock",
                    r"how many.*(\w+)",
                    r"(\w+).*available"
                ],
                "response_template": "The stock level for {product} is {stock} units."
            },
            "price_query": {
                "patterns": [
                    r"price.*(\w+)",
                    r"(\w+).*price",
                    r"cost.*(\w+)",
                    r"(\w+).*cost"
                ],
                "response_template": "The price for {product} is {price} RON."
            },
            "status_query": {
                "patterns": [
                    r"status.*(\w+)",
                    r"(\w+).*status",
                    r"available.*(\w+)",
                    r"(\w+).*available"
                ],
                "response_template": "Product {product} is currently {status}."
            },
            "provider_query": {
                "patterns": [
                    r"provider.*(\w+)",
                    r"(\w+).*provider",
                    r"where.*(\w+)",
                    r"(\w+).*from"
                ],
                "response_template": "Product {product} is available from: {providers}."
            },
            "movement_query": {
                "patterns": [
                    r"movement.*(\w+)",
                    r"(\w+).*movement",
                    r"stagnant.*(\w+)",
                    r"(\w+).*stagnant"
                ],
                "response_template": "Product {product} has been stagnant for {days} days."
            },
            "tracking_query": {
                "patterns": [
                    r"which.*products.*tracking",
                    r"what.*products.*tracking",
                    r"show.*tracked.*products",
                    r"list.*products.*tracking",
                    r"how many.*products.*tracking"
                ],
                "response_template": "tracking_products"
            }
        }
    
    def _load_product_data(self):
        """Load product data from various sources"""
        try:
            # Load from ProviderA products
            provider_a_path = os.path.join(self.base_path, "ProviderA", "Products")
            if os.path.exists(provider_a_path):
                latest_provider_a = self._get_latest_file(provider_a_path, "product_")
                if latest_provider_a:
                    self.product_data.update(self._parse_product_file(latest_provider_a, "ProviderA"))
            
            # Load from ProviderB products
            provider_b_path = os.path.join(self.base_path, "ProviderB", "Products")
            if os.path.exists(provider_b_path):
                latest_provider_b = self._get_latest_file(provider_b_path, "product_")
                if latest_provider_b:
                    self.product_data.update(self._parse_product_file(latest_provider_b, "ProviderB"))
            
            logging.info(f"Loaded product data for {len(self.product_data)} products")
            
        except Exception as e:
            logging.error(f"Error loading product data: {e}")
    
    def _get_latest_file(self, folder_path: str, prefix: str) -> Optional[str]:
        """Get the latest file with given prefix"""
        try:
            files = [f for f in os.listdir(folder_path) if f.startswith(prefix)]
            if files:
                latest_file = max(files, key=lambda x: os.path.getctime(os.path.join(folder_path, x)))
                # Return full path, not just filename
                return os.path.join(folder_path, latest_file)
        except Exception as e:
            logging.error(f"Error getting latest file: {e}")
        return None
    
    def _parse_product_file(self, file_path: str, provider: str) -> Dict:
        """Parse product file and extract relevant information"""
        products = {}
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                current_ref = None
                current_stock = None
                current_price = None
                
                for line in f:
                    line = line.strip()
                    
                    if line.startswith("Reference:"):
                        current_ref = line.split("Reference:")[1].strip()
                    elif line.startswith("Stock:"):
                        stock_str = line.split("Stock:")[1].strip()
                        try:
                            current_stock = int(re.sub(r"\D", "", stock_str))
                        except ValueError:
                            current_stock = 0
                    elif line.startswith("Price:"):
                        price_str = line.split("Price:")[1].strip()
                        try:
                            current_price = float(re.sub(r"[^\d,]", "", price_str).replace(",", "."))
                        except ValueError:
                            current_price = 0.0
                        
                        # Store complete product info
                        if current_ref and current_stock is not None and current_price is not None:
                            products[current_ref] = {
                                "provider": provider,
                                "stock": current_stock,
                                "price": current_price,
                                "last_updated": datetime.now().strftime('%Y-%m-%d')
                            }
                            current_ref = current_stock = current_price = None
                            
        except Exception as e:
            logging.error(f"Error parsing product file {file_path}: {e}")
        
        return products
    
    def process_query(self, user_query: str) -> str:
        """Process user query and generate intelligent response"""
        # Store query in chat history
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        self.chat_history.append({
            "timestamp": timestamp,
            "query": user_query,
            "type": "user"
        })
        
        # Analyze query and generate response
        response = self._generate_response(user_query)
        
        # Store response in chat history
        self.chat_history.append({
            "timestamp": timestamp,
            "query": response,
            "type": "ai"
        })
        
        return response
    
    def _generate_response(self, query: str) -> str:
        """Generate intelligent response based on query analysis"""
        query_lower = query.lower()
        
        # Check for greeting patterns
        if any(word in query_lower for word in ["hello", "hi", "hey", "good morning", "good afternoon"]):
            return self._generate_greeting()
        
        # Check for help patterns
        if any(word in query_lower for word in ["help", "what can you do", "assist", "support"]):
            return self._generate_help_response()
        
        # Check for specific product queries
        for query_type, pattern_data in self.response_patterns.items():
            for pattern in pattern_data["patterns"]:
                match = re.search(pattern, query_lower)
                if match:
                    if query_type == "tracking_query":
                        return self._generate_tracking_response()
                    else:
                        product_ref = match.group(1).upper()
                        return self._generate_product_response(query_type, product_ref, pattern_data)
        
        # Check for general product information
        if any(word in query_lower for word in ["products", "inventory", "catalog"]):
            return self._generate_general_product_info()
        
        # Check for system status
        if any(word in query_lower for word in ["status", "system", "health", "overview"]):
            return self._generate_system_status()
        
        # Default response
        return self._generate_default_response(query)
    
    def _generate_greeting(self) -> str:
        """Generate a greeting response"""
        hour = datetime.now().hour
        if 5 <= hour < 12:
            greeting = "Good morning"
        elif 12 <= hour < 17:
            greeting = "Good afternoon"
        else:
            greeting = "Good evening"
        
        return f"{greeting}! I'm your AI assistant for product management. How can I help you today?"
    
    def _generate_help_response(self) -> str:
        """Generate help information"""
        return """I can help you with:

📊 **Product Information:**
- Stock levels and availability
- Pricing information
- Product status across providers
- Movement tracking data

🔍 **Queries I can handle:**
- "What's the stock for [product]?"
- "What's the price of [product]?"
- "Is [product] available?"
- "Show me stagnant products"
- "System status overview"

💡 **Tips:**
- Use specific product references for best results
- Ask about system health for overview
- I can track product movements and provider status

What would you like to know?"""
    
    def _generate_product_response(self, query_type: str, product_ref: str, pattern_data: Dict) -> str:
        """Generate response for specific product queries"""
        if product_ref not in self.product_data:
            return f"I couldn't find information for product {product_ref}. Please check the reference number or ask me to show available products."
        
        product_info = self.product_data[product_ref]
        
        if query_type == "stock_query":
            return pattern_data["response_template"].format(
                product=product_ref,
                stock=product_info["stock"]
            )
        elif query_type == "price_query":
            return pattern_data["response_template"].format(
                product=product_ref,
                price=product_info["price"]
            )
        elif query_type == "status_query":
            status = "available" if product_info["stock"] > 0 else "out of stock"
            return pattern_data["response_template"].format(
                product=product_ref,
                status=status
            )
        elif query_type == "provider_query":
            return pattern_data["response_template"].format(
                product=product_ref,
                providers=product_info["provider"]
            )
        
        return f"Here's what I found for {product_ref}: Stock: {product_info['stock']}, Price: {product_info['price']} RON, Provider: {product_info['provider']}"
    
    def _generate_tracking_response(self) -> str:
        """Generate response for tracking queries"""
        total_products = len(self.product_data)
        
        if total_products == 0:
            return "I'm not currently tracking any products. The product data may need to be refreshed."
        
        # Get list of tracked products
        product_list = []
        for ref, info in self.product_data.items():
            status = "🟢 Available" if info["stock"] > 0 else "🔴 Out of Stock"
            product_list.append(f"• {ref}: {status} (Stock: {info['stock']}, Provider: {info['provider']})")
        
        response = f"📊 **Currently Tracking {total_products} Products:**\n\n"
        response += "\n".join(product_list)
        response += f"\n\nTotal Products: {total_products}"
        
        return response
    
    def _generate_general_product_info(self) -> str:
        """Generate general product information"""
        total_products = len(self.product_data)
        available_products = sum(1 for p in self.product_data.values() if p["stock"] > 0)
        out_of_stock = total_products - available_products
        
        return f"""📊 **Product Overview:**

Total Products: {total_products}
Available: {available_products} 🟢
Out of Stock: {out_of_stock} 🔴

Top providers: {', '.join(set(p['provider'] for p in self.product_data.values()))}

Ask me about specific products or use "help" for more options!"""
    
    def _generate_system_status(self) -> str:
        """Generate system status overview"""
        try:
            # Check file system health
            provider_a_path = os.path.join(self.base_path, "ProviderA", "Products")
            provider_b_path = os.path.join(self.base_path, "ProviderB", "Products")
            
            provider_a_status = "✅" if os.path.exists(provider_a_path) else "❌"
            provider_b_status = "✅" if os.path.exists(provider_b_path) else "❌"
            
            return f"""🖥️ **System Status:**

Data Sources:
- ProviderA Products: {provider_a_status}
- ProviderB Products: {provider_b_status}

Product Data:
- Total Products: {len(self.product_data)}
- Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Chat System:
- Chat History: {len(self.chat_history)} messages
- System Health: ✅ Operational

Everything looks good! 🚀"""
            
        except Exception as e:
            return f"⚠️ **System Status Error:** {str(e)}"
    
    def _generate_default_response(self, query: str) -> str:
        """Generate default response for unrecognized queries"""
        return f"""I'm not sure I understood "{query}". 

Try asking me about:
• Specific products (e.g., "What's the stock for ABC123?")
• System status ("Show me system overview")
• Available features ("What can you do?")

Or type "help" for a complete guide! 🤖"""
    
    def get_chat_history(self) -> List[Dict]:
        """Get chat history"""
        return self.chat_history.copy()
    
    def clear_chat_history(self):
        """Clear chat history"""
        self.chat_history.clear()
        logging.info("Chat history cleared")
    
    def export_chat_history(self, output_file: str):
        """Export chat history to file"""
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write("AI Chat History Export\n")
                f.write("=" * 30 + "\n\n")
                
                for entry in self.chat_history:
                    timestamp = entry["timestamp"]
                    message_type = "👤 User" if entry["type"] == "user" else "🤖 AI"
                    message = entry["query"]
                    
                    f.write(f"[{timestamp}] {message_type}:\n{message}\n\n")
            
            logging.info(f"Chat history exported to {output_file}")
            
        except Exception as e:
            logging.error(f"Error exporting chat history: {e}")
    
    def refresh_product_data(self):
        """Refresh product data from files"""
        self._load_product_data()
        logging.info("Product data refreshed")
        return f"Product data refreshed! Now tracking {len(self.product_data)} products."
    
    def get_ai_status(self) -> Dict:
        """Get AI system status information"""
        return {
            "provider": "Pattern-based AI",
            "configured": hasattr(self, 'product_data') and len(self.product_data) > 0,
            "total_products": len(self.product_data) if hasattr(self, 'product_data') else 0,
            "chat_history_length": len(self.chat_history) if hasattr(self, 'response_patterns') else 0,
            "response_patterns": len(self.response_patterns) if hasattr(self, 'response_patterns') else 0
        }

def create_ai_chat_system(base_path: str) -> AIChatSystem:
    """Factory function to create and initialize the AI chat system"""
    return AIChatSystem(base_path)
