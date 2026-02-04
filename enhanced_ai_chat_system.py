import os
import json
import logging
import requests
from datetime import datetime
from typing import Dict, List, Optional, Union
import re
from abc import ABC, abstractmethod

class AIModelInterface(ABC):
    """Abstract base class for AI model interfaces"""
    
    @abstractmethod
    def generate_response(self, prompt: str, context: str = "") -> str:
        """Generate AI response from prompt and context"""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if the AI model is available"""
        pass

class OpenAIModel(AIModelInterface):
    """OpenAI GPT model integration"""
    
    def __init__(self, api_key: str, model: str = "gpt-3.5-turbo"):
        self.api_key = api_key
        self.model = model
        self.base_url = "https://api.openai.com/v1/chat/completions"
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
    
    def is_available(self) -> bool:
        """Check if OpenAI API is available"""
        return bool(self.api_key and self.api_key != "YOUR_OPENAI_API_KEY_HERE")
    
    def generate_response(self, prompt: str, context: str = "") -> str:
        """Generate response using OpenAI API"""
        if not self.is_available():
            return "OpenAI API not configured. Please set your API key."
        
        try:
            # Build system message with context
            system_message = f"""You are an AI assistant for product management. You help users with:
- Product stock and pricing information
- System status and health checks
- Product movement tracking
- Provider availability across ProviderA and ProviderB

Current Context: {context}

Provide helpful, accurate responses in a friendly tone. Use emojis and formatting to make responses clear and engaging."""

            messages = [
                {"role": "system", "content": system_message},
                {"role": "user", "content": prompt}
            ]
            
            payload = {
                "model": self.model,
                "messages": messages,
                "max_tokens": 500,
                "temperature": 0.7
            }
            
            response = requests.post(
                self.base_url,
                headers=self.headers,
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                return result["choices"][0]["message"]["content"]
            else:
                logging.error(f"OpenAI API error: {response.status_code} - {response.text}")
                return f"Sorry, I encountered an API error: {response.status_code}"
                
        except Exception as e:
            logging.error(f"OpenAI API request failed: {e}")
            return f"Sorry, I couldn't connect to the AI service: {str(e)}"

class GoogleGeminiModel(AIModelInterface):
    """Google Gemini model integration"""
    
    def __init__(self, api_key: str, model: str = "gemini-1.5-flash"):
        self.api_key = api_key
        self.model = model
        self.base_url = f"https://generativelanguage.googleapis.com/v1/models/{model}:generateContent"
    
    def is_available(self) -> bool:
        """Check if Google Gemini API is available"""
        return bool(self.api_key and self.api_key != "YOUR_GEMINI_API_KEY_HERE")
    
    def generate_response(self, prompt: str, context: str = "") -> str:
        """Generate response using Google Gemini API"""
        if not self.is_available():
            return "Google Gemini API not configured. Please set your API key."
        
        try:
            # Build prompt with context
            full_prompt = f"""Context: You are an AI assistant for product management. {context}

User Question: {prompt}

Please provide a helpful, accurate response about product management, stock levels, pricing, or system status."""

            payload = {
                "contents": [{
                    "parts": [{"text": full_prompt}]
                }],
                "generationConfig": {
                    "temperature": 0.7,
                    "maxOutputTokens": 500
                }
            }
            
            params = {"key": self.api_key}
            response = requests.post(
                self.base_url,
                params=params,
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                return result["candidates"][0]["content"]["parts"][0]["text"]
            else:
                logging.error(f"Gemini API error: {response.status_code} - {response.text}")
                return f"Sorry, I encountered an API error: {response.status_code}"
                
        except Exception as e:
            logging.error(f"Gemini API request failed: {e}")
            return f"Sorry, I couldn't connect to the AI service: {str(e)}"

class LocalLLMModel(AIModelInterface):
    """Local LLM model integration (e.g., Ollama, local models)"""
    
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama2"):
        self.base_url = base_url
        self.model = model
    
    def is_available(self) -> bool:
        """Check if local LLM is available"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def generate_response(self, prompt: str, context: str = "") -> str:
        """Generate response using local LLM"""
        if not self.is_available():
            return "Local LLM not available. Please ensure Ollama or similar service is running."
        
        try:
            full_prompt = f"""Context: You are an AI assistant for product management. {context}

User Question: {prompt}

Please provide a helpful response about product management."""

            payload = {
                "model": self.model,
                "prompt": full_prompt,
                "stream": False
            }
            
            response = requests.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                return result["response"]
            else:
                logging.error(f"Local LLM error: {response.status_code} - {response.text}")
                return f"Sorry, I encountered an error: {response.status_code}"
                
        except Exception as e:
            logging.error(f"Local LLM request failed: {e}")
            return f"Sorry, I couldn't connect to the local AI service: {str(e)}"

class EnhancedAIChatSystem:
    """
    Enhanced AI chat system with real AI model integration.
    Supports OpenAI, Google Gemini, and local LLM models.
    """
    
    def __init__(self, base_path: str, config_file: str = "ai_config.json"):
        self.base_path = base_path
        self.config_file = config_file
        self.chat_history = []
        self.product_data = {}
        self.ai_model = None
        
        # Load configuration and initialize AI model
        self.config = self._load_config()
        self._initialize_ai_model()
        
        # Load existing product data
        self._load_product_data()
        
        logging.info("Enhanced AI Chat System initialized")
    
    def _load_config(self) -> Dict:
        """Load AI configuration from file"""
        default_config = {
            "ai_provider": "openai",  # openai, gemini, local
            "openai_api_key": "YOUR_OPENAI_API_KEY_HERE",
            "openai_model": "gpt-3.5-turbo",
            "gemini_api_key": "YOUR_GEMINI_API_KEY_HERE",
            "local_llm_url": "http://localhost:11434",
            "local_llm_model": "llama2",
            "fallback_to_patterns": True,
            "max_context_length": 2000
        }
        
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    user_config = json.load(f)
                    default_config.update(user_config)
                    logging.info(f"Loaded AI configuration from {self.config_file}")
            else:
                # Create default config file
                with open(self.config_file, 'w') as f:
                    json.dump(default_config, f, indent=2)
                logging.info(f"Created default AI configuration file: {self.config_file}")
                
        except Exception as e:
            logging.error(f"Error loading AI configuration: {e}")
        
        return default_config
    
    def _initialize_ai_model(self):
        """Initialize the appropriate AI model based on configuration"""
        provider = self.config.get("ai_provider", "openai")
        
        if provider == "openai":
            self.ai_model = OpenAIModel(
                self.config.get("openai_api_key"),
                self.config.get("openai_model")
            )
        elif provider == "gemini":
            self.ai_model = GoogleGeminiModel(
                self.config.get("gemini_api_key"),
                self.config.get("gemini_model", "gemini-1.5-flash")
            )
        elif provider == "local":
            self.ai_model = LocalLLMModel(
                self.config.get("local_llm_url"),
                self.config.get("local_llm_model")
            )
        else:
            self.ai_model = None
            logging.warning(f"Unknown AI provider: {provider}")
        
        if self.ai_model and self.ai_model.is_available():
            logging.info(f"AI model {provider} initialized successfully")
        else:
            logging.warning(f"AI model {provider} not available, will use pattern matching")
    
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
    
    def _build_context(self) -> str:
        """Build context string for AI model"""
        context_parts = []
        
        # Add product summary
        total_products = len(self.product_data)
        if total_products > 0:
            available_products = sum(1 for p in self.product_data.values() if p["stock"] > 0)
            context_parts.append(f"Currently tracking {total_products} products ({available_products} available, {total_products - available_products} out of stock)")
            
            # Add sample products (limit to avoid context overflow)
            sample_products = list(self.product_data.items())[:5]
            product_list = []
            for ref, info in sample_products:
                status = "available" if info["stock"] > 0 else "out of stock"
                product_list.append(f"{ref}: {status} (stock: {info['stock']}, provider: {info['provider']})")
            
            context_parts.append(f"Sample products: {', '.join(product_list)}")
        
        # Add system status
        provider_a_path = os.path.join(self.base_path, "ProviderA", "Products")
        provider_b_path = os.path.join(self.base_path, "ProviderB", "Products")
        provider_a_status = "available" if os.path.exists(provider_a_path) else "unavailable"
        provider_b_status = "available" if os.path.exists(provider_b_path) else "unavailable"
        context_parts.append(f"Data sources: ProviderA ({provider_a_status}), ProviderB ({provider_b_status})")
        
        return ". ".join(context_parts)
    
    def process_query(self, user_query: str) -> str:
        """Process user query using AI model or fallback to pattern matching"""
        # Store query in chat history
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        self.chat_history.append({
            "timestamp": timestamp,
            "query": user_query,
            "type": "user"
        })
        
        # Try AI model first
        if self.ai_model and self.ai_model.is_available():
            try:
                context = self._build_context()
                ai_response = self.ai_model.generate_response(user_query, context)
                
                # Store AI response in chat history
                self.chat_history.append({
                    "timestamp": timestamp,
                    "query": ai_response,
                    "type": "ai"
                })
                
                return ai_response
                
            except Exception as e:
                logging.error(f"AI model failed, falling back to pattern matching: {e}")
        
        # Fallback to pattern matching
        fallback_response = self._fallback_response(user_query)
        
        # Store fallback response in chat history
        self.chat_history.append({
            "timestamp": timestamp,
            "query": fallback_response,
            "type": "ai_fallback"
        })
        
        return fallback_response
    
    def _fallback_response(self, query: str) -> str:
        """Fallback response using pattern matching"""
        query_lower = query.lower()
        
        # Simple pattern matching as fallback
        if any(word in query_lower for word in ["hello", "hi", "hey"]):
            return "Hello! I'm your AI assistant for product management. How can I help you today?"
        
        if any(word in query_lower for word in ["help", "what can you do"]):
            return "I can help you with product information, stock levels, pricing, and system status. Try asking me about specific products or use 'help' for more options!"
        
        if any(word in query_lower for word in ["products", "tracking", "tracked"]):
            total_products = len(self.product_data)
            if total_products > 0:
                return f"I'm currently tracking {total_products} products. Would you like to know more about specific products?"
            else:
                return "I'm not currently tracking any products. The product data may need to be refreshed."
        
        return "I'm here to help with product management! Ask me about products, stock levels, or system status."
    
    def update_config(self, new_config: Dict):
        """Update AI configuration"""
        self.config.update(new_config)
        
        # Save to file
        try:
            with open(self.config_file, 'w') as f:
                json.dump(self.config, f, indent=2)
            logging.info("AI configuration updated and saved")
            
            # Reinitialize AI model with new config
            self._initialize_ai_model()
            
        except Exception as e:
            logging.error(f"Error updating AI configuration: {e}")
    
    def get_ai_status(self) -> Dict:
        """Get AI model status and configuration"""
        status = {
            "provider": self.config.get("ai_provider", "none"),
            "configured": bool(self.ai_model and self.ai_model.is_available()),
            "fallback_enabled": self.config.get("fallback_to_patterns", True),
            "total_products": len(self.product_data),
            "chat_history_length": len(self.chat_history)
        }
        
        if self.ai_model:
            status["model_available"] = self.ai_model.is_available()
            status["model_type"] = type(self.ai_model).__name__
        
        return status
    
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
                f.write("Enhanced AI Chat History Export\n")
                f.write("=" * 40 + "\n\n")
                
                for entry in self.chat_history:
                    timestamp = entry["timestamp"]
                    message_type = "👤 User" if entry["type"] == "user" else "🤖 AI"
                    if entry["type"] == "ai_fallback":
                        message_type = "🤖 AI (Fallback)"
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

def create_enhanced_ai_chat_system(base_path: str, config_file: str = "ai_config.json") -> EnhancedAIChatSystem:
    """Factory function to create and initialize the enhanced AI chat system"""
    return EnhancedAIChatSystem(base_path, config_file)
