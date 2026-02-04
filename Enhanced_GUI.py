import customtkinter as ctk
from tkinter import filedialog, messagebox, ttk
import os
import threading
from datetime import datetime, timedelta
import logging
import csv
import re
import json
from collections import defaultdict

# Import our new modules
from product_unification import create_unification_system
from low_movement_tracker_new import create_low_movement_tracker

# Setup file logging
def setup_debug_logging():
    """Setup debug logging to file with hour-based naming"""
    try:
        # Create logs directory if it doesn't exist
        logs_dir = os.path.join(os.path.dirname(__file__), "logs")
        if not os.path.exists(logs_dir):
            os.makedirs(logs_dir)
        
        # Generate filename with current hour
        current_hour = datetime.now().strftime("%Y%m%d_%H")
        log_filename = os.path.join(logs_dir, f"debug_{current_hour}.txt")
        
        # Configure logging
        logging.basicConfig(
            level=logging.DEBUG,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_filename, encoding='utf-8'),
                logging.StreamHandler()  # Also log to console
            ]
        )
        
        logging.info(f"Debug logging started - Log file: {log_filename}")
        return log_filename
        
    except Exception as e:
        logging.debug(f"Failed to setup debug logging: {e}")
        return None

# Initialize debug logging
debug_log_file = setup_debug_logging()

class EnhancedDataManager:
    """
    Enhanced GUI for the Data Manager with product unification and low movement tracking.
    """
    
    def __init__(self):
        self.base_path = os.path.expanduser("~/Desktop/Extracted")
        self.unification_system = None
        self.low_movement_tracker = None
        self.provider_b_migration_completed = False
        
        # Initialize the main window
        self.setup_main_window()
        self.setup_widgets()
        self.initialize_systems()
    
    def setup_main_window(self):
        """Setup the main window configuration with responsive sizing"""
        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("blue")
        
        self.root = ctk.CTk()
        self.root.title("Enhanced Data Manager - Database & Tracking")
        
        # Get screen dimensions for responsive sizing
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        
        # Calculate responsive window size (80% of screen, with limits)
        window_width = max(800, min(1600, int(screen_width * 0.8)))
        # For high-resolution displays, use a more reasonable default height
        if screen_height >= 1440:
            window_height = max(600, min(1200, int(screen_height * 0.6)))  # 60% instead of 80%
        else:
            window_height = max(600, min(1000, int(screen_height * 0.8)))
        
        # Center the window on screen
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        
        self.root.geometry(f"{window_width}x{window_height}+{x}+{y}")
        self.root.minsize(800, 600)
        self.root.configure(bg="black")
        
        # Wait for window to be created and get actual dimensions
        self.root.update()
        
        # Store actual dimensions for responsive calculations (after DPI scaling)
        self.window_width = self.root.winfo_width()
        self.window_height = self.root.winfo_height()
        self.screen_width = screen_width
        self.screen_height = screen_height
        
        # Log initial window setup
        logging.debug(f"🚀 WINDOW INITIALIZATION:")
        logging.debug(f"   Screen resolution: {screen_width}x{screen_height}")
        logging.debug(f"   Calculated window size: {window_width}x{window_height}")
        logging.debug(f"   Actual window size: {self.window_width}x{self.window_height}")
        logging.debug(f"   DPI scaling factor: {self.window_width/window_width:.2f}x{self.window_height/window_height:.2f}")
        
        # Configure grid layout
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        
        # Bind resize event for dynamic adjustments
        self.root.bind('<Configure>', self.on_window_resize)
        
        # Add keyboard shortcuts for window management
        self.root.bind('<F11>', self.toggle_fullscreen)
        self.root.bind('<Escape>', self.exit_fullscreen)
        self.root.bind('<Control-plus>', self.increase_font_size)
        self.root.bind('<Control-minus>', self.decrease_font_size)
    
    def on_window_resize(self, event):
        """Handle window resize events for responsive adjustments"""
        if event.widget == self.root:
            # Update stored dimensions
            self.window_width = event.width
            self.window_height = event.height
            
            # Log resize event (disabled)
            # logging.debug(f"🔄 WINDOW RESIZE EVENT:")
            # logging.debug(f"   Event dimensions: {event.width}x{event.height}")
            # logging.debug(f"   Stored dimensions: {self.window_width}x{self.window_height}")
            
            # Force update of all scrollable frames to new size
            self.update_scrollable_frames()
            
            # Update text widget heights based on new window size
            self.update_text_widget_heights()
            
            # Force a complete refresh of the layout
            self.root.after(10, self.refresh_layout)
    
    def get_responsive_height(self, base_height=400):
        """Calculate responsive height based on actual window size"""
        # Use 90% of available window height for better space utilization
        available_height = self.window_height - 90  # Account for title, tabs, buttons (no status bar)
        
        # Always use the actual window height, not screen resolution
        responsive_height = max(300, int(available_height * 0.90))
        
        # Log height calculation (disabled)
        # logging.debug(f"📐 RESPONSIVE HEIGHT CALCULATION:")
        # logging.debug(f"   Window height: {self.window_height}")
        # logging.debug(f"   Available height: {available_height} (window - 120)")
        # logging.debug(f"   Responsive height: {responsive_height} (90% of available)")
        
        return responsive_height
    
    def get_screen_category(self):
        """Determine screen category for responsive adjustments"""
        if self.screen_height >= 1440:  # High resolution (1440p, 1600p, 4K)
            return "high_res"
        elif self.screen_height >= 1080:  # Full HD
            return "full_hd"
        elif self.screen_height >= 768:  # HD
            return "hd"
        else:  # Lower resolution
            return "low_res"
    
    def get_responsive_font_size(self, base_size=12):
        """Get responsive font size based on screen resolution"""
        screen_category = self.get_screen_category()
        
        if screen_category == "high_res":
            return max(10, int(base_size * 1.2))  # Slightly larger for high-res
        elif screen_category == "full_hd":
            return base_size
        elif screen_category == "hd":
            return max(9, int(base_size * 0.9))  # Slightly smaller for HD
        else:  # low_res
            return max(8, int(base_size * 0.8))  # Smaller for low-res
    
    def toggle_fullscreen(self, event=None):
        """Toggle fullscreen mode"""
        self.root.attributes('-fullscreen', not self.root.attributes('-fullscreen'))
    
    def exit_fullscreen(self, event=None):
        """Exit fullscreen mode"""
        self.root.attributes('-fullscreen', False)
    
    def increase_font_size(self, event=None):
        """Increase font size for better readability"""
        # This would require updating all text widgets - placeholder for now
        pass
    
    def decrease_font_size(self, event=None):
        """Decrease font size for more content visibility"""
        # This would require updating all text widgets - placeholder for now
        pass
    
    def log_scrollable_frame_size(self, frame_name, frame):
        """Log the size of a scrollable frame for debugging"""
        try:
            if frame and frame.winfo_exists():
                width = frame.winfo_width()
                height = frame.winfo_height()
                req_width = frame.winfo_reqwidth()
                req_height = frame.winfo_reqheight()
                # logging.debug(f"📊 {frame_name} SCROLLABLE FRAME:")
                # logging.debug(f"   Current size: {width}x{height}")
                # logging.debug(f"   Required size: {req_width}x{req_height}")
                
                # Try to get pack info, but handle the error gracefully
                try:
                    pack_info = frame.pack_info()
                    # logging.debug(f"   Pack info: {pack_info}")
                except:
                    # logging.debug(f"   Pack info: Not available (using pack layout)")
                    pass
        except Exception as e:
            logging.debug(f"❌ Error logging {frame_name} frame size: {e}")
    
    def ensure_proper_sizing(self):
        """Ensure all scrollable frames are properly sized"""
        try:
            # logging.debug(f"🎯 ENSURING PROPER SIZING:")
            # logging.debug(f"   Initial window size: {self.window_width}x{self.window_height}")
            
            # Force update of all widgets
            self.root.update_idletasks()
            
            # Update tabview if it exists
            if hasattr(self, 'tabview'):
                self.tabview.update_idletasks()
                tabview_size = f"{self.tabview.winfo_width()}x{self.tabview.winfo_height()}"
                # logging.debug(f"   Tabview size: {tabview_size}")
                
            # Force update of scrollable frames
            self.update_scrollable_frames()
            
            # logging.debug(f"✅ Proper sizing complete!")
                
        except Exception as e:
            logging.debug(f"❌ Error ensuring proper sizing: {e}")
            pass
    
    def refresh_layout(self):
        """Refresh the entire layout to ensure proper sizing"""
        try:
            # Force update of all widgets
            self.root.update_idletasks()
            
            # logging.debug(f"🔄 LAYOUT REFRESH:")
            # logging.debug(f"   Window size: {self.window_width}x{self.window_height}")
            
            # Update tabview if it exists
            if hasattr(self, 'tabview'):
                self.tabview.update_idletasks()
                tabview_size = f"{self.tabview.winfo_width()}x{self.tabview.winfo_height()}"
                # logging.debug(f"   Tabview size: {tabview_size}")
                
        except Exception as e:
            logging.debug(f"❌ Error refreshing layout: {e}")
            pass
    
    def update_scrollable_frames(self):
        """Update all scrollable frames to respond to window resizing"""
        try:
            # Force update of the main window to ensure proper sizing
            self.root.update_idletasks()
            
            # Calculate the available height (no status bar anymore)
            # Title bar: ~60px, Padding: ~20px
            available_height = self.window_height - 80
            
            # logging.debug(f"📏 SCROLLABLE FRAMES UPDATE:")
            # logging.debug(f"   Window size: {self.window_width}x{self.window_height}")
            # logging.debug(f"   Available height: {available_height}px")
            
            # Update scrollable frames if they exist - use direct configuration
            if hasattr(self, 'data_scrollable_frame'):
                # Force height by unpacking and repacking with new height
                self.data_scrollable_frame.pack_forget()
                self.data_scrollable_frame.configure(height=available_height)
                self.data_scrollable_frame.pack(fill="both", expand=True, padx=10, pady=10)
                self.data_scrollable_frame.update_idletasks()
                data_size = f"{self.data_scrollable_frame.winfo_width()}x{self.data_scrollable_frame.winfo_height()}"
                # logging.debug(f"   Data scrollable frame: {data_size}")
                
            if hasattr(self, 'unification_scrollable_frame'):
                # Force height by unpacking and repacking with new height
                self.unification_scrollable_frame.pack_forget()
                self.unification_scrollable_frame.configure(height=available_height)
                self.unification_scrollable_frame.pack(fill="both", expand=True, padx=10, pady=10)
                self.unification_scrollable_frame.update_idletasks()
                db_size = f"{self.unification_scrollable_frame.winfo_width()}x{self.unification_scrollable_frame.winfo_height()}"
                # logging.debug(f"   Database scrollable frame: {db_size}")
                
            if hasattr(self, 'tracking_scrollable_frame'):
                # Force height by unpacking and repacking with new height
                self.tracking_scrollable_frame.pack_forget()
                self.tracking_scrollable_frame.configure(height=available_height)
                self.tracking_scrollable_frame.pack(fill="both", expand=True, padx=10, pady=10)
                self.tracking_scrollable_frame.update_idletasks()
                track_size = f"{self.tracking_scrollable_frame.winfo_width()}x{self.tracking_scrollable_frame.winfo_height()}"
                # logging.debug(f"   Tracking scrollable frame: {track_size}")
                
            if hasattr(self, 'listed_products_scrollable_frame'):
                # Force height by unpacking and repacking with new height
                self.listed_products_scrollable_frame.pack_forget()
                self.listed_products_scrollable_frame.configure(height=available_height)
                self.listed_products_scrollable_frame.pack(fill="both", expand=True, padx=10, pady=10)
                self.listed_products_scrollable_frame.update_idletasks()
                listed_size = f"{self.listed_products_scrollable_frame.winfo_width()}x{self.listed_products_scrollable_frame.winfo_height()}"
                # logging.debug(f"   Listed Products scrollable frame: {listed_size}")
                
        except Exception as e:
            logging.debug(f"❌ Error updating scrollable frames: {e}")
            pass
    
    def update_text_widget_heights(self):
        """Update all text widget heights to be responsive"""
        try:
            new_height = self.get_responsive_height()
            
            # Update text widgets if they exist (content_text stays fixed at 300px)
            # if hasattr(self, 'content_text'):
            #     self.content_text.configure(height=new_height)
            if hasattr(self, 'tracking_text'):
                self.tracking_text.configure(height=new_height)
            # database_status_text now fills available space automatically
            
            # Scrollable frames now fill available space automatically
            # No need to set specific heights for them
        except Exception as e:
            # Ignore errors during resize (widgets might not exist yet)
            pass
    
    def setup_widgets(self):
        """Setup all GUI widgets"""
        # Title
        title_label = ctk.CTkLabel(
            self.root, 
            text="Enhanced Data Manager", 
            font=("Arial", 20, "bold"),
            text_color="white"
        )
        title_label.grid(row=0, column=0, pady=10)
        
        # Main content frame
        main_frame = ctk.CTkFrame(self.root, fg_color="gray20")
        main_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
        # Tab control
        self.tabview = ctk.CTkTabview(main_frame)
        self.tabview.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        self.tabview.columnconfigure(0, weight=1)
        self.tabview.rowconfigure(0, weight=1)
        
        # Create tabs
        self.setup_data_tab()
        self.setup_unification_tab()
        self.setup_tracking_tab()
        self.setup_listed_products_tab()
        self.setup_ai_chat_tab()
        
        # Add status bar
        # Status bar removed to give more space to scrollable frames
    
    
    def setup_data_tab(self):
        """Setup the data management tab with scrollable content"""
        data_tab = self.tabview.add("Data Management")
        data_tab.columnconfigure(0, weight=1)
        data_tab.rowconfigure(0, weight=1)
        
        # Create scrollable frame that fills available space
        initial_height = self.window_height - 80  # Space for title and padding
        scrollable_frame = ctk.CTkScrollableFrame(data_tab, height=initial_height)
        scrollable_frame.pack(fill="both", expand=True, padx=10, pady=10)
        scrollable_frame.columnconfigure(0, weight=1)
        
        # Configure for dynamic resizing
        scrollable_frame.configure(scrollbar_button_color=("gray75", "gray25"))
        scrollable_frame.configure(scrollbar_button_hover_color=("gray70", "gray30"))
        
        # Store reference for dynamic resizing
        self.data_scrollable_frame = scrollable_frame
        
        # Log initial scrollable frame size
        self.root.after(50, lambda: self.log_scrollable_frame_size("Data", self.data_scrollable_frame))
        
        # Title
        title_label = ctk.CTkLabel(scrollable_frame, text="📊 Data Management System", font=ctk.CTkFont(size=24, weight="bold"))
        title_label.grid(row=0, column=0, pady=(10, 20))
        
        # Main control buttons frame
        main_control_frame = ctk.CTkFrame(scrollable_frame)
        main_control_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=10)
        main_control_frame.columnconfigure(0, weight=1)
        main_control_frame.columnconfigure(1, weight=1)
        
        # Request today's data button
        self.request_button = ctk.CTkButton(
            main_control_frame, 
            text="🔄 Request Today's Data", 
            command=self.request_todays_data,
            fg_color="#FF6347",  # Tomato
            height=40,
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.request_button.grid(row=0, column=0, sticky="ew", padx=5, pady=5)
        
        # Add product list button
        self.add_button = ctk.CTkButton(
            main_control_frame, 
            text="➕ Add Product List", 
            command=self.add_product_list_from_website,
            fg_color="#2E8B57",  # Sea Green
            height=40,
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.add_button.grid(row=0, column=1, sticky="ew", padx=5, pady=5)
        
        
        # Row weights are handled by scrollable frame
        
        # Quick access frame
        quick_access_frame = ctk.CTkFrame(scrollable_frame)
        quick_access_frame.grid(row=2, column=0, sticky="ew", padx=10, pady=(0, 10))
        quick_access_frame.columnconfigure(0, weight=1)
        
        # Quick access title
        quick_access_title = ctk.CTkLabel(
            quick_access_frame,
            text="⚡ Quick Access",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        quick_access_title.grid(row=0, column=0, sticky="w", padx=10, pady=(10, 5))
        
        # Quick access buttons frame
        quick_buttons_frame = ctk.CTkFrame(quick_access_frame)
        quick_buttons_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 10))
        quick_buttons_frame.columnconfigure(0, weight=1)
        quick_buttons_frame.columnconfigure(1, weight=1)
        quick_buttons_frame.rowconfigure(0, weight=1)
        quick_buttons_frame.rowconfigure(1, weight=1)
        
        # Quick access to ProviderA products
        self.quick_provider_a_button = ctk.CTkButton(
            quick_buttons_frame,
            text="🛒 Latest ProviderA Data",
            command=self.load_latest_provider_a_data,
            fg_color="#FF8C00",  # Dark Orange
            height=35,
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.quick_provider_a_button.grid(row=0, column=0, sticky="ew", padx=5, pady=5)
        
        # Quick access to ProviderB data
        self.quick_provider_b_button = ctk.CTkButton(
            quick_buttons_frame,
            text="🏪 Latest ProviderB Data",
            command=self.load_latest_provider_b_data,
            fg_color="#8A2BE2",  # Blue Violet
            height=35,
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.quick_provider_b_button.grid(row=0, column=1, sticky="ew", padx=5, pady=5)
        

        
        # Specific differences buttons (second row)
        # ProviderA differences button
        self.quick_provider_a_diff_button = ctk.CTkButton(
            quick_buttons_frame,
            text="📊 ProviderA Differences",
            command=self.load_latest_provider_a_differences,
            fg_color="#FF8C00",  # Dark Orange
            height=35,
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.quick_provider_a_diff_button.grid(row=1, column=0, sticky="ew", padx=5, pady=5)
        
        # ProviderB differences button
        self.quick_provider_b_diff_button = ctk.CTkButton(
            quick_buttons_frame,
            text="📈 ProviderB Differences",
            command=self.load_latest_provider_b_differences,
            fg_color="#8A2BE2",  # Blue Violet
            height=35,
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.quick_provider_b_diff_button.grid(row=1, column=1, sticky="ew", padx=5, pady=5)
        
        # Keyboard shortcuts help
        shortcuts_frame = ctk.CTkFrame(scrollable_frame)
        shortcuts_frame.grid(row=3, column=0, sticky="ew", padx=10, pady=(0, 10))
        shortcuts_frame.columnconfigure(0, weight=1)
        
        shortcuts_label = ctk.CTkLabel(
            shortcuts_frame,
            text="⌨️ Keyboard shortcuts: Ctrl+O (Browse) | Ctrl+R (Refresh) | Ctrl+F (Search) | Ctrl+Shift+F (DB Search) | Ctrl+L (ProviderA) | Ctrl+B (ProviderB) | Ctrl+D (Differences) | Ctrl+J (ProviderA Diff) | Ctrl+Shift+B (ProviderB Diff) | Esc (Clear)",
            text_color="gray",
            font=ctk.CTkFont(size=10)
        )
        shortcuts_label.grid(row=0, column=0, sticky="w", padx=10, pady=10)
        
        # File content display area
        content_frame = ctk.CTkFrame(scrollable_frame)
        content_frame.grid(row=4, column=0, sticky="nsew", padx=10, pady=(0, 10))
        content_frame.columnconfigure(0, weight=1)
        content_frame.rowconfigure(2, weight=1)
        
        # Content display title
        content_title = ctk.CTkLabel(
            content_frame, 
            text="📄 File Contents Display", 
            font=ctk.CTkFont(size=16, weight="bold")
        )
        content_title.grid(row=0, column=0, sticky="w", padx=10, pady=(10, 5))
        
        # File selector frame
        file_selector_frame = ctk.CTkFrame(content_frame)
        file_selector_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 10))
        file_selector_frame.columnconfigure(0, weight=1)
        file_selector_frame.columnconfigure(1, weight=0)
        
        # File path entry
        self.file_path_entry = ctk.CTkEntry(
            file_selector_frame,
            placeholder_text="Enter file path or browse for a file",
            height=35
        )
        self.file_path_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10), pady=5)
        
        # Browse button
        self.browse_button = ctk.CTkButton(
            file_selector_frame,
            text="📁 Browse",
            command=self.browse_file,
            width=80,
            height=35,
            fg_color="#4169E1",  # Royal Blue
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.browse_button.grid(row=0, column=1, sticky="e", pady=5)
        
        # Load button
        self.load_button = ctk.CTkButton(
            file_selector_frame,
            text="📂 Load Content",
            command=self.load_file_content,
            fg_color="#2E8B57",  # Sea Green
            width=100,
            height=35,
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.load_button.grid(row=0, column=2, sticky="e", padx=(10, 0), pady=5)
        
        # Refresh button
        self.refresh_button = ctk.CTkButton(
            file_selector_frame,
            text="🔄 Refresh",
            command=self.refresh_file_content,
            fg_color="#FF6347",  # Tomato
            width=80,
            height=35,
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.refresh_button.grid(row=0, column=3, sticky="e", padx=(10, 0), pady=5)
        
        # Content display area
        content_display_frame = ctk.CTkFrame(content_frame)
        content_display_frame.grid(row=2, column=0, sticky="nsew", padx=10, pady=(0, 10))
        content_display_frame.columnconfigure(0, weight=1)
        content_display_frame.rowconfigure(0, weight=1)
        
        # Content text widget with scrollbar
        self.content_text = ctk.CTkTextbox(content_display_frame, height=300)
        self.content_text.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        # Scrollbar for content text
        content_scrollbar = ctk.CTkScrollbar(content_display_frame, command=self.content_text.yview)
        content_scrollbar.grid(row=0, column=1, sticky="ns")
        self.content_text.configure(yscrollcommand=content_scrollbar.set)
        
        # Search frame
        search_frame = ctk.CTkFrame(content_display_frame)
        search_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 10))
        search_frame.columnconfigure(0, weight=1)
        search_frame.columnconfigure(1, weight=0)
        
        # Search entry
        self.search_entry = ctk.CTkEntry(
            search_frame,
            placeholder_text="Search in file content...",
            height=30
        )
        self.search_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10), pady=5)
        
        # Search button
        self.search_button = ctk.CTkButton(
            search_frame,
            text="Search",
            command=self.search_in_content,
            width=80,
            height=30
        )
        self.search_button.grid(row=0, column=1, sticky="e", pady=5)
        
        # Clear search button
        self.clear_search_button = ctk.CTkButton(
            search_frame,
            text="Clear",
            command=self.clear_search_highlights,
            width=60,
            height=30,
            fg_color="gray"
        )
        self.clear_search_button.grid(row=0, column=2, sticky="e", padx=(5, 0), pady=5)
        
        # Bind Enter key to search
        self.search_entry.bind('<Return>', lambda event: self.search_in_content())
        
        # Add keyboard shortcuts
        self.setup_keyboard_shortcuts()
        
        # File info frame
        file_info_frame = ctk.CTkFrame(content_frame)
        file_info_frame.grid(row=3, column=0, sticky="ew", padx=10, pady=(0, 10))
        file_info_frame.columnconfigure(0, weight=1)
        
        # File info label
        self.file_info_label = ctk.CTkLabel(
            file_info_frame,
            text="No file loaded",
            text_color="gray"
        )
        self.file_info_label.grid(row=0, column=0, sticky="w", padx=10, pady=10)
    
    def setup_unification_tab(self):
        """Setup the database tab with scrollable content"""
        database_tab = self.tabview.add("Database")
        database_tab.columnconfigure(0, weight=1)
        database_tab.rowconfigure(0, weight=1)
        
        # Create scrollable frame that fills available space
        initial_height = self.window_height - 80  # Space for title and padding
        scrollable_frame = ctk.CTkScrollableFrame(database_tab, height=initial_height)
        scrollable_frame.pack(fill="both", expand=True, padx=10, pady=10)
        scrollable_frame.columnconfigure(0, weight=1)
        
        # Configure for dynamic resizing
        scrollable_frame.configure(scrollbar_button_color=("gray75", "gray25"))
        scrollable_frame.configure(scrollbar_button_hover_color=("gray70", "gray30"))
        
        # Store reference for dynamic resizing
        self.unification_scrollable_frame = scrollable_frame
        
        # Log initial scrollable frame size
        self.root.after(50, lambda: self.log_scrollable_frame_size("Database", self.unification_scrollable_frame))
        
        # Title
        title_label = ctk.CTkLabel(scrollable_frame, text="🗄️ Database Management System", font=ctk.CTkFont(size=24, weight="bold"))
        title_label.grid(row=0, column=0, pady=(10, 20))
        
        # Database Status Section (moved to top)
        status_frame = ctk.CTkFrame(scrollable_frame)
        status_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        status_frame.columnconfigure(0, weight=1)
        status_frame.rowconfigure(1, weight=1)  # Make the text area expandable
        
        status_title = ctk.CTkLabel(
            status_frame,
            text="📊 Database Status",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        status_title.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 5))
        
        # Status display area - make it fill available space
        self.database_status_text = ctk.CTkTextbox(
            status_frame,
            font=("Consolas", 10)
        )
        self.database_status_text.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        
        # Database Operations Section (moved below status)
        operations_frame = ctk.CTkFrame(scrollable_frame)
        operations_frame.grid(row=2, column=0, sticky="ew", padx=10, pady=10)
        operations_frame.columnconfigure(0, weight=1)
        operations_frame.columnconfigure(1, weight=1)
        
        operations_title = ctk.CTkLabel(
            operations_frame,
            text="⚙️ Database Operations",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        operations_title.grid(row=0, column=0, columnspan=2, sticky="ew", padx=10, pady=(10, 5))
        
        # Buttons in one line, separated in the middle
        buttons_frame = ctk.CTkFrame(operations_frame)
        buttons_frame.grid(row=1, column=0, columnspan=2, sticky="ew", padx=10, pady=10)
        buttons_frame.columnconfigure(0, weight=1)
        buttons_frame.columnconfigure(1, weight=1)
        
        # Rebuild Database Button (left side)
        rebuild_button = ctk.CTkButton(
            buttons_frame,
            text="🔄 Rebuild Database",
            command=self.rebuild_database,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#FF6347",  # Tomato
            hover_color="#e55a3d"
        )
        rebuild_button.grid(row=0, column=0, sticky="ew", padx=(10, 5), pady=10)
        
        # Refresh status button (right side)
        refresh_status_button = ctk.CTkButton(
            buttons_frame,
            text="🔄 Refresh Status",
            command=self.refresh_database_status,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#4169E1"  # Royal Blue
        )
        refresh_status_button.grid(row=0, column=1, sticky="ew", padx=(5, 10), pady=10)
        
        # Rebuild Database Info
        rebuild_info = ctk.CTkLabel(
            operations_frame,
            text="⚠️ WARNING: This will delete all existing database files and recreate them from scratch.\nThis includes: database main, changelog, cross-references, and all migrations.",
            font=ctk.CTkFont(size=10),
            text_color="orange",
            justify="left"
        )
        rebuild_info.grid(row=2, column=0, columnspan=2, sticky="ew", padx=10, pady=(0, 10))
        
        # Quick Database Access Section
        quick_db_frame = ctk.CTkFrame(scrollable_frame)
        quick_db_frame.grid(row=3, column=0, sticky="ew", padx=10, pady=10)
        quick_db_frame.columnconfigure(0, weight=1)
        quick_db_frame.columnconfigure(1, weight=1)
        quick_db_frame.columnconfigure(2, weight=1)
        
        # Quick access title
        quick_db_title = ctk.CTkLabel(
            quick_db_frame,
            text="⚡ Quick Database Access",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        quick_db_title.grid(row=0, column=0, columnspan=3, sticky="ew", padx=10, pady=(10, 5))
        
        # Quick access buttons
        self.quick_db_main_button = ctk.CTkButton(
            quick_db_frame,
            text="🗄️ Database Main",
            command=self.load_database_main,
            fg_color="#2E8B57",  # Sea Green
            height=35,
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.quick_db_main_button.grid(row=1, column=0, sticky="ew", padx=5, pady=5)
        
        self.quick_db_changelog_button = ctk.CTkButton(
            quick_db_frame,
            text="📝 Changelog",
            command=self.load_database_changelog,
            fg_color="#4169E1",  # Royal Blue
            height=35,
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.quick_db_changelog_button.grid(row=1, column=1, sticky="ew", padx=5, pady=5)
        
        self.quick_db_crossref_button = ctk.CTkButton(
            quick_db_frame,
            text="🔗 Cross References",
            command=self.load_database_crossref,
            fg_color="#8A2BE2",  # Blue Violet
            height=35,
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.quick_db_crossref_button.grid(row=1, column=2, sticky="ew", padx=5, pady=5)
        
        # Database keyboard shortcuts help
        db_shortcuts_frame = ctk.CTkFrame(scrollable_frame)
        db_shortcuts_frame.grid(row=4, column=0, sticky="ew", padx=10, pady=(0, 10))
        db_shortcuts_frame.columnconfigure(0, weight=1)
        
        db_shortcuts_label = ctk.CTkLabel(
            db_shortcuts_frame,
            text="⌨️ Database shortcuts: Ctrl+Shift+F (Search) | Ctrl+Shift+O (Browse DB) | Ctrl+Shift+R (Refresh DB) | Esc (Clear Search)",
            text_color="gray",
            font=ctk.CTkFont(size=10)
        )
        db_shortcuts_label.grid(row=0, column=0, sticky="w", padx=10, pady=10)
        
        # Database File Viewer Section
        viewer_frame = ctk.CTkFrame(scrollable_frame)
        viewer_frame.grid(row=5, column=0, sticky="nsew", padx=10, pady=10)
        viewer_frame.columnconfigure(0, weight=1)
        viewer_frame.rowconfigure(2, weight=1)
        
        # Database viewer title
        viewer_title = ctk.CTkLabel(
            viewer_frame,
            text="📁 Database File Viewer",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        viewer_title.grid(row=0, column=0, sticky="w", padx=10, pady=(10, 5))
        
        # Database file selector frame
        db_file_selector_frame = ctk.CTkFrame(viewer_frame)
        db_file_selector_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 10))
        db_file_selector_frame.columnconfigure(0, weight=1)
        db_file_selector_frame.columnconfigure(1, weight=0)
        
        # Database file path entry
        self.db_file_path_entry = ctk.CTkEntry(
            db_file_selector_frame,
            placeholder_text="Enter database file path or browse for a database file",
            height=35
        )
        self.db_file_path_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10), pady=5)
        
        # Browse database file button
        self.browse_db_button = ctk.CTkButton(
            db_file_selector_frame,
            text="📁 Browse",
            command=self.browse_database_file,
            width=80,
            height=35,
            fg_color="#4169E1",  # Royal Blue
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.browse_db_button.grid(row=0, column=1, sticky="e", pady=5)
        
        # Load database content button
        self.load_db_button = ctk.CTkButton(
            db_file_selector_frame,
            text="📂 Load Database",
            command=self.load_database_content,
            fg_color="#2E8B57",  # Sea Green
            width=100,
            height=35,
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.load_db_button.grid(row=0, column=2, sticky="e", padx=(10, 0), pady=5)
        
        # Refresh database content button
        self.refresh_db_button = ctk.CTkButton(
            db_file_selector_frame,
            text="🔄 Refresh",
            command=self.refresh_database_content,
            fg_color="#FF6347",  # Tomato
            width=80,
            height=35,
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.refresh_db_button.grid(row=0, column=3, sticky="e", padx=(10, 0), pady=5)
        
        # Database content display area
        db_content_display_frame = ctk.CTkFrame(viewer_frame)
        db_content_display_frame.grid(row=2, column=0, sticky="nsew", padx=10, pady=(0, 10))
        db_content_display_frame.columnconfigure(0, weight=1)
        db_content_display_frame.rowconfigure(0, weight=1)
        
        # Database content text widget with scrollbar
        self.db_content_text = ctk.CTkTextbox(db_content_display_frame, height=300)
        self.db_content_text.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        # Database search frame
        db_search_frame = ctk.CTkFrame(db_content_display_frame)
        db_search_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 10))
        db_search_frame.columnconfigure(0, weight=1)
        db_search_frame.columnconfigure(1, weight=0)
        
        # Database search entry
        self.db_search_entry = ctk.CTkEntry(
            db_search_frame,
            placeholder_text="Search in database content...",
            height=30
        )
        self.db_search_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10), pady=5)
        
        # Database search button
        self.db_search_button = ctk.CTkButton(
            db_search_frame,
            text="🔍 Search",
            command=self.search_in_database_content,
            width=80,
            height=30,
            fg_color="#4169E1",  # Royal Blue
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.db_search_button.grid(row=0, column=1, sticky="e", pady=5)
        
        # Database clear search button
        self.db_clear_search_button = ctk.CTkButton(
            db_search_frame,
            text="Clear",
            command=self.clear_database_search_highlights,
            width=60,
            height=30,
            fg_color="gray",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.db_clear_search_button.grid(row=0, column=2, sticky="e", padx=(10, 0), pady=5)
        
        # Database viewer uses the same scrollable frame as the database tab
        
        # Initial status refresh
        self.refresh_database_status()
        
        # Ensure proper initial sizing
        self.root.after(100, self.ensure_proper_sizing)

    def refresh_database_status(self):
        """Refresh the database status display"""
        try:
            status_text = "DATABASE STATUS REPORT\n"
            status_text += "=" * 50 + "\n\n"
            
            database_folder = os.path.join(self.base_path, "Database")
            
            # Check if database folder exists
            if not os.path.exists(database_folder):
                status_text += "❌ Database folder not found\n"
                status_text += "   Location: " + database_folder + "\n\n"
            else:
                status_text += "✅ Database folder exists\n"
                status_text += "   Location: " + database_folder + "\n\n"
                
                # Check main database
                main_db_file = os.path.join(database_folder, "A_database_main.csv")
                if os.path.exists(main_db_file):
                    try:
                        with open(main_db_file, 'r', encoding='utf-8') as f:
                            reader = csv.DictReader(f)
                            rows = list(reader)
                            total_products = len(rows)
                            provider_a_products = len([r for r in rows if r.get('ProviderA') == 'YES'])
                            provider_b_products = len([r for r in rows if r.get('ProviderB') == 'YES'])
                            
                        status_text += f"✅ Main Database (A_database_main.csv)\n"
                        status_text += f"   Total Products: {total_products:,}\n"
                        status_text += f"   ProviderA Products: {provider_a_products:,}\n"
                        status_text += f"   ProviderB Products: {provider_b_products:,}\n"
                        status_text += f"   File Size: {os.path.getsize(main_db_file):,} bytes\n\n"
                    except Exception as e:
                        status_text += f"❌ Main Database Error: {str(e)}\n\n"
                else:
                    status_text += "❌ Main Database not found\n\n"
                
                # Check changelog
                changelog_file = os.path.join(database_folder, "B_database_changelog.csv")
                if os.path.exists(changelog_file):
                    try:
                        with open(changelog_file, 'r', encoding='utf-8') as f:
                            reader = csv.DictReader(f)
                            changelog_entries = list(reader)
                            
                        status_text += f"✅ Changelog (B_database_changelog.csv)\n"
                        status_text += f"   Total Entries: {len(changelog_entries):,}\n"
                        status_text += f"   File Size: {os.path.getsize(changelog_file):,} bytes\n\n"
                    except Exception as e:
                        status_text += f"❌ Changelog Error: {str(e)}\n\n"
                else:
                    status_text += "❌ Changelog not found\n\n"
                
                # Check cross-references
                cross_ref_file = os.path.join(database_folder, "C_cross_references.csv")
                if os.path.exists(cross_ref_file):
                    try:
                        with open(cross_ref_file, 'r', encoding='utf-8') as f:
                            reader = csv.DictReader(f)
                            cross_ref_entries = list(reader)
                            
                        status_text += f"✅ Cross-References (C_cross_references.csv)\n"
                        status_text += f"   Total Groups: {len(cross_ref_entries):,}\n"
                        status_text += f"   File Size: {os.path.getsize(cross_ref_file):,} bytes\n\n"
                    except Exception as e:
                        status_text += f"❌ Cross-References Error: {str(e)}\n\n"
                else:
                    status_text += "❌ Cross-References not found\n\n"
            
            # Check source data availability
            status_text += "SOURCE DATA AVAILABILITY\n"
            status_text += "-" * 30 + "\n"
            
            # Check ProviderA source
            provider_a_path = os.path.join(self.base_path, "ProviderA", "Products")
            if os.path.exists(provider_a_path):
                provider_a_files = [f for f in os.listdir(provider_a_path) if f.endswith('.csv')]
                status_text += f"✅ ProviderA Source: {len(provider_a_files)} files\n"
            else:
                status_text += "❌ ProviderA Source: Not found\n"
            
            # Check ProviderB source
            provider_b_path = os.path.join(self.base_path, "ProviderB", "List")
            if os.path.exists(provider_b_path):
                provider_b_files = [f for f in os.listdir(provider_b_path) if f.startswith('product_list_') and f.endswith('.csv')]
                status_text += f"✅ ProviderB Source: {len(provider_b_files)} files\n"
            else:
                status_text += "❌ ProviderB Source: Not found\n"
            
            # Update the text widget
            self.database_status_text.delete("1.0", "end")
            self.database_status_text.insert("1.0", status_text)
            
        except Exception as e:
            error_text = f"Error refreshing database status: {str(e)}"
            self.database_status_text.delete("1.0", "end")
            self.database_status_text.insert("1.0", error_text)

    def rebuild_database(self):
        """Rebuild the entire database from scratch"""
        # Confirmation dialog
        result = messagebox.askyesno(
            "Confirm Database Rebuild",
            "⚠️ WARNING: This will permanently delete all existing database files and recreate them from scratch.\n\n"
            "This includes:\n"
            "• Main database (A_database_main.csv)\n"
            "• Changelog (B_database_changelog.csv)\n"
            "• Cross-references (C_cross_references.csv)\n"
            "• All migration data\n\n"
            "Are you sure you want to continue?",
            icon="warning"
        )
        
        if not result:
            return
        
        # Create progress dialog
        progress_dialog = self.create_progress_dialog("Rebuilding Database", "Starting database rebuild...")
        
        # Get references to the progress dialog elements
        # Use the stored references from the progress dialog
        console_text = progress_dialog.console_text
        
        try:
            # Step 1: Delete existing database files
            self.update_progress_console(console_text, "Step 1/6: Deleting existing database files...")
            self.delete_database_files()
            
            # Step 2: Verify ProviderB stock columns
            self.update_progress_console(console_text, "Step 2/6: Verifying ProviderB stock columns...")
            self.check_and_migrate_provider_b_stock_data()
            
            # Step 3: Create new database files
            self.update_progress_console(console_text, "Step 3/6: Creating new database files...")
            database_folder = os.path.join(self.base_path, "Database")
            self.create_database_files(database_folder)
            
            # Step 4: Migrate ProviderA products
            self.update_progress_console(console_text, "Step 4/6: Migrating ProviderA products...")
            self.migrate_provider_a_products_synchronously(database_folder)
            
            # Step 5: Migrate ProviderB products
            self.update_progress_console(console_text, "Step 5/6: Migrating ProviderB products...")
            self.migrate_provider_b_products_synchronously(database_folder)
            
            # Step 6: Run cross-reference analysis
            self.update_progress_console(console_text, "Step 6/6: Running cross-reference analysis...")
            self.run_cross_reference_analysis(database_folder)
            
            # Complete
            self.update_progress_console(console_text, "✅ Database rebuild completed successfully!")
            
            # Refresh status
            self.refresh_database_status()
            
            # Show completion message
            messagebox.showinfo(
                "Database Rebuild Complete",
                "✅ Database has been successfully rebuilt from scratch!\n\n"
                "All database files have been recreated and populated with the latest data."
            )
            
        except Exception as e:
            error_msg = f"❌ Database rebuild failed: {str(e)}"
            self.update_progress_console(console_text, error_msg)
            logging.error(f"Database rebuild failed: {e}")
            
            messagebox.showerror(
                "Database Rebuild Failed",
                f"An error occurred during database rebuild:\n\n{str(e)}\n\n"
                "Please check the logs for more details."
            )
        
        finally:
            # Close progress dialog after a delay
            self.root.after(2000, progress_dialog.destroy)

    def delete_database_files(self):
        """Delete all existing database files"""
        database_folder = os.path.join(self.base_path, "Database")
        
        if not os.path.exists(database_folder):
            logging.info("Database folder does not exist, nothing to delete")
            return
        
        files_to_delete = [
            "A_database_main.csv",
            "A_database_main_backup.csv", 
            "B_database_changelog.csv",
            "C_cross_references.csv"
        ]
        
        deleted_files = []
        for filename in files_to_delete:
            file_path = os.path.join(database_folder, filename)
            if os.path.exists(file_path):
                try:
                    os.remove(file_path)
                    deleted_files.append(filename)
                    logging.info(f"Deleted database file: {filename}")
                except Exception as e:
                    logging.error(f"Failed to delete {filename}: {e}")
                    raise e
        
        logging.info(f"Successfully deleted {len(deleted_files)} database files: {deleted_files}")

    def update_progress(self, progress_label, console_text, message):
        """Update progress dialog with new message"""
        progress_label.configure(text=message)
        console_text.insert("end", f"{message}\n")
        console_text.see("end")
        self.root.update()

    def update_progress_console(self, console_text, message):
        """Update progress console with new message"""
        console_text.insert("end", f"{message}\n")
        console_text.see("end")
        self.root.update()

    def create_progress_dialog(self, title, initial_message):
        """Create a progress dialog with console log display"""
        progress_dialog = ctk.CTkToplevel(self.root)
        progress_dialog.title(title)
        progress_dialog.geometry("600x400")  # Increased size to accommodate console
        progress_dialog.transient(self.root)
        progress_dialog.grab_set()

        # Main frame
        main_frame = ctk.CTkFrame(progress_dialog)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(2, weight=1)  # Make console area expandable

        # Progress label
        progress_label = ctk.CTkLabel(main_frame, text=initial_message, font=("Arial", 12, "bold"))
        progress_label.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        # Progress bar
        progress_bar = ctk.CTkProgressBar(main_frame)
        progress_bar.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        progress_bar.set(0)

        # Status label
        status_label = ctk.CTkLabel(main_frame, text="0%")
        status_label.grid(row=2, column=0, sticky="ew", pady=(0, 10))

        # Console log frame
        console_frame = ctk.CTkFrame(main_frame)
        console_frame.grid(row=3, column=0, sticky="nsew", pady=(0, 10))
        console_frame.columnconfigure(0, weight=1)
        console_frame.rowconfigure(0, weight=1)

        # Console title
        console_title = ctk.CTkLabel(console_frame, text="Console Log", font=("Arial", 10, "bold"))
        console_title.grid(row=0, column=0, sticky="w", padx=10, pady=(5, 5))

        # Console text widget with scrollbar
        console_text = ctk.CTkTextbox(console_frame, height=80, font=("Consolas", 9))
        console_text.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))

        # Scrollbar for console
        console_scrollbar = ctk.CTkScrollbar(console_frame, command=console_text.yview)
        console_scrollbar.grid(row=1, column=1, sticky="ns")
        console_text.configure(yscrollcommand=console_scrollbar.set)

        # Store references for updating
        progress_dialog.progress_bar = progress_bar
        progress_dialog.status_label = status_label
        progress_dialog.console_text = console_text

        def update_progress(progress, message):
            progress_bar.set(progress / 100)
            status_label.configure(text=f"{progress}% - {message}")
            progress_dialog.update()

        def add_log_message(message):
            """Add a log message to the console"""
            timestamp = datetime.now().strftime("%H:%M:%S")
            log_entry = f"[{timestamp}] {message}\n"
            console_text.insert("end", log_entry)
            console_text.see("end")  # Auto-scroll to bottom
            progress_dialog.update()

        progress_dialog.update_progress = update_progress
        progress_dialog.add_log_message = add_log_message

        return progress_dialog

    def get_latest_file(self, folder_path, file_prefix, exclude_file=None):
        """Get the latest product file from the specified folder"""
        files = [
            f for f in os.listdir(folder_path)
            if f.startswith(file_prefix) and f.endswith('.txt') and os.path.isfile(os.path.join(folder_path, f))
               and (not exclude_file or f != os.path.basename(exclude_file))
        ]

        if not files:
            return None

        try:
            latest_file = max(
                files,
                key=lambda f: datetime.strptime(f[len(file_prefix):-4], "%Y-%m-%d")
            )
            return os.path.join(folder_path, latest_file)
        except ValueError:
            return None

    def load_reference_files(self):
        """Load important and listed references from CSV files"""
        main_path = os.path.join(os.path.expanduser("~"), "Desktop", "Extracted")

        listed_refs = set()

        try:
            # Load listed references
            listed_file = os.path.join(main_path, 'listat.csv')
            if os.path.exists(listed_file):
                from products import load_important_references
                listed_refs = load_important_references(listed_file)
                logging.info(f"Loaded {len(listed_refs)} listed references")

        except Exception as e:
            logging.error(f"Error loading reference files: {e}")

        return listed_refs

    def setup_tracking_tab(self):
        """Setup the low movement tracking tab with scrollable content"""
        tracking_tab = self.tabview.add("📊 Low Movement Tracking")
        tracking_tab.columnconfigure(0, weight=1)
        tracking_tab.rowconfigure(0, weight=1)
        
        # Create scrollable frame that fills available space
        initial_height = self.window_height - 80  # Space for title and padding
        scrollable_frame = ctk.CTkScrollableFrame(tracking_tab, height=initial_height)
        scrollable_frame.pack(fill="both", expand=True, padx=10, pady=10)
        scrollable_frame.columnconfigure(0, weight=1)
        
        # Configure for dynamic resizing
        scrollable_frame.configure(scrollbar_button_color=("gray75", "gray25"))
        scrollable_frame.configure(scrollbar_button_hover_color=("gray70", "gray30"))
        
        # Store reference for dynamic resizing
        self.tracking_scrollable_frame = scrollable_frame
        
        # Log initial scrollable frame size
        self.root.after(50, lambda: self.log_scrollable_frame_size("Tracking", self.tracking_scrollable_frame))
        
        # Title
        title_label = ctk.CTkLabel(scrollable_frame, text="📊 Low Movement Tracking System", font=ctk.CTkFont(size=24, weight="bold"))
        title_label.grid(row=0, column=0, pady=(10, 20))
        
        # Main control buttons frame
        main_control_frame = ctk.CTkFrame(scrollable_frame)
        main_control_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=10)
        main_control_frame.columnconfigure(0, weight=1)
        main_control_frame.columnconfigure(1, weight=1)
        main_control_frame.columnconfigure(2, weight=1)
        main_control_frame.columnconfigure(3, weight=1)
        
        # Generate Movement Report button
        self.generate_report_button = ctk.CTkButton(
            main_control_frame,
            text="🔄 Generate Report",
            command=self.generate_movement_report,
            fg_color="#2E8B57",  # Sea Green
            height=40,
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.generate_report_button.grid(row=0, column=0, sticky="ew", padx=5, pady=5)
        
        # Refresh Data button
        self.refresh_tracking_button = ctk.CTkButton(
            main_control_frame,
            text="🔄 Refresh Data",
            command=self.refresh_tracking_data,
            fg_color="#4169E1",  # Royal Blue
            height=40,
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.refresh_tracking_button.grid(row=0, column=1, sticky="ew", padx=5, pady=5)
        
        # View Latest Report button
        self.view_latest_button = ctk.CTkButton(
            main_control_frame,
            text="📋 View Latest",
            command=self.view_latest_report,
            fg_color="#FF6347",  # Tomato
            height=40,
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.view_latest_button.grid(row=0, column=2, sticky="ew", padx=5, pady=5)
        
        # Show Statistics button
        self.show_stats_button = ctk.CTkButton(
            main_control_frame,
            text="📈 Statistics",
            command=self.show_tracking_stats,
            fg_color="#8A2BE2",  # Blue Violet
            height=40,
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.show_stats_button.grid(row=0, column=3, sticky="ew", padx=5, pady=5)
        
        # Threshold settings frame
        threshold_frame = ctk.CTkFrame(scrollable_frame)
        threshold_frame.grid(row=2, column=0, sticky="ew", padx=10, pady=10)
        threshold_frame.columnconfigure(0, weight=1)
        threshold_frame.columnconfigure(1, weight=0)
        threshold_frame.columnconfigure(2, weight=0)
        
        # Threshold label
        threshold_label = ctk.CTkLabel(
            threshold_frame,
            text="🎯 Stock Movement Threshold:",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        threshold_label.grid(row=0, column=0, sticky="w", padx=10, pady=10)
        
        # Threshold entry
        self.threshold_entry = ctk.CTkEntry(
            threshold_frame,
            placeholder_text="5",
            width=80,
            height=35
        )
        self.threshold_entry.grid(row=0, column=1, padx=5, pady=10)
        self.threshold_entry.insert(0, "5")  # Default value
        
        # Update threshold button
        self.update_threshold_button = ctk.CTkButton(
            threshold_frame,
            text="Update",
            command=self.update_threshold,
            fg_color="#FF8C00",  # Dark Orange
            width=80,
            height=35
        )
        self.update_threshold_button.grid(row=0, column=2, padx=10, pady=10)
        
        # Statistics summary frame
        stats_frame = ctk.CTkFrame(scrollable_frame)
        stats_frame.grid(row=3, column=0, sticky="ew", padx=10, pady=5)
        stats_frame.columnconfigure(0, weight=1)
        stats_frame.columnconfigure(1, weight=1)
        stats_frame.columnconfigure(2, weight=1)
        stats_frame.columnconfigure(3, weight=1)
        
        # Statistics labels
        self.stats_label1 = ctk.CTkLabel(stats_frame, text="📊 Total Products: --", font=ctk.CTkFont(size=12, weight="bold"))
        self.stats_label1.grid(row=0, column=0, padx=10, pady=5)
        
        self.stats_label2 = ctk.CTkLabel(stats_frame, text="⚡ Significant Movements: --", font=ctk.CTkFont(size=12, weight="bold"))
        self.stats_label2.grid(row=0, column=1, padx=10, pady=5)
        
        self.stats_label3 = ctk.CTkLabel(stats_frame, text="📅 Lookback: 7 days", font=ctk.CTkFont(size=12, weight="bold"))
        self.stats_label3.grid(row=0, column=2, padx=10, pady=5)
        
        self.stats_label4 = ctk.CTkLabel(stats_frame, text="🎯 Threshold: ±5 units", font=ctk.CTkFont(size=12, weight="bold"))
        self.stats_label4.grid(row=0, column=3, padx=10, pady=5)
        
        # Main display area with tabs
        display_frame = ctk.CTkFrame(scrollable_frame)
        display_frame.grid(row=4, column=0, sticky="nsew", padx=10, pady=10)
        display_frame.columnconfigure(0, weight=1)
        display_frame.rowconfigure(0, weight=1)
        
        # Create tabview for different views
        self.tracking_tabview = ctk.CTkTabview(display_frame, height=self.get_responsive_height())
        self.tracking_tabview.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        # Statistics tab
        self.stats_tab = self.tracking_tabview.add("📊 Statistics")
        self.stats_tab.columnconfigure(0, weight=1)
        self.stats_tab.rowconfigure(0, weight=1)
        
        self.stats_text = ctk.CTkTextbox(self.stats_tab, font=ctk.CTkFont(family="Consolas", size=12))
        self.stats_text.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        # Movement Report tab
        self.movement_tab = self.tracking_tabview.add("📋 Movement Report")
        self.movement_tab.columnconfigure(0, weight=1)
        self.movement_tab.rowconfigure(2, weight=1)
        
        # Navigation controls frame
        nav_frame = ctk.CTkFrame(self.movement_tab)
        nav_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 5))
        nav_frame.columnconfigure(0, weight=1)
        nav_frame.columnconfigure(1, weight=0)
        nav_frame.columnconfigure(2, weight=0)
        nav_frame.columnconfigure(3, weight=0)
        nav_frame.columnconfigure(4, weight=0)
        nav_frame.columnconfigure(5, weight=0)
        nav_frame.columnconfigure(6, weight=0)
        
        # Page info label
        self.movement_page_label = ctk.CTkLabel(
            nav_frame, 
            text="Page 1 of 1 (0-0 of 0 products)", 
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.movement_page_label.grid(row=0, column=0, sticky="w", padx=10, pady=5)
        
        # Navigation buttons
        self.movement_first_btn = ctk.CTkButton(
            nav_frame, text="⏮ First", width=80, height=30,
            command=self.movement_first_page
        )
        self.movement_first_btn.grid(row=0, column=1, padx=2, pady=5)
        
        self.movement_prev_btn = ctk.CTkButton(
            nav_frame, text="◀ Prev", width=80, height=30,
            command=self.movement_prev_page
        )
        self.movement_prev_btn.grid(row=0, column=2, padx=2, pady=5)
        
        self.movement_next_btn = ctk.CTkButton(
            nav_frame, text="Next ▶", width=80, height=30,
            command=self.movement_next_page
        )
        self.movement_next_btn.grid(row=0, column=3, padx=2, pady=5)
        
        self.movement_last_btn = ctk.CTkButton(
            nav_frame, text="Last ⏭", width=80, height=30,
            command=self.movement_last_page
        )
        self.movement_last_btn.grid(row=0, column=4, padx=2, pady=5)
        
        # Rows per page selector
        ctk.CTkLabel(nav_frame, text="Rows:").grid(row=0, column=5, padx=(20, 5), pady=5)
        self.movement_rows_var = ctk.StringVar(value="500")
        self.movement_rows_combo = ctk.CTkComboBox(
            nav_frame, 
            values=["100", "250", "500", "1000"], 
            variable=self.movement_rows_var,
            width=80,
            command=self.movement_change_rows_per_page
        )
        self.movement_rows_combo.grid(row=0, column=6, padx=5, pady=5)
        
        # Help label for keyboard shortcuts
        help_label = ctk.CTkLabel(
            nav_frame, 
            text="💡 Shortcuts: Ctrl+Home (First) | Ctrl+PageUp (Prev) | Ctrl+PageDown (Next) | Ctrl+End (Last)", 
            font=ctk.CTkFont(size=10),
            text_color="gray"
        )
        help_label.grid(row=1, column=0, columnspan=7, sticky="w", padx=10, pady=(0, 5))
        
        # Movement report text area
        self.movement_text = ctk.CTkTextbox(self.movement_tab, font=ctk.CTkFont(family="Consolas", size=12))
        self.movement_text.grid(row=2, column=0, sticky="nsew", padx=10, pady=(5, 10))
        
        # Add keyboard shortcuts for navigation
        self.movement_text.bind("<Control-Home>", lambda e: self.movement_first_page())
        self.movement_text.bind("<Control-Prior>", lambda e: self.movement_prev_page())
        self.movement_text.bind("<Control-Next>", lambda e: self.movement_next_page())
        self.movement_text.bind("<Control-End>", lambda e: self.movement_last_page())
        
        # Initialize movement report pagination
        self.movement_current_page = 1
        self.movement_rows_per_page = 500
        self.movement_total_data = []
        self.movement_total_pages = 1
        
        # Raw Data tab
        self.raw_data_tab = self.tracking_tabview.add("🔍 Raw Data")
        self.raw_data_tab.columnconfigure(0, weight=1)
        self.raw_data_tab.rowconfigure(0, weight=1)
        
        self.raw_data_text = ctk.CTkTextbox(self.raw_data_tab, font=ctk.CTkFont(family="Consolas", size=11))
        self.raw_data_text.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        # Initialize display
        self.update_tracking_display()
    

    def setup_listed_products_tab(self):
        """Setup the listed products tab with scrollable content"""
        listed_products_tab = self.tabview.add("Listed products")
        listed_products_tab.columnconfigure(0, weight=1)
        listed_products_tab.rowconfigure(0, weight=1)
        
        # Create scrollable frame that fills available space
        initial_height = self.window_height - 80  # Space for title and padding
        scrollable_frame = ctk.CTkScrollableFrame(listed_products_tab, height=initial_height)
        scrollable_frame.pack(fill="both", expand=True, padx=10, pady=10)
        scrollable_frame.columnconfigure(0, weight=1)
        
        # Configure for dynamic resizing
        scrollable_frame.configure(scrollbar_button_color=("gray75", "gray25"))
        scrollable_frame.configure(scrollbar_button_hover_color=("gray70", "gray30"))
        
        # Store reference for dynamic resizing
        self.listed_products_scrollable_frame = scrollable_frame
        
        # Log initial scrollable frame size
        self.root.after(50, lambda: self.log_scrollable_frame_size("Listed Products", self.listed_products_scrollable_frame))
        
        # Title
        title_label = ctk.CTkLabel(
            scrollable_frame,
            text="🛍️ Listed Products Management",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        title_label.grid(row=0, column=0, sticky="w", padx=10, pady=(10, 20))
        
        # Control buttons frame
        control_frame = ctk.CTkFrame(scrollable_frame)
        control_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=10)
        control_frame.columnconfigure(0, weight=1)
        control_frame.columnconfigure(1, weight=1)
        control_frame.columnconfigure(2, weight=1)
        control_frame.columnconfigure(3, weight=1)
        
        # Load compare Emag button
        self.load_compare_emag_button = ctk.CTkButton(
            control_frame,
            text="🛒 Load Emag Compare",
            command=self.load_compare_emag,
            fg_color="#2E8B57",  # Sea Green
            height=40,
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.load_compare_emag_button.grid(row=0, column=0, sticky="ew", padx=5, pady=5)
        
        # Load compare Fanbaie button
        self.load_compare_fanbaie_button = ctk.CTkButton(
            control_frame,
            text="🏪 Load Fanbaie Compare",
            command=self.load_compare_fanbaie,
            fg_color="#4169E1",  # Royal Blue
            height=40,
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.load_compare_fanbaie_button.grid(row=0, column=1, sticky="ew", padx=5, pady=5)
        
        # Refresh listed products button
        self.refresh_listed_products_button = ctk.CTkButton(
            control_frame,
            text="🔄 Refresh Data",
            command=self.refresh_listed_products,
            fg_color="#FF8C00",  # Dark Orange
            height=40,
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.refresh_listed_products_button.grid(row=0, column=2, sticky="ew", padx=5, pady=5)
        
        # Compare listed products button
        self.compare_listed_products_button = ctk.CTkButton(
            control_frame,
            text="📊 Compare Products",
            command=self.compare_listed_products,
            fg_color="#8A2BE2",  # Blue Violet
            height=40,
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.compare_listed_products_button.grid(row=0, column=3, sticky="ew", padx=5, pady=5)
        
        # Statistics frame
        stats_frame = ctk.CTkFrame(scrollable_frame)
        stats_frame.grid(row=2, column=0, sticky="ew", padx=10, pady=10)
        stats_frame.columnconfigure(0, weight=1)
        stats_frame.columnconfigure(1, weight=1)
        stats_frame.columnconfigure(2, weight=1)
        
        # Statistics labels
        self.listed_products_count_label = ctk.CTkLabel(
            stats_frame,
            text="📊 Total Products: 0",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.listed_products_count_label.grid(row=0, column=0, sticky="w", padx=10, pady=5)
        
        self.listed_products_updated_label = ctk.CTkLabel(
            stats_frame,
            text="🕒 Last Updated: Never",
            font=ctk.CTkFont(size=10)
        )
        self.listed_products_updated_label.grid(row=0, column=1, sticky="w", padx=10, pady=5)
        
        self.listed_products_status_label = ctk.CTkLabel(
            stats_frame,
            text="📈 Status: Not Loaded",
            font=ctk.CTkFont(size=10)
        )
        self.listed_products_status_label.grid(row=0, column=2, sticky="w", padx=10, pady=5)
        
        # Verification statistics frame
        verification_stats_frame = ctk.CTkFrame(scrollable_frame)
        verification_stats_frame.grid(row=2, column=0, sticky="ew", padx=10, pady=(0, 10))
        verification_stats_frame.columnconfigure(0, weight=1)
        verification_stats_frame.columnconfigure(1, weight=1)
        verification_stats_frame.columnconfigure(2, weight=1)
        
        # Verification statistics labels
        self.verified_count_label = ctk.CTkLabel(
            verification_stats_frame,
            text="✅ Verified: 0",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#2E8B57"  # Sea Green
        )
        self.verified_count_label.grid(row=0, column=0, sticky="w", padx=10, pady=5)
        
        self.unverified_count_label = ctk.CTkLabel(
            verification_stats_frame,
            text="⏳ Unverified: 0",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#FF6347"  # Tomato
        )
        self.unverified_count_label.grid(row=0, column=1, sticky="w", padx=10, pady=5)
        
        self.verification_progress_label = ctk.CTkLabel(
            verification_stats_frame,
            text="📊 Progress: 0%",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#4169E1"  # Royal Blue
        )
        self.verification_progress_label.grid(row=0, column=2, sticky="w", padx=10, pady=5)
        
        # Verification controls frame
        verification_controls_frame = ctk.CTkFrame(scrollable_frame)
        verification_controls_frame.grid(row=3, column=0, sticky="ew", padx=10, pady=10)
        verification_controls_frame.columnconfigure(0, weight=1)
        verification_controls_frame.columnconfigure(1, weight=0)
        verification_controls_frame.columnconfigure(2, weight=0)
        
        # Verification controls label
        verification_controls_label = ctk.CTkLabel(
            verification_controls_frame,
            text="✅ Verification Controls",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        verification_controls_label.grid(row=0, column=0, sticky="w", padx=10, pady=5)
        
        # Save verification button
        self.save_verification_button = ctk.CTkButton(
            verification_controls_frame,
            text="💾 Save Verification",
            command=self.save_verification_status,
            width=120,
            height=35,
            fg_color="#2E8B57",  # Sea Green
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.save_verification_button.grid(row=0, column=1, sticky="e", padx=5, pady=5)
        
        # Clear all verification button
        self.clear_verification_button = ctk.CTkButton(
            verification_controls_frame,
            text="🗑️ Clear All",
            command=self.clear_all_verification,
            width=100,
            height=35,
            fg_color="#FF6347",  # Tomato
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.clear_verification_button.grid(row=0, column=2, sticky="e", padx=(5, 10), pady=5)
        
        # Pagination controls frame
        pagination_frame = ctk.CTkFrame(scrollable_frame)
        pagination_frame.grid(row=4, column=0, sticky="ew", padx=10, pady=(0, 10))
        pagination_frame.columnconfigure(0, weight=1)
        pagination_frame.columnconfigure(1, weight=0)
        pagination_frame.columnconfigure(2, weight=0)
        pagination_frame.columnconfigure(3, weight=0)
        pagination_frame.columnconfigure(4, weight=0)
        
        # Pagination label
        self.pagination_label = ctk.CTkLabel(
            pagination_frame,
            text="📄 Page 1 of 1 (100 products per page)",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.pagination_label.grid(row=0, column=0, sticky="w", padx=10, pady=5)
        
        # Previous page button
        self.prev_page_button = ctk.CTkButton(
            pagination_frame,
            text="⬅️ Prev",
            command=self.prev_page,
            width=80,
            height=30,
            fg_color="#4169E1",  # Royal Blue
            font=ctk.CTkFont(size=10, weight="bold")
        )
        self.prev_page_button.grid(row=0, column=1, sticky="e", padx=5, pady=5)
        
        # Next page button
        self.next_page_button = ctk.CTkButton(
            pagination_frame,
            text="Next ➡️",
            command=self.next_page,
            width=80,
            height=30,
            fg_color="#4169E1",  # Royal Blue
            font=ctk.CTkFont(size=10, weight="bold")
        )
        self.next_page_button.grid(row=0, column=2, sticky="e", padx=5, pady=5)
        
        # Page size selector
        self.page_size_combo = ctk.CTkComboBox(
            pagination_frame,
            values=["50", "100", "200", "500"],
            command=self.change_page_size,
            width=80,
            height=30
        )
        self.page_size_combo.set("100")
        self.page_size_combo.grid(row=0, column=3, sticky="e", padx=5, pady=5)
        
        # Search frame
        search_frame = ctk.CTkFrame(scrollable_frame)
        search_frame.grid(row=5, column=0, sticky="ew", padx=10, pady=10)
        search_frame.columnconfigure(0, weight=1)
        search_frame.columnconfigure(1, weight=0)
        
        # Search entry
        self.listed_products_search_entry = ctk.CTkEntry(
            search_frame,
            placeholder_text="Search listed products...",
            height=35
        )
        self.listed_products_search_entry.grid(row=0, column=0, sticky="ew", padx=(10, 5), pady=10)
        self.listed_products_search_entry.bind("<KeyRelease>", self.search_listed_products)
        
        # Search button
        self.search_listed_products_button = ctk.CTkButton(
            search_frame,
            text="🔍 Search",
            command=self.search_listed_products,
            width=80,
            height=35,
            fg_color="#FF6347",  # Tomato
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.search_listed_products_button.grid(row=0, column=1, sticky="e", padx=(5, 10), pady=10)
        
        # Products display frame
        products_display_frame = ctk.CTkFrame(scrollable_frame)
        products_display_frame.grid(row=6, column=0, sticky="nsew", padx=10, pady=10)
        products_display_frame.columnconfigure(0, weight=1)
        products_display_frame.rowconfigure(0, weight=1)
        
        # Products display area - using scrollable frame with paginated checkboxes
        self.products_scrollable_frame = ctk.CTkScrollableFrame(products_display_frame, height=400)
        self.products_scrollable_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        self.products_scrollable_frame.columnconfigure(0, weight=1)
        
        # Fallback text widget for simple display
        self.listed_products_text = ctk.CTkTextbox(products_display_frame, height=400)
        self.listed_products_text.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        self.listed_products_text.grid_remove()  # Hide by default
        
        # Configure row weight for products display frame
        scrollable_frame.rowconfigure(6, weight=1)
        
        # Initialize listed products data
        self.listed_products_data = []
        self.filtered_listed_products_data = []
        self.verification_status = {}  # Dictionary to track verification status by product ID
        self.current_verification_file = None  # Track current verification file
        self.current_page = 1
        self.products_per_page = 100  # Display 100 products per page for better performance
        self.checkbox_widgets = {}  # Store references to checkbox widgets for direct updates
    
    
    def initialize_systems(self):
        """Initialize the product unification and tracking systems"""
        try:
            # Create Listed folder if it doesn't exist
            self.create_listed_folder()
            
            # Initialize product unification system
            self.unification_system = create_unification_system(self.base_path)
            
            # Initialize low movement tracker
            self.low_movement_tracker = create_low_movement_tracker(self.base_path)
            
            # Set initial threshold value in the entry field (deferred to after GUI setup)
            self.root.after(100, self.initialize_threshold_display)
            
            # Display initial status
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to initialize systems: {e}")
            logging.error(f"System initialization error: {e}")
    
    def initialize_threshold_display(self):
        """Initialize the threshold display after GUI is fully set up"""
        try:
            if hasattr(self, 'threshold_entry') and self.low_movement_tracker:
                self.threshold_entry.delete(0, 'end')
                self.threshold_entry.insert(0, str(self.low_movement_tracker.stock_change_threshold))
        except Exception as e:
            logging.error(f"Failed to initialize threshold display: {e}")
    
    def create_listed_folder(self):
        """Create the Listed and Database folders in Desktop/Extracted if they don't exist"""
        try:
            # Create Listed folder
            listed_folder = os.path.join(self.base_path, "Listed")
            
            if not os.path.exists(listed_folder):
                os.makedirs(listed_folder, exist_ok=True)
                logging.info(f"Created Listed folder at: {listed_folder}")
                logging.debug(f"✓ Created Listed folder at: {listed_folder}")
            else:
                logging.info(f"Listed folder already exists at: {listed_folder}")
                logging.debug(f"✓ Listed folder already exists at: {listed_folder}")
            
            # Create Database folder
            database_folder = os.path.join(self.base_path, "Database")
            
            if not os.path.exists(database_folder):
                os.makedirs(database_folder, exist_ok=True)
                logging.info(f"Created Database folder at: {database_folder}")
                logging.debug(f"✓ Created Database folder at: {database_folder}")
            else:
                logging.info(f"Database folder already exists at: {database_folder}")
                logging.debug(f"✓ Database folder already exists at: {database_folder}")
            
            # Check if database files exist
            main_db_file = os.path.join(database_folder, "A_database_main.csv")
            changelog_file = os.path.join(database_folder, "B_database_changelog.csv")
            cross_ref_file = os.path.join(database_folder, "C_cross_references.csv")
            
            # Check if we need to run the full migration
            needs_full_migration = (
                not os.path.exists(main_db_file) or 
                not os.path.exists(changelog_file) or 
                not os.path.exists(cross_ref_file)
            )
            
            if needs_full_migration:
                logging.info("🔄 Database files missing or incomplete - starting full migration...")
                logging.debug("🔄 Database files missing or incomplete - starting full migration...")
                
                # Check and create database files if they don't exist
                self.create_database_files(database_folder)
                
                # Check and migrate ProviderB stock data if needed
                self.check_and_migrate_provider_b_stock_data()
                
                # Get the starting event ID once for both migrations
                start_event_id = self.get_next_event_id()
                logging.info(f"Starting migrations with event ID: {start_event_id}")
                
                # Migrate ProviderA product data with progress dialog (synchronous)
                provider_a_end_event_id = self.migrate_provider_a_products_synchronously(database_folder, start_event_id)
                
                # Migrate ProviderB product data synchronously
                logging.info("🚀 Starting ProviderB migration...")
                logging.debug("🚀 Starting ProviderB migration...")
                provider_b_end_event_id = self.migrate_provider_b_products_synchronously(database_folder, provider_a_end_event_id)
                
                logging.info(f"Migration completed. Final event ID: {provider_b_end_event_id}")
                logging.info("✅ ProviderB migration completed!")
                logging.debug("✅ ProviderB migration completed!")
                
                # Run cross-reference analysis
                logging.info("🔍 Starting cross-reference analysis...")
                logging.debug("🔍 Starting cross-reference analysis...")
                self.run_cross_reference_analysis(database_folder)
                logging.info("✅ Cross-reference analysis completed!")
                logging.debug("✅ Cross-reference analysis completed!")
                
                # Show success message after all migrations are complete
                messagebox.showinfo("Success", "Systems initialized successfully!")
                
            else:
                logging.info("✅ Database files already exist - skipping full migration")
                logging.debug("✅ Database files already exist - skipping full migration")
                
                # Still check and migrate ProviderB stock data if needed (this is lightweight)
                self.check_and_migrate_provider_b_stock_data()
                
                # Show success message for quick startup
                messagebox.showinfo("Success", "Systems initialized successfully! (Quick startup - database already exists)")
                
        except Exception as e:
            logging.error(f"Failed to create required folders: {e}")
            logging.debug(f"✗ Failed to create required folders: {e}")
            
            # Check if it's a permission error
            if "Permission denied" in str(e):
                logging.debug("\n🔒 PERMISSION ERROR DETECTED!")
                logging.debug("The database file is locked and cannot be written to.")
                logging.debug("Please:")
                logging.debug("1. Close Excel or any other program that might have the database file open")
                logging.debug("2. Check if antivirus software is scanning the file")
                logging.debug("3. Make sure you have write permissions to the Desktop/Extracted/Database folder")
                logging.debug("4. Try running the program as administrator if needed")
                logging.debug(f"\nDatabase file: {os.path.join(self.base_path, 'Database', 'A_database_main.csv')}")
            
            raise e
    
    def create_database_files(self, database_folder):
        """Create all database files if they don't exist"""
        try:
            # Create main products database (current state)
            self.create_main_products_db(database_folder)
            
            # Create change log database (all events)
            self.create_change_log_db(database_folder)
            
        except Exception as e:
            logging.error(f"Failed to create database files: {e}")
            logging.debug(f"✗ Failed to create database files: {e}")
            raise e
    
    def create_main_products_db(self, database_folder):
        """Create main products database (current state)"""
        try:
            main_db_file = os.path.join(database_folder, "A_database_main.csv")
            
            if not os.path.exists(main_db_file):
                with open(main_db_file, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    # Current state headers
                    writer.writerow([
                        "ID",
                        "brand/name",
                        "price",
                        "stock_ProviderA",
                        "stock_ProviderB",
                        "ProviderA",
                        "ProviderB",
                        "current_status",
                        "last_updated"
                    ])
                
                logging.info(f"Created main products database: {main_db_file}")
                logging.debug(f"✓ Created main products database: {main_db_file}")
            else:
                logging.info(f"Main products database already exists: {main_db_file}")
                logging.debug(f"✓ Main products database already exists: {main_db_file}")
                
        except Exception as e:
            logging.error(f"Failed to create main products database: {e}")
            raise e
    
    def create_change_log_db(self, database_folder):
        """Create change log database (all events)"""
        try:
            changelog_file = os.path.join(database_folder, "B_database_changelog.csv")
            
            if not os.path.exists(changelog_file):
                with open(changelog_file, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    # Change log headers
                    writer.writerow([
                        "event_id",
                        "product_id",
                        "event_type",
                        "event_date",
                        "provider",
                        "name",
                        "price",
                        "stock",
                        "previous_status",
                        "new_status"
                    ])
                
                logging.info(f"Created change log database: {changelog_file}")
                logging.debug(f"✓ Created change log database: {changelog_file}")
            else:
                logging.info(f"Change log database already exists: {changelog_file}")
                logging.debug(f"✓ Change log database already exists: {changelog_file}")
                
        except Exception as e:
            logging.error(f"Failed to create change log database: {e}")
            raise e
    
    # Removed migrate_provider_a_products_with_progress - now using synchronous version
    
    def migrate_provider_a_products_synchronously(self, database_folder, start_event_id=None):
        """Migrate ProviderA products synchronously (no GUI updates)"""
        try:
            provider_a_products_path = os.path.join(self.base_path, "ProviderA", "Products")
            
            if not os.path.exists(provider_a_products_path):
                logging.warning(f"ProviderA Products folder not found: {provider_a_products_path}")
                return start_event_id
            
            # Get all product files sorted by date
            product_files = self.get_sorted_product_files(provider_a_products_path)
            
            if not product_files:
                logging.warning("No ProviderA product files found")
                return start_event_id
            
            logging.info(f"📁 Found {len(product_files)} ProviderA product files")
            logging.debug(f"📁 Found {len(product_files)} ProviderA product files")
            
            # Process files synchronously
            end_event_id = self._process_provider_a_files_synchronously(database_folder, product_files, start_event_id)
            return end_event_id
            
        except Exception as e:
            logging.error(f"Failed to migrate ProviderA products: {e}")
            logging.debug(f"❌ Failed to migrate ProviderA products: {e}")
            return start_event_id
    
    def _process_provider_a_files_synchronously(self, database_folder, product_files, start_event_id=None):
        """Process ProviderA files synchronously without GUI updates"""
        try:
            # Initialize migration data
            database_main_file = os.path.join(database_folder, "A_database_main.csv")
            changelog_file = os.path.join(database_folder, "B_database_changelog.csv")
            
            current_products = {}
            all_changes = []
            all_products_ever_seen = set()
            event_counter = start_event_id if start_event_id is not None else self.get_next_event_id()
            
            logging.info("🔄 Processing ProviderA files synchronously...")
            logging.debug("🔄 Processing ProviderA files synchronously...")
            
            # Process each file
            for i, (date, file_path) in enumerate(product_files):
                file_products = self.parse_provider_a_product_file(file_path)
                
                # Track changes and update current state
                changes = self.track_product_changes(current_products, file_products, date, event_counter, all_products_ever_seen)
                all_changes.extend(changes)
                event_counter += len(changes)
                
                # Update progress
                progress = ((i + 1) / len(product_files)) * 100
                if i % 10 == 0:  # Log every 10 files
                    logging.info(f"⏳ ProviderA Progress: {progress:.1f}% ({i + 1}/{len(product_files)})")
                    logging.debug(f"⏳ ProviderA Progress: {progress:.1f}% ({i + 1}/{len(product_files)})")
            
            # Write current state to main database
            self.write_current_state_to_database(database_main_file, current_products)
            
            # Write all changes to changelog
            self.write_changes_to_changelog(changelog_file, all_changes)
            
            logging.info(f"✅ Successfully migrated {len(current_products)} ProviderA products with {len(all_changes)} change events")
            logging.debug(f"✅ Successfully migrated {len(current_products)} ProviderA products with {len(all_changes)} change events")
            
            return event_counter
            
        except Exception as e:
            logging.error(f"Failed to process ProviderA files: {e}")
            logging.debug(f"❌ Failed to process ProviderA files: {e}")
            raise e
    
    # Removed _start_migration_with_gui_updates and _write_databases_with_progress - now using synchronous version
    
    def migrate_provider_b_products_synchronously(self, database_folder, start_event_id=None):
        """Migrate ProviderB products synchronously (no GUI updates)"""
        try:
            logging.info("📋 Starting ProviderB migration process...")
            logging.debug("📋 Starting ProviderB migration process...")
            
            provider_b_list_path = os.path.join(self.base_path, "ProviderB", "List")
            
            if not os.path.exists(provider_b_list_path):
                logging.warning(f"ProviderB List folder not found: {provider_b_list_path}")
                logging.debug(f"⚠️  ProviderB List folder not found: {provider_b_list_path}")
                return start_event_id
            
            # Get all ProviderB list files sorted by date (now containing stock data)
            list_files = self.get_sorted_provider_b_list_files(provider_b_list_path)
            
            logging.info(f"📁 Found {len(list_files)} ProviderB list files")
            logging.debug(f"📁 Found {len(list_files)} ProviderB list files")
            
            if not list_files:
                logging.warning("No ProviderB list files found")
                logging.debug("⚠️  No ProviderB list files found")
                return start_event_id
            
            # Process all files synchronously
            end_event_id = self._process_provider_b_files_synchronously(database_folder, list_files, start_event_id)
            return end_event_id
            
        except Exception as e:
            logging.error(f"Failed to process ProviderB files: {e}")
            logging.debug(f"❌ Failed to process ProviderB files: {e}")
            raise e
    
    def _process_provider_b_files_synchronously(self, database_folder, list_files, start_event_id=None):
        """Process ProviderB files synchronously without GUI updates"""
        try:
            # Initialize migration data
            next_event_id = start_event_id if start_event_id is not None else self.get_next_event_id()
            existing_products = self.load_existing_main_database()
            logging.info(f"Loaded {len(existing_products)} existing products for ProviderB migration")
            
            self.provider_b_migration_data = {
                'current_products': existing_products,  # Start with existing ProviderA data
                'all_products_ever_seen': set(existing_products.keys()),  # Mark existing products as seen
                'all_changes': [],
                'event_counter': next_event_id,
                'database_main_file': os.path.join(database_folder, "A_database_main.csv"),
                'changelog_file': os.path.join(database_folder, "B_database_changelog.csv")
            }
            logging.info(f"ProviderB migration initialized with {len(existing_products)} existing products")
            
            # Process each file
            for i, (date, file_path) in enumerate(list_files):
                logging.debug(f"⏳ Processing ProviderB file {i+1}/{len(list_files)}: {os.path.basename(file_path)}")
                
                # Parse current file
                file_products = self.parse_provider_b_list_file(file_path)
                
                # Track changes and update current state
                changes = self.track_provider_b_product_changes(
                    self.provider_b_migration_data['current_products'], 
                    file_products, 
                    date, 
                    self.provider_b_migration_data['event_counter'], 
                    self.provider_b_migration_data['all_products_ever_seen']
                )
                self.provider_b_migration_data['all_changes'].extend(changes)
                self.provider_b_migration_data['event_counter'] += len(changes)
                
                # Update progress
                progress = ((i + 1) / len(list_files)) * 100
                logging.debug(f"⏳ Progress: {progress:.1f}%")
            
            # Write databases
            self._write_provider_b_databases_synchronously()
            
            return self.provider_b_migration_data['event_counter']
            
        except Exception as e:
            logging.error(f"Failed to process ProviderB files synchronously: {e}")
            logging.debug(f"❌ Failed to process ProviderB files synchronously: {e}")
            raise e
    
    def _write_provider_b_databases_synchronously(self):
        """Write ProviderB databases synchronously"""
        try:
            # Write current state to main database
            self.write_current_state_to_database(self.provider_b_migration_data['database_main_file'], self.provider_b_migration_data['current_products'])
            logging.info(f"Successfully wrote {len(self.provider_b_migration_data['current_products'])} products to database")
            
            # Insert ProviderB changes chronologically into changelog
            self.insert_provider_b_changes_chronologically(self.provider_b_migration_data['changelog_file'], self.provider_b_migration_data['all_changes'])
            logging.info(f"Successfully inserted {len(self.provider_b_migration_data['all_changes'])} ProviderB changes into changelog")
            
            # Count products by provider
            provider_a_count = sum(1 for p in self.provider_b_migration_data['current_products'].values() if p.get('ProviderA') == 'YES')
            provider_b_count = sum(1 for p in self.provider_b_migration_data['current_products'].values() if p.get('ProviderB') == 'YES')
            
            logging.info(f"Successfully migrated {len(self.provider_b_migration_data['current_products'])} total products with {len(self.provider_b_migration_data['all_changes'])} change events")
            logging.info(f"Final database contains: {provider_a_count} ProviderA products, {provider_b_count} ProviderB products")
            
            # Set flag to prevent other migrations from overwriting
            self.provider_b_migration_completed = True
            
        except Exception as e:
            logging.error(f"ProviderB database writing failed: {e}")
            logging.debug(f"❌ ProviderB database writing failed: {e}")
            raise e
    
    def run_cross_reference_analysis(self, database_folder):
        """Run cross-reference analysis to find matching products between ProviderA and ProviderB"""
        try:
            from cross_reference_system import CrossReferenceSystem
            
            # Initialize cross-reference system
            cross_ref_system = CrossReferenceSystem(database_folder)
            
            # Run analysis
            cross_ref_system.run_cross_reference_analysis()
            
            # Get and log summary
            summary = cross_ref_system.get_cross_reference_summary()
            logging.info(f"Cross-reference analysis summary: {summary}")
            logging.debug(f"📊 Cross-reference summary: {summary['total_groups']} groups found")
            
        except ImportError:
            logging.error("Cross-reference system not available")
            logging.debug("⚠️  Cross-reference system not available")
        except Exception as e:
            logging.error(f"Cross-reference analysis failed: {e}")
            logging.debug(f"❌ Cross-reference analysis failed: {e}")
            # Don't raise the exception - this is not critical for the main migration
    
    def get_sorted_provider_b_list_files(self, provider_b_list_path):
        """Get all ProviderB list files sorted by date"""
        list_files = []
        
        if not os.path.exists(provider_b_list_path):
            return list_files
        
        for filename in os.listdir(provider_b_list_path):
            if filename.endswith('.csv'):
                # Extract date from filename (format: product_list_2024-01-01.csv)
                try:
                    date_str = filename.replace('product_list_', '').replace('.csv', '')
                    date = datetime.strptime(date_str, '%Y-%m-%d').date()
                    file_path = os.path.join(provider_b_list_path, filename)
                    list_files.append((date, file_path))
                except ValueError:
                    logging.warning(f"Could not parse date from ProviderB list file: {filename}")
                    continue
        
        # Sort by date (oldest first)
        list_files.sort(key=lambda x: x[0])
        return list_files
    
    def get_sorted_provider_b_product_files(self, provider_b_products_path):
        """Get all ProviderB product files sorted by date"""
        product_files = []
        
        # Find all Products_<date> folders
        if os.path.exists(os.path.dirname(provider_b_products_path)):
            base_path = os.path.dirname(provider_b_products_path)
            for folder_name in os.listdir(base_path):
                if folder_name.startswith('Products_'):
                    try:
                        date_str = folder_name.replace('Products_', '')
                        date = datetime.strptime(date_str, '%Y-%m-%d').date()
                        folder_path = os.path.join(base_path, folder_name)
                        
                        # Get all .txt files in this folder
                        if os.path.exists(folder_path):
                            for filename in os.listdir(folder_path):
                                if filename.endswith('.txt'):
                                    file_path = os.path.join(folder_path, filename)
                                    product_files.append((date, file_path))
                    except ValueError:
                        logging.warning(f"Could not parse date from ProviderB products folder: {folder_name}")
                        continue
        
        # Sort by date (oldest first)
        product_files.sort(key=lambda x: x[0])
        return product_files
    
    def parse_provider_b_list_file(self, file_path):
        """Parse ProviderB list CSV file to extract barcode, brand, price, stock"""
        products = {}
        
        try:
            with open(file_path, 'r', encoding='utf-8', newline='') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # Extract data from CSV columns
                    # CSV has: barcode, brand, listprice, price, sale_price, stock
                    # We only want the "price" column, not listprice or sale_price
                    barcode = row.get('barcode', '').strip()
                    brand = row.get('brand', '').strip()
                    price_str = row.get('price', '').strip()  # Only use "price" column
                    stock_str = row.get('stock', '0').strip()  # Get stock column
                    
                    if barcode and brand and price_str:
                        # Clean price and stock
                        price = self.clean_price(price_str)
                        stock = self.clean_stock(stock_str)
                        
                        products[barcode] = {
                            'barcode': barcode,
                            'brand': brand,
                            'price': price,
                            'stock': stock
                        }
        except Exception as e:
            logging.error(f"Error parsing ProviderB list file {file_path}: {e}")
        
        return products
    
    def clean_price(self, price_str):
        """Clean and convert price string to float"""
        try:
            if not price_str:
                return 0.0
            
            # Remove currency symbols and extra spaces
            cleaned = re.sub(r"[^\d,.]", "", price_str.strip())
            
            # Handle Romanian number format: 2.185,32 -> 2185.32
            if ',' in cleaned and '.' in cleaned:
                # Both comma and dot present - assume dot is thousands separator
                parts = cleaned.split(',')
                if len(parts) == 2:
                    integer_part = parts[0].replace('.', '')  # Remove thousands separators
                    decimal_part = parts[1]
                    cleaned = f"{integer_part}.{decimal_part}"
            elif ',' in cleaned:
                # Only comma present - treat as decimal separator
                cleaned = cleaned.replace(',', '.')
            # If only dot present, assume it's already in correct format
            
            # Convert to float
            return float(cleaned)
        except (ValueError, TypeError):
            logging.warning(f"Could not parse price: {price_str}")
            return 0.0
    
    def clean_stock(self, stock_str):
        """Clean and convert stock string to appropriate format"""
        try:
            if not stock_str:
                return "n/a"
            
            # Remove common stock formatting characters
            cleaned = stock_str.replace(',', '').strip()
            
            # Handle different stock value types
            if cleaned.lower() in ['n/a', 'na', 'unknown']:
                return "n/a"
            elif cleaned.lower() in ['in stock', 'instock', 'available']:
                return "in stock"
            elif cleaned.lower() in ['out of stock', 'outofstock', 'unavailable']:
                return "out of stock"
            else:
                # Try to convert to integer (numeric stock value)
                try:
                    return int(float(cleaned))  # Handle cases like "10.0"
                except (ValueError, TypeError):
                    logging.warning(f"Could not parse stock value: {stock_str}")
                    return "n/a"
        except Exception as e:
            logging.warning(f"Error cleaning stock value '{stock_str}': {e}")
            return "n/a"

    def determine_stock_status(self, stock_value):
        """Determine product status based on stock value"""
        if stock_value == "n/a":
            return "unknown"  # No stock information available
        elif stock_value == "in stock":
            return "active"   # Available for purchase
        elif stock_value == "out of stock":
            return "out_of_stock"  # Unavailable
        elif isinstance(stock_value, int):
            return "out_of_stock" if stock_value == 0 else "active"
        else:
            return "unknown"  # Fallback for unexpected values

    def _is_stock_increase(self, old_stock, new_stock):
        """Determine if stock change is an increase"""
        # Handle different stock value types
        old_numeric = self._get_numeric_stock_value(old_stock)
        new_numeric = self._get_numeric_stock_value(new_stock)
        
        # If either value is not numeric, use string comparison
        if old_numeric is None or new_numeric is None:
            # String-based comparison for non-numeric values
            if old_stock == "n/a" and new_stock != "n/a":
                return True  # Going from no data to some data is an increase
            elif old_stock == "out of stock" and new_stock == "in stock":
                return True  # Going from out of stock to in stock is an increase
            elif old_stock == "out of stock" and isinstance(new_stock, int) and new_stock > 0:
                return True  # Going from out of stock to numeric stock is an increase
            else:
                return False
        else:
            # Numeric comparison
            return new_numeric > old_numeric

    def _get_numeric_stock_value(self, stock_value):
        """Extract numeric value from stock for comparison"""
        if isinstance(stock_value, int):
            return stock_value
        elif stock_value == "in stock":
            return 1  # Treat "in stock" as having stock
        elif stock_value == "out of stock":
            return 0  # Treat "out of stock" as zero stock
        elif stock_value == "n/a":
            return None  # No numeric equivalent
        else:
            return None  # Unknown format

    def check_and_migrate_provider_b_stock_data(self):
        """Check if ProviderB list files have stock column, if not, migrate stock data from Products folders"""
        try:
            logging.info("🔍 Checking ProviderB list files for stock column...")
            logging.debug("🔍 Checking ProviderB list files for stock column...")
            
            provider_b_list_path = os.path.join(self.base_path, "ProviderB", "List")
            if not os.path.exists(provider_b_list_path):
                logging.warning("ProviderB List directory not found, skipping stock migration")
                logging.debug("⚠️  ProviderB List directory not found, skipping stock migration")
                return
            
            # Get all product_list_*.csv files
            list_files = [f for f in os.listdir(provider_b_list_path) if f.startswith("product_list_") and f.endswith(".csv")]
            
            if not list_files:
                logging.warning("No ProviderB list files found, skipping stock migration")
                logging.debug("⚠️  No ProviderB list files found, skipping stock migration")
                return
            
            # Check which files need stock population
            files_needing_migration = []
            for list_file in list_files:
                file_path = os.path.join(provider_b_list_path, list_file)
                if not self.has_stock_column(file_path) or not self.is_file_populated_with_stock(file_path):
                    files_needing_migration.append(list_file)
            
            if files_needing_migration:
                logging.info(f"📦 {len(files_needing_migration)} ProviderB list files need stock population, starting migration...")
                logging.debug(f"📦 {len(files_needing_migration)} ProviderB list files need stock population, starting migration...")
                self.migrate_provider_b_stock_to_list_files(provider_b_list_path, files_needing_migration)
            else:
                logging.info("✅ All ProviderB list files already have populated stock data")
                logging.debug("✅ All ProviderB list files already have populated stock data")
                
        except Exception as e:
            logging.error(f"Error checking ProviderB stock data: {e}")
            logging.debug(f"❌ Error checking ProviderB stock data: {e}")

    def has_stock_column(self, csv_file_path):
        """Check if a CSV file has a 'stock' column"""
        try:
            with open(csv_file_path, 'r', encoding='utf-8', errors='ignore') as f:
                reader = csv.DictReader(f)
                return 'stock' in reader.fieldnames
        except Exception as e:
            logging.error(f"Error checking stock column in {csv_file_path}: {e}")
            return False

    def is_file_populated_with_stock(self, csv_file_path):
        """Check if a CSV file has been populated with stock data (not just XML availability)"""
        try:
            with open(csv_file_path, 'r', encoding='utf-8', errors='ignore') as f:
                reader = csv.DictReader(f)
                
                # Check if file has stock column
                if 'stock' not in reader.fieldnames:
                    return False
                
                # Check if any stock values are numeric (indicating population from Products folders)
                for row in reader:
                    stock_value = row.get('stock', '').strip()
                    if stock_value and stock_value not in ['in stock', 'out of stock']:
                        # Found a numeric stock value, file has been populated
                        return True
                
                # All values are "in stock"/"out of stock", file not populated with numeric data
                return False
                
        except Exception as e:
            logging.error(f"Error checking stock population in {csv_file_path}: {e}")
            return False

    def migrate_provider_b_stock_to_list_files(self, provider_b_list_path, list_files):
        """Migrate stock data with hybrid logic (XML availability + numeric stock)"""
        try:
            logging.info(f"🚀 Starting hybrid ProviderB stock migration to {len(list_files)} list files...")
            logging.debug(f"🚀 Starting hybrid ProviderB stock migration to {len(list_files)} list files...")
            
            # Get availability data from List CSV files (in stock/out of stock)
            availability_data = self.extract_all_provider_b_stock_data()
            
            # Get numeric stock data from Products folders
            numeric_stock_data = self.extract_numeric_stock_from_products_folders()
            
            if not availability_data and not numeric_stock_data:
                logging.warning("No stock data found in any source")
                logging.debug("⚠️  No stock data found in any source")
                return
            
            # Process each list file that needs migration
            for list_file in list_files:
                logging.info(f"📝 Processing {list_file}...")
                logging.debug(f"📝 Processing {list_file}...")
                self.add_stock_to_list_file(provider_b_list_path, list_file, availability_data, numeric_stock_data)
            
            logging.info("✅ Hybrid ProviderB stock migration completed successfully")
            logging.debug("✅ Hybrid ProviderB stock migration completed successfully")
            
        except Exception as e:
            logging.error(f"Error migrating ProviderB stock data: {e}")
            logging.debug(f"❌ Error migrating ProviderB stock data: {e}")

    def extract_all_provider_b_stock_data(self):
        """Extract all stock data from ProviderB List CSV files"""
        stock_data = {}  # {date: {product_id: stock_status}}
        
        try:
            provider_b_list_path = os.path.join(self.base_path, "ProviderB", "List")
            if not os.path.exists(provider_b_list_path):
                return stock_data
            
            # Get all product_list_<date>.csv files
            csv_files = [f for f in os.listdir(provider_b_list_path) if f.startswith("product_list_") and f.endswith(".csv")]
            
            for csv_file in csv_files:
                # Extract date from filename
                date_str = csv_file.replace("product_list_", "").replace(".csv", "")
                try:
                    date_obj = datetime.strptime(date_str, "%Y-%m-%d")
                    date_key = date_obj.strftime("%Y-%m-%d")
                    
                    # Extract stock data from this CSV file
                    file_stock_data = self.extract_stock_from_list_csv(os.path.join(provider_b_list_path, csv_file))
                    if file_stock_data:
                        stock_data[date_key] = file_stock_data
                        
                except ValueError:
                    logging.warning(f"Could not parse date from filename: {csv_file}")
                    continue
            
            logging.info(f"📊 Extracted stock data for {len(stock_data)} dates from List CSV files")
            logging.debug(f"📊 Extracted stock data for {len(stock_data)} dates from List CSV files")
            
        except Exception as e:
            logging.error(f"Error extracting ProviderB stock data: {e}")
            logging.debug(f"❌ Error extracting ProviderB stock data: {e}")
        
        return stock_data

    def extract_stock_from_list_csv(self, csv_file_path):
        """Extract stock data from a single List CSV file"""
        file_stock_data = {}
        
        try:
            with open(csv_file_path, 'r', encoding='utf-8', errors='ignore') as f:
                reader = csv.DictReader(f)
                
                for row in reader:
                    barcode = row.get('barcode', '').strip()
                    stock_status = row.get('stock', 'out of stock').strip()
                    
                    if barcode:
                        file_stock_data[barcode] = stock_status
                        
        except Exception as e:
            logging.error(f"Error extracting stock from CSV {csv_file_path}: {e}")
        
        return file_stock_data

    def extract_numeric_stock_from_products_folders(self):
        """Extract numeric stock data from ProviderB Products folders"""
        numeric_stock_data = {}  # {date: {product_id: numeric_stock}}
        
        try:
            provider_b_products_path = os.path.join(self.base_path, "ProviderB", "Products")
            if not os.path.exists(provider_b_products_path):
                return numeric_stock_data
            
            # Get all Products_<date> folders
            for item in os.listdir(provider_b_products_path):
                item_path = os.path.join(provider_b_products_path, item)
                if os.path.isdir(item_path) and item.startswith("Products_"):
                    # Extract date from folder name
                    date_str = item.replace("Products_", "")
                    try:
                        date_obj = datetime.strptime(date_str, "%Y-%m-%d")
                        date_key = date_obj.strftime("%Y-%m-%d")
                        
                        # Extract numeric stock data from this folder
                        folder_stock_data = self.extract_stock_from_products_folder(item_path)
                        if folder_stock_data:
                            numeric_stock_data[date_key] = folder_stock_data
                            
                    except ValueError:
                        logging.warning(f"Could not parse date from folder: {item}")
                        continue
            
            logging.info(f"📊 Extracted numeric stock data for {len(numeric_stock_data)} dates from Products folders")
            logging.debug(f"📊 Extracted numeric stock data for {len(numeric_stock_data)} dates from Products folders")
            
        except Exception as e:
            logging.error(f"Error extracting numeric stock data: {e}")
            logging.debug(f"❌ Error extracting numeric stock data: {e}")
        
        return numeric_stock_data

    def extract_stock_from_products_folder(self, folder_path):
        """Extract stock data from a single Products_<date> folder"""
        folder_stock_data = {}
        
        try:
            # Get all .txt files in this folder
            txt_files = [f for f in os.listdir(folder_path) if f.endswith('.txt')]
            
            for txt_file in txt_files:
                file_path = os.path.join(folder_path, txt_file)
                products = self.parse_provider_b_product_file(file_path)
                
                for product_id, data in products.items():
                    # Store the highest stock value for this product in this folder
                    if product_id not in folder_stock_data or data['stock'] > folder_stock_data[product_id]:
                        folder_stock_data[product_id] = data['stock']
                        
        except Exception as e:
            logging.error(f"Error extracting stock from folder {folder_path}: {e}")
        
        return folder_stock_data

    def add_stock_to_list_file(self, provider_b_list_path, list_file, stock_data, numeric_stock_data=None):
        """Add stock column to a single list CSV file with hybrid population logic"""
        try:
            file_path = os.path.join(provider_b_list_path, list_file)
            
            # Extract date from filename
            date_str = list_file.replace("product_list_", "").replace(".csv", "")
            
            # Read the existing CSV file
            rows = []
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                reader = csv.DictReader(f)
                fieldnames = reader.fieldnames
                
                for row in reader:
                    rows.append(row)
            
            # Add stock column if it doesn't exist
            if 'stock' not in fieldnames:
                fieldnames = list(fieldnames) + ['stock']
            
            # Get stock data for this date (from XML availability)
            date_stock_data = stock_data.get(date_str, {})
            
            # Get numeric stock data for this date (from Products folders)
            date_numeric_stock_data = numeric_stock_data.get(date_str, {}) if numeric_stock_data else {}
            
            # Add stock values to each row with hybrid logic
            for row in rows:
                barcode = row.get('barcode', '')
                
                # Check if we have numeric stock data for this product
                if barcode in date_numeric_stock_data:
                    # Use numeric stock value from Products folder (rounded down to integer, minimum 0)
                    numeric_stock = date_numeric_stock_data[barcode]
                    import math
                    rounded_stock = max(0, math.floor(numeric_stock))
                    row['stock'] = str(rounded_stock)
                else:
                    # For products not found in numeric data:
                    if date_stock_data:
                        # If we have XML availability data, use it
                        stock_status = date_stock_data.get(barcode, "out of stock")
                        row['stock'] = stock_status
                    else:
                        # For older files without XML data, mark as n/a (no stock info available)
                        row['stock'] = "n/a"
            
            # Write the updated CSV file
            with open(file_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(rows)
            
            logging.info(f"✅ Populated stock data in {list_file}")
            logging.debug(f"✅ Populated stock data in {list_file}")
            
        except Exception as e:
            logging.error(f"Error adding stock to {list_file}: {e}")
            logging.debug(f"❌ Error adding stock to {list_file}: {e}")
    
    def parse_provider_b_product_file(self, file_path):
        """Parse ProviderB product file to extract id and stock"""
        products = {}
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                
                # Skip the header line (Cod                       Stoc)
                for line in lines[1:]:
                    line = line.strip()
                    if not line:
                        continue
                    
                    # Parse line format: ART2040                   1.00
                    # Split by whitespace and get the first part (ID) and last part (stock)
                    parts = line.split()
                    if len(parts) >= 2:
                        product_id = parts[0].strip()
                        stock_str = parts[-1].strip()  # Get the last part (stock)
                        
                        # Clean stock
                        stock = self.clean_stock(stock_str)
                        
                        # Debug logging
                        if stock == 0 and stock_str != "0":
                            logging.warning(f"ProviderB stock parsing: '{stock_str}' -> {stock} for product {product_id}")
                        
                        products[product_id] = {
                            'id': product_id,
                            'stock': stock
                        }
        except Exception as e:
            logging.error(f"Error parsing ProviderB product file {file_path}: {e}")
        
        return products
    
    def get_next_event_id(self):
        """Get the next available event ID from existing changelog"""
        try:
            changelog_file = os.path.join(self.base_path, "Database", "B_database_changelog.csv")
            if os.path.exists(changelog_file):
                with open(changelog_file, 'r', encoding='utf-8', newline='') as f:
                    reader = csv.DictReader(f)
                    max_event_id = 0
                    for row in reader:
                        event_id = int(row.get('event_id', 0))
                        if event_id > max_event_id:
                            max_event_id = event_id
                    return max_event_id + 1
            else:
                return 1
        except Exception as e:
            logging.error(f"Error getting next event ID: {e}")
            return 1
    
    # Removed old asynchronous ProviderB migration methods - now using synchronous version



    def load_existing_main_database(self):
        """Load existing main database to update with ProviderB data"""
        existing_products = {}
        
        try:
            database_main_file = os.path.join(self.base_path, "Database", "A_database_main.csv")
            if os.path.exists(database_main_file):
                with open(database_main_file, 'r', encoding='utf-8', newline='') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        product_id = row['ID']
                        # Handle stock values properly (can be integers or strings)
                        stock_provider_a = row['stock_ProviderA']
                        stock_provider_b = row['stock_ProviderB']
                        
                        # Convert stock_ProviderA to integer if possible
                        try:
                            stock_provider_a = int(stock_provider_a) if stock_provider_a else 0
                        except (ValueError, TypeError):
                            stock_provider_a = 0
                        
                        # Keep stock_ProviderB as-is (can be integer, string, or n/a)
                        if not stock_provider_b:
                            stock_provider_b = 0
                        elif stock_provider_b.isdigit():
                            stock_provider_b = int(stock_provider_b)
                        # Otherwise keep as string ("in stock", "out of stock", "n/a")
                        
                        existing_products[product_id] = {
                            'name': row['brand/name'],
                            'price': float(row['price']) if row['price'] else 0.0,
                            'stock_ProviderA': stock_provider_a,
                            'stock_ProviderB': stock_provider_b,
                            'ProviderA': row['ProviderA'],
                            'ProviderB': row['ProviderB'],
                            'current_status': row['current_status'],
                            'last_updated': row['last_updated']
                        }
        except Exception as e:
            logging.error(f"Error loading existing main database: {e}")
        
        return existing_products
    

    def track_provider_b_product_changes(self, current_products, file_products, date, event_counter, all_products_ever_seen):
        """Track changes for ProviderB products and update current state"""
        changes = []
        
        # Get current and file product references
        current_refs = set(current_products.keys())
        file_refs = set(file_products.keys())
        
        # If no ProviderB data for this date, don't process removals
        if not file_products:
            return changes
        
        # New products (first time seen or re-added)
        new_products = file_refs - current_refs
        for ref in new_products:
            # Check if this product was ever seen before
            if ref in all_products_ever_seen:
                event_type = "re-added"  # Product was seen before but removed
                previous_status = "removed"
            else:
                event_type = "added"  # First time seeing this product
                previous_status = "none"  # Never existed before
            
            # Add to ever-seen set
            all_products_ever_seen.add(ref)
            
            # Determine status based on stock value
            stock_status = self.determine_stock_status(file_products[ref]['stock'])
            
            # Update current state - ProviderB products get ProviderB=YES, ProviderA=NO
            product_data = file_products[ref]
            brand_name = product_data.get('brand', f'Unknown Product {ref}')
            
            current_products[ref] = {
                'name': brand_name,  # Use 'brand' from CSV with fallback
                'price': product_data['price'],
                'stock_ProviderA': 0,  # ProviderB products have no ProviderA stock
                'stock_ProviderB': product_data['stock'],
                'ProviderA': 'NO',     # ProviderB products are not in ProviderA
                'ProviderB': 'YES',    # ProviderB products are in ProviderB
                'current_status': stock_status,
                'last_updated': date.strftime('%Y-%m-%d')
            }
            
            # Log the change
            changes.append({
                'event_id': event_counter,
                'product_id': ref,
                'event_type': event_type,
                'event_date': date.strftime('%Y-%m-%d'),
                'provider': 'ProviderB',
                'name': brand_name,  # Use safe brand name
                'price': product_data['price'],
                'stock': product_data['stock'],
                'previous_status': previous_status,
                'new_status': stock_status
            })
            event_counter += 1
        
        # Updated products (exist in both current and file)
        updated_products = current_refs & file_refs
        for ref in updated_products:
            # Add to ever-seen set
            all_products_ever_seen.add(ref)
            
            old_data = current_products[ref]
            new_data = file_products[ref]
            
            # Define brand_name early for use in changelog entries
            brand_name = new_data.get('brand', f'Unknown Product {ref}')
            
            # Check if this product was previously removed and is now being re-added
            if old_data['current_status'] == 'removed':
                # This is a re-added product, not an updated product
                # Log the re-addition first
                changes.append({
                    'event_id': event_counter,
                    'product_id': ref,
                    'event_type': 're-added',
                    'event_date': date.strftime('%Y-%m-%d'),
                    'provider': 'ProviderB',
                    'name': brand_name,
                    'price': new_data['price'],
                    'stock': new_data['stock'],
                    'previous_status': 'removed',
                    'new_status': self.determine_stock_status(new_data['stock'])
                })
                event_counter += 1
                
                # Update the product data
                old_data['name'] = brand_name
                old_data['price'] = new_data['price']
                old_data['stock_ProviderA'] = 0
                old_data['stock_ProviderB'] = new_data['stock']
                old_data['ProviderA'] = 'NO'
                old_data['ProviderB'] = 'YES'
                old_data['current_status'] = self.determine_stock_status(new_data['stock'])
                old_data['last_updated'] = date.strftime('%Y-%m-%d')
                continue  # Skip the normal update logic for re-added products
            
            # Check for price changes with 2 decimal places precision
            old_price = float(old_data['price']) if isinstance(old_data['price'], (str, int)) else old_data['price']
            new_price = float(new_data['price']) if isinstance(new_data['price'], (str, int)) else new_data['price']
            
            # Use 0.01 tolerance for 2 decimal places precision (prices like x.yy)
            price_changed = abs(old_price - new_price) > 0.01
            
            if price_changed:
                if new_price > old_price:
                    event_type = "price_increase"
                else:
                    event_type = "price_decrease"
                
                # Calculate the new status for the changelog entry
                new_status_for_changelog = self.determine_stock_status(new_data['stock'])
                
                changes.append({
                    'event_id': event_counter,
                    'product_id': ref,
                    'event_type': event_type,
                    'event_date': date.strftime('%Y-%m-%d'),
                    'provider': 'ProviderB',
                    'name': brand_name,
                    'price': new_data['price'],
                    'stock': new_data['stock'],
                    'previous_status': old_data['current_status'],
                    'new_status': new_status_for_changelog
                })
                event_counter += 1
            
            # Check for stock changes
            stock_changed = old_data['stock_ProviderB'] != new_data['stock']
            if stock_changed:
                # Determine if it's an increase or decrease
                old_stock = old_data['stock_ProviderB']
                new_stock = new_data['stock']
                
                # Handle different stock value types for comparison
                if self._is_stock_increase(old_stock, new_stock):
                    event_type = "stock_increase"
                else:
                    event_type = "stock_decrease"
                
                # Calculate the new status for the changelog entry
                new_status_for_changelog = self.determine_stock_status(new_data['stock'])
                
                changes.append({
                    'event_id': event_counter,
                    'product_id': ref,
                    'event_type': event_type,
                    'event_date': date.strftime('%Y-%m-%d'),
                    'provider': 'ProviderB',
                    'name': brand_name,
                    'price': new_data['price'],
                    'stock': new_data['stock'],
                    'previous_status': old_data['current_status'],
                    'new_status': new_status_for_changelog
                })
                event_counter += 1
            
            # Always determine and update status based on stock value for ProviderB products
            new_status = self.determine_stock_status(new_data['stock'])
            
            # Update current state - ProviderB products get ProviderB=YES, ProviderA=NO
            old_data['name'] = brand_name  # Update name from brand with fallback
            old_data['price'] = new_data['price']
            old_data['stock_ProviderA'] = 0  # ProviderB products have no ProviderA stock
            old_data['stock_ProviderB'] = new_data['stock']
            old_data['ProviderA'] = 'NO'     # ProviderB products are not in ProviderA
            old_data['ProviderB'] = 'YES'    # ProviderB products are in ProviderB
            old_data['current_status'] = new_status  # Always update status
            old_data['last_updated'] = date.strftime('%Y-%m-%d')
        
        # Removed products (exist in current but not in file)
        # Only mark as removed if the product was previously available in ProviderB
        removed_products = current_refs - file_refs
        for ref in removed_products:
            # Only mark as removed if this product was previously available in ProviderB
            # AND it's not already marked as removed
            if (current_products[ref]['ProviderB'] == 'YES' and 
                current_products[ref]['current_status'] in ['active', 'out_of_stock']):
                
                # Store previous status before updating
                previous_status = current_products[ref]['current_status']
                
                # Update current state
                current_products[ref]['current_status'] = 'removed'
                current_products[ref]['ProviderB'] = 'NO'
                current_products[ref]['last_updated'] = date.strftime('%Y-%m-%d')
                
                # Log the removal
                changes.append({
                    'event_id': event_counter,
                    'product_id': ref,
                    'event_type': 'removed',
                    'event_date': date.strftime('%Y-%m-%d'),
                    'provider': 'ProviderB',
                    'name': current_products[ref]['name'],
                    'price': current_products[ref]['price'],
                    'stock': 0,
                    'previous_status': previous_status,
                    'new_status': 'removed'
                })
                event_counter += 1
            else:
                # Product not in current ProviderB feed but wasn't in ProviderB before
                # Just update the last_updated timestamp, don't change status
                current_products[ref]['last_updated'] = date.strftime('%Y-%m-%d')
        
        return changes
    
    def insert_provider_b_changes_chronologically(self, changelog_file, provider_b_changes):
        """Insert ProviderB changes chronologically into existing changelog"""
        try:
            # Read existing changelog
            existing_changes = []
            if os.path.exists(changelog_file):
                with open(changelog_file, 'r', encoding='utf-8', newline='') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        existing_changes.append(row)
            
            # Add ProviderB changes
            for change in provider_b_changes:
                existing_changes.append(change)
            
            # Sort all changes by event_date and event_id
            existing_changes.sort(key=lambda x: (x['event_date'], int(x['event_id'])))
            
            # Write updated changelog
            with open(changelog_file, 'w', encoding='utf-8', newline='') as f:
                if existing_changes:
                    fieldnames = existing_changes[0].keys()
                    writer = csv.DictWriter(f, fieldnames=fieldnames)
                    writer.writeheader()
                    writer.writerows(existing_changes)
            
        except Exception as e:
            logging.error(f"Error inserting ProviderB changes chronologically: {e}")
            raise e
    
    def migrate_provider_a_products(self, database_folder):
        """Migrate all ProviderA product files chronologically to track lifecycle"""
        try:
            provider_a_products_path = os.path.join(self.base_path, "ProviderA", "Products")
            
            if not os.path.exists(provider_a_products_path):
                logging.warning(f"ProviderA Products folder not found: {provider_a_products_path}")
                logging.debug(f"⚠ ProviderA Products folder not found: {provider_a_products_path}")
                return
            
            # Get all product files sorted by date
            product_files = self.get_sorted_product_files(provider_a_products_path)
            
            if not product_files:
                logging.warning("No ProviderA product files found")
                logging.debug("⚠ No ProviderA product files found")
                return
            
            logging.debug(f"📁 Found {len(product_files)} ProviderA product files to process")
            logging.info(f"Processing {len(product_files)} ProviderA product files")
            
            # Track current state and all changes
            current_products = {}
            all_products_ever_seen = set()  # Track all products that have ever been seen
            all_changes = []
            event_counter = 1
            
            database_main_file = os.path.join(database_folder, "A_database_main.csv")
            changelog_file = os.path.join(database_folder, "B_database_changelog.csv")
            
            # Process files chronologically
            for i, (date, file_path) in enumerate(product_files):
                logging.debug(f"📄 Processing file {i+1}/{len(product_files)}: {os.path.basename(file_path)}")
                logging.info(f"Processing file: {file_path}")
                
                # Parse current file
                file_products = self.parse_provider_a_product_file(file_path)
                
                # Track changes and update current state
                changes = self.track_product_changes(current_products, file_products, date, event_counter, all_products_ever_seen)
                all_changes.extend(changes)
                event_counter += len(changes)
                
                # Update progress
                progress = ((i + 1) / len(product_files)) * 100
                logging.debug(f"⏳ Progress: {progress:.1f}%")
            
            # Write current state to main database (only if ProviderB migration hasn't completed)
            if not self.provider_b_migration_completed:
                self.write_current_state_to_database(database_main_file, current_products)
            else:
                logging.info("Skipping ProviderA database write - ProviderB migration already completed")
                logging.debug("⏭️  Skipping ProviderA database write - ProviderB migration already completed")
            
            # Write all changes to changelog
            self.write_changes_to_changelog(changelog_file, all_changes)
            
            logging.debug(f"✅ Successfully migrated {len(current_products)} ProviderA products with {len(all_changes)} change events")
            logging.info(f"Successfully migrated {len(current_products)} ProviderA products with {len(all_changes)} change events")
            
        except Exception as e:
            logging.error(f"Failed to migrate ProviderA products: {e}")
            logging.debug(f"✗ Failed to migrate ProviderA products: {e}")
            raise e
    
    def get_sorted_product_files(self, products_path):
        """Get all product files sorted by date (oldest first)"""
        try:
            files = []
            for filename in os.listdir(products_path):
                if filename.startswith("product_") and filename.endswith(".txt"):
                    # Extract date from filename (product_YYYY-MM-DD.txt)
                    date_str = filename.replace("product_", "").replace(".txt", "")
                    try:
                        # Parse date to ensure it's valid
                        datetime.strptime(date_str, "%Y-%m-%d")
                        file_path = os.path.join(products_path, filename)
                        files.append((date_str, file_path))
                    except ValueError:
                        logging.warning(f"Invalid date format in filename: {filename}")
                        continue
            
            # Sort by date (oldest first)
            files.sort(key=lambda x: x[0])
            return files
            
        except Exception as e:
            logging.error(f"Failed to get sorted product files: {e}")
            return []
    
    def parse_provider_a_product_file(self, file_path):
        """Parse a ProviderA product file and extract product data"""
        products = {}
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                current_ref = None
                current_name = None
                current_price = None
                current_stock = None
                
                for line in f:
                    line = line.strip()
                    
                    if line.startswith("Reference:"):
                        # Save previous product if exists
                        if current_ref and current_name and current_price is not None and current_stock is not None:
                            products[current_ref] = {
                                'name': current_name,
                                'price': current_price,
                                'stock': current_stock
                            }
                        
                        # Start new product
                        current_ref = line.split("Reference:")[1].strip()
                        current_name = None
                        current_price = None
                        current_stock = None
                        
                    elif line.startswith("Name:"):
                        current_name = line.split("Name:")[1].strip()
                        
                    elif line.startswith("Price:"):
                        price_str = line.split("Price:")[1].strip()
                        # Clean price string - handle Romanian format (comma as decimal, dot as thousands)
                        # Remove currency symbols and extra spaces
                        price_str = re.sub(r"[^\d,.]", "", price_str)
                        
                        # Handle Romanian number format: 2.185,32 -> 2185.32
                        if ',' in price_str and '.' in price_str:
                            # Both comma and dot present - assume dot is thousands separator
                            # Split by comma to get decimal part
                            parts = price_str.split(',')
                            if len(parts) == 2:
                                integer_part = parts[0].replace('.', '')  # Remove thousands separators
                                decimal_part = parts[1]
                                price_str = f"{integer_part}.{decimal_part}"
                        elif ',' in price_str:
                            # Only comma present - treat as decimal separator
                            price_str = price_str.replace(',', '.')
                        # If only dot present, assume it's already in correct format
                        
                        try:
                            current_price = float(price_str)
                        except ValueError:
                            logging.warning(f"Could not parse price '{line.split('Price:')[1].strip()}' -> '{price_str}'")
                            current_price = 0.0
                            
                    elif line.startswith("Stock:"):
                        stock_str = line.split("Stock:")[1].strip()
                        # Clean stock string
                        stock_str = re.sub(r"\D", "", stock_str)
                        try:
                            current_stock = int(stock_str)
                        except ValueError:
                            current_stock = 0
                
                # Don't forget the last product
                if current_ref and current_name and current_price is not None and current_stock is not None:
                    products[current_ref] = {
                        'name': current_name,
                        'price': current_price,
                        'stock': current_stock
                    }
                    
        except Exception as e:
            logging.error(f"Failed to parse product file {file_path}: {e}")
            
        return products
    
    def track_product_changes(self, current_products, file_products, date, event_counter, all_products_ever_seen):
        """Track all changes between current state and file data"""
        changes = []
        current_refs = set(current_products.keys())
        file_refs = set(file_products.keys())
        
        # New products (first time seen or re-added)
        new_products = file_refs - current_refs
        for ref in new_products:
            # Check if this product was ever seen before
            if ref in all_products_ever_seen:
                event_type = "re-added"  # Product was seen before but removed
                previous_status = "removed"
            else:
                event_type = "added"  # First time seeing this product
                previous_status = "none"  # Never existed before
            
            # Add to ever-seen set
            all_products_ever_seen.add(ref)
            
            # Determine status based on stock level
            stock_status = 'out_of_stock' if file_products[ref]['stock'] == 0 else 'active'
            
            # Update current state - ProviderA products get ProviderA=YES, ProviderB=NO
            current_products[ref] = {
                'name': file_products[ref]['name'],
                'price': file_products[ref]['price'],
                'stock_ProviderA': file_products[ref]['stock'],
                'stock_ProviderB': 0,  # ProviderA products have no ProviderB stock
                'ProviderA': 'YES',    # ProviderA products are in ProviderA
                'ProviderB': 'NO',     # ProviderA products are not in ProviderB
                'current_status': stock_status,
                'last_updated': date
            }
            
            # Log the change
            changes.append({
                'event_id': event_counter,
                'product_id': ref,
                'event_type': event_type,
                'event_date': date,
                'provider': 'ProviderA',
                'name': file_products[ref]['name'],
                'price': file_products[ref]['price'],
                'stock': file_products[ref]['stock'],
                'previous_status': previous_status,
                'new_status': stock_status
            })
            event_counter += 1
        
        # Updated products (existing products with changes)
        existing_products = file_refs & current_refs
        for ref in existing_products:
            # Add to ever-seen set (in case it wasn't there before)
            all_products_ever_seen.add(ref)
            old_data = current_products[ref]
            new_data = file_products[ref]
            
            # Check if this product was previously removed and is now being re-added
            if old_data['current_status'] == 'removed':
                # This is a re-added product, not an updated product
                # Log the re-addition first
                stock_status = 'out_of_stock' if new_data['stock'] == 0 else 'active'
                changes.append({
                    'event_id': event_counter,
                    'product_id': ref,
                    'event_type': 're-added',
                    'event_date': date,
                    'provider': 'ProviderA',
                    'name': new_data['name'],
                    'price': new_data['price'],
                    'stock': new_data['stock'],
                    'previous_status': 'removed',
                    'new_status': stock_status
                })
                event_counter += 1
                
                # Update the product data
                current_products[ref].update({
                    'name': new_data['name'],
                    'price': new_data['price'],
                    'stock_ProviderA': new_data['stock'],
                    'stock_ProviderB': 0,
                    'ProviderA': 'YES',
                    'ProviderB': 'NO',
                    'current_status': stock_status,
                    'last_updated': date
                })
                continue  # Skip the normal update logic for re-added products
            
            # Check for specific changes with 2 decimal places precision
            old_price = float(old_data['price']) if isinstance(old_data['price'], (str, int)) else old_data['price']
            new_price = float(new_data['price']) if isinstance(new_data['price'], (str, int)) else new_data['price']
            
            # Use 0.01 tolerance for 2 decimal places precision (prices like x.yy)
            price_changed = abs(old_price - new_price) > 0.01
            stock_changed = old_data['stock_ProviderA'] != new_data['stock']
            
            # Determine status based on stock level
            stock_status = 'out_of_stock' if new_data['stock'] == 0 else 'active'
            
            # Always update current state for existing products - ProviderA products get ProviderA=YES, ProviderB=NO
            current_products[ref].update({
                'price': new_data['price'],
                'stock_ProviderA': new_data['stock'],
                'stock_ProviderB': 0,  # ProviderA products have no ProviderB stock
                'ProviderA': 'YES',    # ProviderA products are in ProviderA
                'ProviderB': 'NO',     # ProviderA products are not in ProviderB
                'current_status': stock_status,  # Set status based on stock level
                'last_updated': date
            })
            
            # Log specific change events
            if price_changed:
                event_type = 'price_increase' if new_price > old_price else 'price_decrease'
                changes.append({
                    'event_id': event_counter,
                    'product_id': ref,
                    'event_type': event_type,
                    'event_date': date,
                    'provider': 'ProviderA',
                    'name': new_data['name'],
                    'price': new_data['price'],
                    'stock': new_data['stock'],
                    'previous_status': old_data['current_status'],
                    'new_status': stock_status
                })
                event_counter += 1
            
            if stock_changed:
                event_type = 'stock_increase' if new_data['stock'] > old_data['stock_ProviderA'] else 'stock_decrease'
                changes.append({
                    'event_id': event_counter,
                    'product_id': ref,
                    'event_type': event_type,
                    'event_date': date,
                    'provider': 'ProviderA',
                    'name': new_data['name'],
                    'price': new_data['price'],
                    'stock': new_data['stock'],
                    'previous_status': old_data['current_status'],
                    'new_status': stock_status
                })
                event_counter += 1
        
        # Removed products (no longer in current file)
        removed_products = current_refs - file_refs
        for ref in removed_products:
            # Only mark as removed if it was previously available in ProviderA
            # AND it's not already marked as removed
            if (current_products[ref]['ProviderA'] == 'YES' and 
                current_products[ref]['current_status'] in ['active', 'out_of_stock']):
                
                # Store previous status before changing it
                previous_status = current_products[ref]['current_status']
                
                # Update current state
                current_products[ref]['current_status'] = 'removed'
                current_products[ref]['ProviderA'] = 'NO'
                current_products[ref]['last_updated'] = date
                
                # Log the change
                changes.append({
                    'event_id': event_counter,
                    'product_id': ref,
                    'event_type': 'removed',
                    'event_date': date,
                    'provider': 'ProviderA',
                    'name': current_products[ref]['name'],
                    'price': current_products[ref]['price'],
                    'stock': current_products[ref]['stock_ProviderA'],
                    'previous_status': previous_status,
                    'new_status': 'removed'
                })
                event_counter += 1
            else:
                # Product not in current ProviderA feed but wasn't in ProviderA before
                # Just update the last_updated timestamp, don't change status
                current_products[ref]['last_updated'] = date
        
        return changes
    
    def write_current_state_to_database(self, database_file, current_products):
        """Write current state to main database"""
        import time
        
        max_retries = 3
        retry_delay = 1
        
        for attempt in range(max_retries):
            try:
                # Check if file is locked by trying to open it
                try:
                    with open(database_file, 'r') as test_file:
                        pass  # File is readable, try to write
                except PermissionError:
                    if attempt < max_retries - 1:
                        logging.warning(f"Database file is locked, retrying in {retry_delay} seconds... (attempt {attempt + 1}/{max_retries})")
                        time.sleep(retry_delay)
                        retry_delay *= 2  # Exponential backoff
                        continue
                    else:
                        raise PermissionError(f"Database file is locked and cannot be written to: {database_file}")
                
                # Write to database
                with open(database_file, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    
                    # Write headers
                    writer.writerow([
                        "ID",
                        "brand/name",
                        "price",
                        "stock_ProviderA",
                        "stock_ProviderB",
                        "ProviderA",
                        "ProviderB",
                        "current_status",
                        "last_updated"
                    ])
                    
                    # Write current product data
                    for ref, data in current_products.items():
                        # Debug logging for ProviderB products
                        if data['ProviderB'] == 'YES':
                            logging.info(f"Writing ProviderB product {ref}: stock_ProviderB={data['stock_ProviderB']}, status={data['current_status']}")
                        
                        writer.writerow([
                            ref,  # ID
                            data['name'],  # brand/name
                            data['price'],  # price
                            data['stock_ProviderA'],  # stock_ProviderA
                            data['stock_ProviderB'],  # stock_ProviderB
                            data['ProviderA'],  # ProviderA
                            data['ProviderB'],  # ProviderB
                            data['current_status'],  # current_status
                            data['last_updated']  # last_updated
                        ])
                
                logging.info(f"Successfully wrote {len(current_products)} products to database")
                return  # Success, exit retry loop
                
            except PermissionError as e:
                if attempt < max_retries - 1:
                    logging.warning(f"Permission denied, retrying in {retry_delay} seconds... (attempt {attempt + 1}/{max_retries})")
                    time.sleep(retry_delay)
                    retry_delay *= 2  # Exponential backoff
                else:
                    logging.error(f"Failed to write current state to database after {max_retries} attempts: {e}")
                    raise e
            except Exception as e:
                logging.error(f"Failed to write current state to database: {e}")
                raise e
    
    def write_changes_to_changelog(self, changelog_file, all_changes):
        """Write all changes to changelog database"""
        try:
            with open(changelog_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                
                # Write headers
                writer.writerow([
                    "event_id",
                    "product_id",
                    "event_type",
                    "event_date",
                    "provider",
                    "name",
                    "price",
                    "stock",
                    "previous_status",
                    "new_status"
                ])
                
                # Write all change events
                for change in all_changes:
                    writer.writerow([
                        change['event_id'],
                        change['product_id'],
                        change['event_type'],
                        change['event_date'],
                        change['provider'],
                        change['name'],
                        change['price'],
                        change['stock'],
                        change['previous_status'],
                        change['new_status']
                    ])
                    
        except Exception as e:
            logging.error(f"Failed to write changes to changelog: {e}")
            raise e
    
    
    def update_tracking_display(self):
        """Update the tracking display in the tracking tab"""
        if not self.low_movement_tracker:
            return
        
        # Update all displays
        self.display_statistics()
        self.display_raw_data()
        
        # Try to load latest report if available
        try:
            latest_data = self.low_movement_tracker.read_latest_report()
            if latest_data:
                self.display_movement_report(latest_data)
        except:
            pass  # No report available yet

    def request_todays_data(self):
        """Request today's data using parallel extraction pipeline"""
        try:
            # Show progress dialog
            progress_dialog = self.create_progress_dialog("Fetching Today's Data", "Initializing parallel extraction...")

            def fetch_data_parallel():
                try:
                    # Step 1: Load reference files
                    progress_dialog.update_progress(10, "Loading reference files...")
                    progress_dialog.add_log_message("Loading reference files...")
                    listed_refs = self.load_reference_files()
                    progress_dialog.add_log_message(f"Loaded {len(listed_refs)} listed references")

                    # Step 2: Setup parallel extraction
                    progress_dialog.update_progress(15, "Setting up parallel extraction...")
                    progress_dialog.add_log_message("Setting up parallel extraction...")
                    today = datetime.now().strftime('%Y-%m-%d')
                    
                    # Create paths
                    provider_a_path = os.path.join(self.base_path, "ProviderA", "Products")
                    provider_b_path = os.path.join(self.base_path, "ProviderB", "Products")
                    os.makedirs(provider_a_path, exist_ok=True)
                    os.makedirs(provider_b_path, exist_ok=True)
                    
                    # Check if files already exist
                    provider_a_file_today = os.path.join(provider_a_path, f"product_{today}.txt")
                    
                    # Import parallel extraction manager
                    from parallel_extraction_manager import ParallelExtractionManager
                    
                    # Create extraction manager
                    extraction_manager = ParallelExtractionManager()
                    
                    # Add ProviderA extraction task (if needed)
                    if not os.path.exists(provider_a_file_today):
                        progress_dialog.add_log_message("ProviderA file not found - will extract new data")
                        from Combined import download_and_extract
                        extraction_manager.add_task("ProviderA", download_and_extract, provider_a_path)
                    else:
                        progress_dialog.add_log_message(f"ProviderA file already exists: {os.path.basename(provider_a_file_today)}")
                        logging.info(f"ProviderA file already exists: {provider_a_file_today}")
                    
                    # Add ProviderB extraction task (always run since no file is created)
                    progress_dialog.add_log_message("Adding ProviderB extraction task")
                    # Import and run ProviderB scrapers
                    import site_ProviderB
                    import product_list_provider_b
                    
                    def provider_b_extraction():
                        """Wrapper function for ProviderB extraction"""
                        try:
                            # Run ProviderB scrapers
                            site_ProviderB.main()
                            product_list_provider_b.main()
                            
                            return {
                                "status": "success", 
                                "message": "ProviderB extraction completed"
                            }
                        except Exception as e:
                            return {"status": "error", "message": str(e)}
                    
                    extraction_manager.add_task("ProviderB", provider_b_extraction)
                    
                    # Step 3: Execute parallel extraction
                    if extraction_manager.total_tasks > 0:
                        progress_dialog.update_progress(20, f"Starting parallel extraction ({extraction_manager.total_tasks} tasks)...")
                        progress_dialog.add_log_message(f"Starting parallel extraction with {extraction_manager.total_tasks} tasks...")
                        
                        # Create progress callback for parallel extraction
                        def parallel_progress_callback(progress):
                            """Update progress dialog with parallel extraction status"""
                            if progress['total_tasks'] > 0:
                                # Calculate progress: 20% to 50% for extraction
                                extraction_progress = 20 + (progress['percentage'] * 0.3)  # 30% of total progress
                                status_text = f"Parallel extraction: {progress['status']}"
                                
                                # Add detailed status for each task
                                for task_name, task_result in progress['results'].items():
                                    status_text += f"\n✓ {task_name}: Completed"
                                    # Add log message for completed tasks
                                    progress_dialog.add_log_message(f"✓ {task_name} extraction completed")
                                
                                for task_name, error in progress['errors'].items():
                                    status_text += f"\n✗ {task_name}: Failed - {error}"
                                    # Add log message for failed tasks
                                    progress_dialog.add_log_message(f"✗ {task_name} extraction failed: {error}")
                                
                                progress_dialog.update_progress(extraction_progress, status_text)
                        
                        # Execute all tasks in parallel
                        extraction_results = extraction_manager.execute_all(max_workers=2)
                        
                        # Log results
                        for task_name, result in extraction_results.items():
                            logging.info(f"{task_name} extraction completed: {result}")
                        
                        # Check for errors
                        if extraction_manager.errors:
                            error_msg = "Some extractions failed:\n"
                            for task_name, error in extraction_manager.errors.items():
                                error_msg += f"• {task_name}: {error}\n"
                            logging.warning(error_msg)
                    else:
                        # No extraction needed - files already exist
                        progress_dialog.update_progress(50, "All data files already exist - skipping extraction")
                        progress_dialog.add_log_message("All data files already exist - skipping extraction")
                        logging.info("All data files already exist - no extraction needed")
                    
                    # Step 4: Compare data (only ProviderA for now)
                    if extraction_manager.total_tasks > 0:
                        progress_dialog.update_progress(60, "Comparing data...")
                        progress_dialog.add_log_message("Comparing data from extracted files...")
                    else:
                        progress_dialog.update_progress(60, "Comparing data (using existing files)...")
                        progress_dialog.add_log_message("Comparing data using existing files...")
                    product_file_past = self.get_latest_file(provider_a_path, "product_", exclude_file=provider_a_file_today)

                    if product_file_past:
                        past_date = os.path.basename(product_file_past).split("_")[1].split(".")[0]

                        # Create output folders
                        differences_folder = os.path.join(self.base_path, "ProviderA", "Differences")
                        unlisted_folder = os.path.join(self.base_path, "ProviderA", "Unlisted")
                        os.makedirs(differences_folder, exist_ok=True)
                        os.makedirs(unlisted_folder, exist_ok=True)

                        # Generate comparison files
                        differences_file = os.path.join(differences_folder, f"differences_{past_date}_{today}.txt")
                        unlisted_file = os.path.join(unlisted_folder, f"unlisted_{past_date}_{today}.txt")

                        progress_dialog.add_log_message(f"Generating comparison files for {past_date} to {today}")
                        from Difference import compare_Info
                        compare_Info(product_file_past, provider_a_file_today, differences_file, past_date,
                                     listed_refs, unlisted_file)
                        progress_dialog.add_log_message("Comparison files generated successfully")

                        progress_dialog.update_progress(80, "Processing data...")
                        progress_dialog.add_log_message("Updating GUI displays...")

                        # Update GUI displays
                        self.update_tracking_display()
                        progress_dialog.add_log_message("GUI displays updated successfully")

                        progress_dialog.update_progress(100, "Pipeline completed!")
                        progress_dialog.add_log_message("🎉 Data pipeline completed successfully!")

                        # Show success message with parallel results
                        success_msg = f"Complete data pipeline finished!\n\n"
                        success_msg += f"• ProviderA data: {provider_a_file_today}\n"
                        success_msg += f"• ProviderB data: {provider_b_path}\n"
                        success_msg += f"• Differences: {differences_file}\n"
                        success_msg += f"• Unlisted: {unlisted_file}\n\n"
                        
                        # Add parallel extraction summary
                        if extraction_manager.total_tasks > 0:
                            overall_status = extraction_manager.get_overall_status()
                            success_msg += f"Parallel Extraction Summary:\n"
                            success_msg += f"• Total tasks: {overall_status['total_tasks']}\n"
                            success_msg += f"• Completed: {overall_status['completed_tasks']}\n"
                            success_msg += f"• Failed: {overall_status['failed_tasks']}\n"
                            success_msg += f"• Success rate: {overall_status['success_rate']:.1f}%\n\n"
                        
                        success_msg += "All systems refreshed with new data!"
                        
                        progress_dialog.destroy()
                        messagebox.showinfo("Success", success_msg)
                    else:
                        progress_dialog.update_progress(100, "Pipeline completed!")
                        progress_dialog.add_log_message("Pipeline completed - no previous data for comparison")
                        progress_dialog.destroy()
                        messagebox.showinfo("Success", "Data pipeline completed! No previous data for comparison.")

                except Exception as e:
                    progress_dialog.add_log_message(f"❌ Pipeline failed with error: {e}")
                    progress_dialog.destroy()
                    messagebox.showerror("Error", f"Pipeline failed: {e}")
                    logging.error(f"Pipeline error: {e}")

            # Run in background thread
            pipeline_thread = threading.Thread(target=fetch_data_parallel)
            pipeline_thread.daemon = True
            pipeline_thread.start()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to start pipeline: {e}")
            logging.error(f"Pipeline start error: {e}")
    
    def add_product_list_from_website(self):
        """Add product list from website (placeholder)"""
        file_path = filedialog.askopenfilename(
            title="Select Product List File", 
            filetypes=[("Text Files", "*.txt"), ("Excel Files", "*.xls;*.xlsx"), ("CSV Files", "*.csv")]
        )
        if file_path:
            messagebox.showinfo("Info", f"File selected: {file_path}\nThis would process the selected file.")
    
    
    def browse_file(self):
        """Browse for a file to display"""
        file_path = filedialog.askopenfilename(
            title="Select File to Display",
            filetypes=[
                ("Text Files", "*.txt"),
                ("CSV Files", "*.csv"),
                ("All Files", "*.*")
            ]
        )
        if file_path:
            self.file_path_entry.delete(0, "end")
            self.file_path_entry.insert(0, file_path)
            self.load_file_content()
    
    def load_file_content(self):
        """Load and display the content of the selected file"""
        file_path = self.file_path_entry.get().strip()
        
        if not file_path:
            messagebox.showwarning("Warning", "Please enter a file path first.")
            return
        
        if not os.path.exists(file_path):
            messagebox.showerror("Error", f"File not found: {file_path}")
            return
        
        try:
            # Clear previous content
            self.content_text.delete("1.0", "end")
            
            # Get file info
            file_size = os.path.getsize(file_path)
            file_modified = datetime.fromtimestamp(os.path.getmtime(file_path))
            
            # Check file size (warn if very large)
            if file_size > 10 * 1024 * 1024:  # 10MB
                result = messagebox.askyesno(
                    "Large File Warning", 
                    f"File is {file_size / (1024*1024):.1f} MB. This may take a while to load. Continue?"
                )
                if not result:
                    return
            
            # Update file info label
            self.file_info_label.configure(
                text=f"File: {os.path.basename(file_path)} | "
                     f"Size: {file_size:,} bytes | "
                     f"Modified: {file_modified.strftime('%Y-%m-%d %H:%M:%S')}",
                text_color="white"
            )
            
            # Load file content based on file type
            if file_path.lower().endswith('.csv'):
                self._load_csv_content(file_path)
            else:
                self._load_text_content(file_path)
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load file: {e}")
            self.content_text.insert("1.0", f"Error loading file: {e}")
    
    def _load_text_content(self, file_path):
        """Load and display text file content"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Display content with syntax highlighting for common formats
            if file_path.lower().endswith('.txt'):
                # Simple text display
                self.content_text.insert("1.0", content)
            else:
                # Generic text display
                self.content_text.insert("1.0", content)
                
        except UnicodeDecodeError:
            # Try with different encoding
            try:
                with open(file_path, 'r', encoding='latin-1') as f:
                    content = f.read()
                self.content_text.insert("1.0", content)
            except Exception as e:
                self.content_text.insert("1.0", f"Error reading file with different encoding: {e}")
        except Exception as e:
            self.content_text.insert("1.0", f"Error reading file: {e}")
    
    def _load_csv_content(self, file_path):
        """Load and display CSV file content in a formatted table way"""
        try:
            import csv
            
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)
                rows = list(reader)
            
            if not rows:
                self.content_text.insert("1.0", "CSV file is empty.")
                return
            
            # Format CSV content as a table
            formatted_content = ""
            
            # Header row
            if rows:
                header = rows[0]
                data_rows = rows[1:]
                
                # Calculate column widths
                col_widths = []
                for i, col_name in enumerate(header):
                    max_width = len(str(col_name))
                    for row in data_rows:
                        if i < len(row):
                            max_width = max(max_width, len(str(row[i])))
                    col_widths.append(min(max_width + 2, 30))  # Cap at 30 chars
                
                # Format header
                formatted_content += "📊 CSV DATA TABLE\n"
                formatted_content += "=" * 80 + "\n"
                formatted_content += f"File: {os.path.basename(file_path)}\n"
                formatted_content += f"Total Rows: {len(data_rows)}\n"
                formatted_content += f"Columns: {len(header)}\n\n"
                
                # Column headers
                header_line = ""
                for i, col in enumerate(header):
                    header_line += f"{str(col):<{col_widths[i]}}"
                formatted_content += header_line + "\n"
                formatted_content += "-" * len(header_line) + "\n"
                
                # Data rows (limit to first 100 rows for performance)
                max_display_rows = len(data_rows)
                for i, row in enumerate(data_rows[:max_display_rows]):
                    data_line = ""
                    for j, cell in enumerate(row):
                        if j < len(col_widths):
                            data_line += f"{str(cell):<{col_widths[j]}}"
                    formatted_content += data_line + "\n"
                
                if len(data_rows) > max_display_rows:
                    formatted_content += f"\n... and {len(data_rows) - max_display_rows} more rows\n"
                
            
            self.content_text.insert("1.0", formatted_content)
            
        except Exception as e:
            self.content_text.insert("1.0", f"Error reading CSV file: {e}")
    
    def refresh_file_content(self):
        """Refresh the currently loaded file content"""
        current_file = self.file_path_entry.get().strip()
        if current_file and os.path.exists(current_file):
            self.load_file_content()
        else:
            messagebox.showinfo("Info", "No file currently loaded to refresh.")
    
    def browse_database_file(self):
        """Browse for a database file to display"""
        file_path = filedialog.askopenfilename(
            title="Select Database File to Display",
            filetypes=[
                ("CSV Files", "*.csv"),
                ("Database Files", "*.db"),
                ("SQLite Files", "*.sqlite"),
                ("All Files", "*.*")
            ],
            initialdir=os.path.join(self.base_path, "Database")
        )
        
        if file_path:
            self.db_file_path_entry.delete(0, "end")
            self.db_file_path_entry.insert(0, file_path)
            self.load_database_content()
    
    def load_database_content(self):
        """Load and display the content of the selected database file"""
        file_path = self.db_file_path_entry.get().strip()
        
        if not file_path:
            messagebox.showwarning("Warning", "Please enter a file path or browse for a file.")
            return
        
        if not os.path.exists(file_path):
            messagebox.showerror("Error", f"File not found: {file_path}")
            return
        
        try:
            # Clear the content text widget
            self.db_content_text.delete("1.0", "end")
            
            # Display file info
            file_size = os.path.getsize(file_path)
            file_size_mb = file_size / (1024 * 1024)
            
            self.db_content_text.insert("1.0", f"📁 DATABASE FILE: {os.path.basename(file_path)}\n")
            self.db_content_text.insert("end", f"📂 Path: {file_path}\n")
            self.db_content_text.insert("end", f"📊 Size: {file_size_mb:.2f} MB ({file_size:,} bytes)\n")
            self.db_content_text.insert("end", f"📅 Modified: {datetime.fromtimestamp(os.path.getmtime(file_path)).strftime('%Y-%m-%d %H:%M:%S')}\n")
            self.db_content_text.insert("end", "=" * 80 + "\n\n")
            
            # Check file extension and load accordingly
            file_ext = os.path.splitext(file_path)[1].lower()
            
            if file_ext == '.csv':
                self._load_csv_database_content(file_path)
            elif file_ext in ['.db', '.sqlite']:
                self._load_sqlite_database_content(file_path)
            else:
                # Try to load as text file
                self._load_text_database_content(file_path)
                
        except Exception as e:
            self.db_content_text.insert("end", f"❌ Error loading database file: {e}")
            logging.error(f"Error loading database file {file_path}: {e}")

    def _load_csv_database_content(self, file_path, max_display_rows=9999999, max_col_width=28):
        """Load CSV content and render a neat, aligned table into a Tkinter Text widget."""
        import csv, os, re
        from datetime import datetime

        # --- helpers -----------------------------------------------------------------
        def sniff_dialect(fp):
            with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                sample = f.read(4096)
            try:
                return csv.Sniffer().sniff(sample, delimiters=[",", ";", "\t", "|"])
            except Exception:
                class _D:
                    delimiter = ","

                return _D()

        num_re = re.compile(r"[+-]?(\d{1,3}([.,]\d{3})+|\d+)([.,]\d+)?$")

        def is_number(s: str) -> bool:
            if s is None: return False
            s = str(s).strip().replace(" ", "")
            return bool(num_re.fullmatch(s))

        def has_letters(s: str) -> bool:
            return bool(re.search(r"[A-Za-z]", str(s)))

        def is_date(s: str) -> bool:
            if s is None: return False
            s = str(s).strip()
            return bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", s))

        def is_yes_no(s: str) -> bool:
            return str(s).strip().upper() in {"YES", "NO"}

        def normalize_number_for_display(s: str) -> str:
            """Format numeric looking strings with spaces as thousands, dot as decimal."""
            t = str(s).strip().replace(" ", "")
            if t.count(",") and t.count("."):
                # EU style "1.234,56" -> "1234.56"
                t = t.replace(".", "").replace(",", ".")
            elif t.count(",") and not t.count("."):
                # Single comma -> could be decimal; infer by last group length
                tail = t.split(",")[-1]
                t = t.replace(",", "" if len(tail) == 3 else ".")
            try:
                v = float(t)
                if v.is_integer():
                    return f"{int(v):,}".replace(",", " ")
                return f"{v:,.2f}".replace(",", " ")
            except Exception:
                return str(s)

        def truncate(s: str, cap: int) -> str:
            s = str(s)
            if len(s) <= cap: return s
            if cap <= 1: return "…"
            return s[:cap - 1] + "…"

        # --- read --------------------------------------------------------------------
        try:
            dialect = sniff_dialect(file_path)
            with open(file_path, "r", encoding="utf-8", errors="ignore", newline="") as f:
                rows = list(csv.reader(f, dialect))
            if not rows:
                self.db_content_text.insert("end", "CSV file is empty.")
                return

            header = rows[0]
            data_rows = rows[1:]
            row_count, col_count = len(data_rows), len(header)
            sample_rows = data_rows[:min(max_display_rows, 2000)]

            # --- column typing --------------------------------------------------------
            header_lc = [h.strip().lower() for h in header]
            explicit_number_keys = {"price", "amount", "qty", "quantity", "stock", "stock_provider_a", "stock_provider_b", "cost",
                                    "total"}
            explicit_date_keys = {"date", "last_updated", "created_at", "updated_at"}
            explicit_bool_keys = {"provider_a", "provider_b"}

            col_type = ["text"] * col_count  # one of: text | number | date | bool

            for j, name_lc in enumerate(header_lc):
                name_clean = name_lc.replace(" ", "_")
                # explicit signals first
                if name_clean in explicit_bool_keys or any(k in name_clean for k in explicit_bool_keys):
                    col_type[j] = "bool"
                    continue
                if name_clean in explicit_date_keys or any(k in name_clean for k in explicit_date_keys):
                    col_type[j] = "date"
                    continue
                if name_clean in explicit_number_keys or any(k in name_clean for k in explicit_number_keys):
                    col_type[j] = "number"
                    continue
                if name_clean in {"id", "sku",
                                  "code"} or "id" in name_clean or "sku" in name_clean or "code" in name_clean:
                    col_type[j] = "text"
                    continue

                # infer from sample
                vals = [r[j] for r in sample_rows if j < len(r) and str(r[j]).strip() != ""]
                if not vals:
                    col_type[j] = "text"
                    continue

                num_like = sum(1 for v in vals if is_number(v))
                any_letters = any(has_letters(v) for v in vals)

                if num_like / max(1, len(vals)) >= 0.8 and not any_letters:
                    col_type[j] = "number"
                elif all(is_yes_no(v) for v in vals):
                    col_type[j] = "bool"
                elif all(is_date(v) for v in vals):
                    col_type[j] = "date"
                else:
                    col_type[j] = "text"

            # --- alignment per type ---------------------------------------------------
            aligns = []
            for j in range(col_count):
                t = col_type[j]
                if t == "number":
                    aligns.append("right")
                elif t == "bool":
                    aligns.append("center")
                elif t == "date":
                    aligns.append("right")
                else:
                    aligns.append("left")

            # --- compute widths (use display text prototype) --------------------------
            def display_text(j, cell):
                t = col_type[j]
                if t == "number":
                    return normalize_number_for_display(cell) if is_number(cell) else str(cell)
                return str(cell)

            col_widths = []
            for j, name in enumerate(header):
                w = min(len(str(name)), max_col_width)
                for r in sample_rows:
                    if j < len(r):
                        txt = display_text(j, r[j])
                        w = max(w, min(len(txt), max_col_width))
                col_widths.append(min(w + 2, max_col_width))  # small inner padding

            def pad(j, cell):
                width = col_widths[j]
                align = aligns[j]
                txt = display_text(j, cell)
                txt = truncate(txt, width)
                if align == "right":  return f"{txt:>{width}}"
                if align == "center": return f"{txt:^{width}}"
                return f"{txt:<{width}}"

            # --- meta header ----------------------------------------------------------
            file_size = os.path.getsize(file_path)
            size_mb = file_size / (1024 * 1024)
            mtime = datetime.fromtimestamp(os.path.getmtime(file_path)).strftime("%Y-%m-%d %H:%M:%S")

            meta = [
                f"📁 DATABASE FILE: {os.path.basename(file_path)}",
                f"📂 Path: {file_path}",
                f"📊 Size: {size_mb:.2f} MB ({file_size:,} bytes)".replace(",", " "),
                f"📅 Modified: {mtime}",
                "═" * 88,
                "",
                "📊 DATABASE CSV TABLE",
                "═" * 88,
                f"File: {os.path.basename(file_path)}",
                f"Total Rows: {row_count}",
                f"Columns: {col_count}",
                ""
            ]

            # header row + frame
            header_cells = [pad(i, h) for i, h in enumerate(header)]
            inner = " │ ".join(header_cells)
            top = "┌" + "─" * (len(inner) + 2) + "┐"
            sep = "├" + "─" * (len(inner) + 2) + "┤"
            bottom = "└" + "─" * (len(inner) + 2) + "┘"

            # --- render ---------------------------------------------------------------
            out = []
            out.extend(meta)
            out.append(top)
            out.append("│ " + inner + " │")
            out.append(sep)

            show_n = min(max_display_rows, row_count)
            for i in range(show_n):
                row = data_rows[i]
                cells = [pad(j, row[j] if j < len(row) else "") for j in range(col_count)]
                out.append("│ " + " │ ".join(cells) + " │")

            out.append(bottom)
            if row_count > show_n:
                out.append(f"\n… and {row_count - show_n} more rows (increase max_display_rows to see more).")

            self.db_content_text.delete("1.0", "end")
            self.db_content_text.insert("end", "\n".join(out))

        except Exception as e:
            self.db_content_text.insert("end", f"❌ Error reading CSV file: {e}")


    def _load_sqlite_database_content(self, file_path):
        """Load SQLite database content"""
        try:
            import sqlite3
            
            self.db_content_text.insert("end", "🗄️ SQLITE DATABASE CONTENT:\n\n")
            
            # Connect to database
            conn = sqlite3.connect(file_path)
            cursor = conn.cursor()
            
            # Get table names
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = cursor.fetchall()
            
            if not tables:
                self.db_content_text.insert("end", "No tables found in database.\n")
                return
            
            self.db_content_text.insert("end", f"📊 Found {len(tables)} table(s):\n")
            for table in tables:
                self.db_content_text.insert("end", f"  • {table[0]}\n")
            self.db_content_text.insert("end", "\n")
            
            # Show content of each table (limited)
            for table in tables[:5]:  # Limit to first 5 tables
                table_name = table[0]
                self.db_content_text.insert("end", f"📋 TABLE: {table_name}\n")
                self.db_content_text.insert("end", "-" * 50 + "\n")
                
                # Get table schema
                cursor.execute(f"PRAGMA table_info({table_name})")
                columns = cursor.fetchall()
                
                if columns:
                    self.db_content_text.insert("end", "Columns:\n")
                    for col in columns:
                        self.db_content_text.insert("end", f"  • {col[1]} ({col[2]})\n")
                    self.db_content_text.insert("end", "\n")
                
                # Get sample data (first 10 rows)
                cursor.execute(f"SELECT * FROM {table_name} LIMIT 10")
                rows = cursor.fetchall()
                
                if rows:
                    self.db_content_text.insert("end", "Sample data (first 10 rows):\n")
                    for row in rows:
                        self.db_content_text.insert("end", f"  {row}\n")
                else:
                    self.db_content_text.insert("end", "No data in table.\n")
                
                self.db_content_text.insert("end", "\n")
            
            if len(tables) > 5:
                self.db_content_text.insert("end", f"... and {len(tables) - 5} more tables (not shown)\n")
            
            conn.close()
            
        except ImportError:
            self.db_content_text.insert("end", "❌ SQLite3 module not available. Cannot read SQLite files.\n")
        except Exception as e:
            self.db_content_text.insert("end", f"❌ Error reading SQLite database: {e}")
    
    def _load_text_database_content(self, file_path):
        """Load text-based database content"""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
                content = file.read(50000)  # Limit to 50KB for performance
                
                self.db_content_text.insert("end", "📄 TEXT CONTENT:\n\n")
                self.db_content_text.insert("end", content)
                
                if len(content) == 50000:
                    self.db_content_text.insert("end", "\n\n... (truncated - showing first 50KB)")
                    
        except Exception as e:
            self.db_content_text.insert("end", f"❌ Error reading text file: {e}")
    
    def refresh_database_content(self):
        """Refresh the currently loaded database content"""
        current_file = self.db_file_path_entry.get().strip()
        if current_file and os.path.exists(current_file):
            self.load_database_content()
        else:
            messagebox.showinfo("Info", "No database file currently loaded to refresh.")
    
    def load_database_main(self):
        """Quick load database_main.csv file"""
        try:
            db_main_path = os.path.join(self.base_path, "Database", "A_database_main.csv")
            if os.path.exists(db_main_path):
                self.db_file_path_entry.delete(0, 'end')
                self.db_file_path_entry.insert(0, db_main_path)
                self.load_database_content()
            else:
                messagebox.showwarning("Warning", "database_main.csv not found in Database folder")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load database_main.csv: {e}")
    
    def load_database_changelog(self):
        """Quick load B_database_changelog.csv file"""
        try:
            changelog_path = os.path.join(self.base_path, "Database", "B_database_changelog.csv")
            if os.path.exists(changelog_path):
                self.db_file_path_entry.delete(0, 'end')
                self.db_file_path_entry.insert(0, changelog_path)
                self.load_database_content()
            else:
                messagebox.showwarning("Warning", "B_database_changelog.csv not found in Database folder")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load B_database_changelog.csv: {e}")
    
    def load_database_crossref(self):
        """Quick load cross_references.csv file"""
        try:
            crossref_path = os.path.join(self.base_path, "Database", "C_cross_references.csv")
            if os.path.exists(crossref_path):
                self.db_file_path_entry.delete(0, 'end')
                self.db_file_path_entry.insert(0, crossref_path)
                self.load_database_content()
            else:
                messagebox.showwarning("Warning", "cross_references.csv not found in Database folder")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load cross_references.csv: {e}")
    
    def load_latest_provider_a_data(self):
        """Load the latest ProviderA data file from Desktop/Extracted/ProviderA/Products with priority logic"""
        try:
            provider_a_path = os.path.join(self.base_path, "ProviderA", "Products")
            if not os.path.exists(provider_a_path):
                messagebox.showwarning("Warning", "ProviderA Products directory not found")
                return
            
            today = datetime.now().strftime('%Y-%m-%d')
            
            # Priority 1: Today's CSV file
            today_csv_files = [f for f in os.listdir(provider_a_path) if f.startswith(f"product_{today}") and f.endswith(".csv")]
            if today_csv_files:
                file_path = os.path.join(provider_a_path, today_csv_files[0])
                self.file_path_entry.delete(0, "end")
                self.file_path_entry.insert(0, file_path)
                self.load_file_content()
                return
            
            # Priority 2: Today's TXT file
            today_txt_files = [f for f in os.listdir(provider_a_path) if f.startswith(f"product_{today}") and f.endswith(".txt")]
            if today_txt_files:
                file_path = os.path.join(provider_a_path, today_txt_files[0])
                self.file_path_entry.delete(0, "end")
                self.file_path_entry.insert(0, file_path)
                self.load_file_content()
                return
            
            # Priority 3: Latest CSV file (any date)
            csv_files = [f for f in os.listdir(provider_a_path) if f.startswith("product_") and f.endswith(".csv")]
            if csv_files:
                latest_csv = max(csv_files, key=lambda f: f.split("_")[1].split(".")[0])
                file_path = os.path.join(provider_a_path, latest_csv)
                self.file_path_entry.delete(0, "end")
                self.file_path_entry.insert(0, file_path)
                self.load_file_content()
                return
            
            # Priority 4: Latest TXT file (any date)
            txt_files = [f for f in os.listdir(provider_a_path) if f.startswith("product_") and f.endswith(".txt")]
            if txt_files:
                latest_txt = max(txt_files, key=lambda f: f.split("_")[1].split(".")[0])
                file_path = os.path.join(provider_a_path, latest_txt)
                self.file_path_entry.delete(0, "end")
                self.file_path_entry.insert(0, file_path)
                self.load_file_content()
                return
            
            messagebox.showinfo("Info", "No ProviderA data files (CSV or TXT) found in Products directory")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load latest ProviderA data: {e}")
    
    def load_latest_provider_b_data(self):
        """Load the latest ProviderB data file from Desktop/Extracted/ProviderB/List (latest CSV)"""
        try:
            provider_b_path = os.path.join(self.base_path, "ProviderB", "List")
            if not os.path.exists(provider_b_path):
                messagebox.showwarning("Warning", "ProviderB List directory not found")
                return
            
            # Find the latest CSV file (including today's)
            csv_files = [f for f in os.listdir(provider_b_path) if f.endswith(".csv")]
            if csv_files:
                latest_csv = max(csv_files, key=lambda f: os.path.getmtime(os.path.join(provider_b_path, f)))
                file_path = os.path.join(provider_b_path, latest_csv)
                self.file_path_entry.delete(0, "end")
                self.file_path_entry.insert(0, file_path)
                self.load_file_content()
                return
            
            messagebox.showinfo("Info", "No ProviderB CSV files found in List directory")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load latest ProviderB data: {e}")
    
    def load_latest_differences(self):
        """Load the latest differences file"""
        try:
            differences_path = os.path.join(self.base_path, "ProviderA", "Differences")
            if not os.path.exists(differences_path):
                messagebox.showwarning("Warning", "Differences directory not found.")
                return
            
            # Find the latest differences file
            files = [f for f in os.listdir(differences_path) if f.startswith("differences_") and f.endswith(".txt")]
            if not files:
                messagebox.showinfo("Info", "No differences files found.")
                return
            
            # Get the latest file by modification time (more reliable than filename parsing)
            latest_file = max(files, key=lambda f: os.path.getmtime(os.path.join(differences_path, f)))
            file_path = os.path.join(differences_path, latest_file)
            
            # Update the file path entry and load content
            self.file_path_entry.delete(0, "end")
            self.file_path_entry.insert(0, file_path)
            self.load_file_content()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load latest differences: {e}")
    
    def load_latest_provider_a_differences(self):
        """Load the latest ProviderA differences file"""
        try:
            differences_path = os.path.join(self.base_path, "ProviderA", "Differences")
            #logging.debug(f"Looking for ProviderA differences in: {differences_path}")
            
            if not os.path.exists(differences_path):
                messagebox.showwarning("Warning", f"ProviderA differences directory not found: {differences_path}")
                logging.debug(f"Directory does not exist: {differences_path}")
                return
            
            # Find the latest differences file
            all_files = os.listdir(differences_path)
            #logging.debug(f"All files in directory: {all_files}")
            
            files = [f for f in all_files if f.startswith("differences_") and f.endswith(".txt")]
            #logging.debug(f"Filtered differences files: {files}")
            
            if not files:
                messagebox.showinfo("Info", f"No ProviderA differences files found in {differences_path}")
                logging.debug(f"No differences files found. Available files: {all_files}")
                return
            
            # Get the latest file by modification time (more reliable than filename parsing)
            latest_file = max(files, key=lambda f: os.path.getmtime(os.path.join(differences_path, f)))
            file_path = os.path.join(differences_path, latest_file)
            
            # Debug: Show selected file and its modification time
            mod_time = os.path.getmtime(file_path)
            #logging.debug(f"Selected ProviderA differences file: {latest_file} (modified: {datetime.fromtimestamp(mod_time)})")
            
            # Update the file path entry and load content
            self.file_path_entry.delete(0, "end")
            self.file_path_entry.insert(0, file_path)
            self.load_file_content()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load latest ProviderA differences: {e}")
            logging.debug(f"Error in load_latest_provider_a_differences: {e}")
            import traceback
            traceback.print_exc()
    
    def load_latest_provider_b_differences(self):
        """Load the latest ProviderB differences file from Desktop/Extracted/ProviderB/Differences"""
        try:
            differences_path = os.path.join(self.base_path, "ProviderB", "Differences")
            if not os.path.exists(differences_path):
                messagebox.showwarning("Warning", "ProviderB differences directory not found.")
                return
            
            # Find the latest differences file
            files = [f for f in os.listdir(differences_path) if f.startswith("differences_") and f.endswith(".txt")]
            if not files:
                messagebox.showinfo("Info", "No ProviderB differences files found.")
                return
            
            # Get the latest file by modification time (more reliable than filename parsing)
            latest_file = max(files, key=lambda f: os.path.getmtime(os.path.join(differences_path, f)))
            file_path = os.path.join(differences_path, latest_file)
            
            # Update the file path entry and load content
            self.file_path_entry.delete(0, "end")
            self.file_path_entry.insert(0, file_path)
            self.load_file_content()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load latest ProviderB differences: {e}")
    
    def search_in_content(self):
        """Search for text in the currently loaded file content"""
        search_term = self.search_entry.get().strip()
        if not search_term:
            messagebox.showwarning("Warning", "Please enter a search term.")
            return
        
        content = self.content_text.get("1.0", "end")
        if not content or content.strip() == "":
            messagebox.showinfo("Info", "No content loaded to search in.")
            return
        
        # Clear previous highlighting
        self.content_text.tag_remove("search", "1.0", "end")
        
        # Search for the term (case-insensitive)
        search_term_lower = search_term.lower()
        content_lower = content.lower()
        
        if search_term_lower in content_lower:
            # Find all occurrences
            start_pos = "1.0"
            count = 0
            
            while True:
                pos = self.content_text.search(search_term, start_pos, "end", nocase=True)
                if not pos:
                    break
                
                # Calculate end position
                end_pos = f"{pos}+{len(search_term)}c"
                
                # Highlight the found text
                self.content_text.tag_add("search", pos, end_pos)
                self.content_text.tag_config("search", background="yellow", foreground="black")
                
                # Move to next position
                start_pos = end_pos
                count += 1
            
            # Show results
            messagebox.showinfo("Search Results", f"Found {count} occurrence(s) of '{search_term}'")
            
            # Scroll to first occurrence
            first_pos = self.content_text.search(search_term, "1.0", "end", nocase=True)
            if first_pos:
                self.content_text.see(first_pos)
        else:
            messagebox.showinfo("Search Results", f"No occurrences of '{search_term}' found.")
    
    def clear_search_highlights(self):
        """Clear all search highlights from the content"""
        self.content_text.tag_remove("search", "1.0", "end")
        self.search_entry.delete(0, "end")
    
    def search_in_database_content(self):
        """Search for text in the currently loaded database content"""
        search_term = self.db_search_entry.get().strip()
        if not search_term:
            messagebox.showwarning("Warning", "Please enter a search term.")
            return
        
        content = self.db_content_text.get("1.0", "end")
        if not content or content.strip() == "":
            messagebox.showinfo("Info", "No database content loaded to search in.")
            return
        
        # Clear previous highlighting
        self.db_content_text.tag_remove("db_search", "1.0", "end")
        
        # Search for the term (case-insensitive)
        search_term_lower = search_term.lower()
        content_lower = content.lower()
        
        if search_term_lower in content_lower:
            # Find all occurrences
            start_pos = "1.0"
            count = 0
            
            while True:
                pos = self.db_content_text.search(search_term, start_pos, "end", nocase=True)
                if not pos:
                    break
                
                # Calculate end position
                end_pos = f"{pos}+{len(search_term)}c"
                
                # Highlight the found text
                self.db_content_text.tag_add("db_search", pos, end_pos)
                self.db_content_text.tag_config("db_search", background="yellow", foreground="black")
                
                # Move to next position
                start_pos = end_pos
                count += 1
            
            # Show results
            messagebox.showinfo("Search Results", f"Found {count} occurrence(s) of '{search_term}'")
            
            # Scroll to first occurrence
            first_pos = self.db_content_text.search(search_term, "1.0", "end", nocase=True)
            if first_pos:
                self.db_content_text.see(first_pos)
        else:
            messagebox.showinfo("Search Results", f"No occurrences of '{search_term}' found.")
    
    def clear_database_search_highlights(self):
        """Clear all search highlights from the database content"""
        self.db_content_text.tag_remove("db_search", "1.0", "end")
        self.db_search_entry.delete(0, "end")
    
    def setup_keyboard_shortcuts(self):
        """Setup keyboard shortcuts for the file content display"""
        # Ctrl+O: Open file browser
        self.root.bind('<Control-o>', lambda event: self.browse_file())
        
        # Ctrl+R: Refresh content
        self.root.bind('<Control-r>', lambda event: self.refresh_file_content())
        
        # Ctrl+F: Focus search box (Data tab)
        self.root.bind('<Control-f>', lambda event: self.search_entry.focus())
        
        # Ctrl+Shift+F: Focus database search box
        self.root.bind('<Control-F>', lambda event: self.db_search_entry.focus())
        
        # Ctrl+Shift+O: Browse database file
        self.root.bind('<Control-O>', lambda event: self.browse_database_file())
        
        # Ctrl+Shift+R: Refresh database content
        self.root.bind('<Control-R>', lambda event: self.refresh_database_content())
        
        # Ctrl+L: Load latest ProviderA data
        self.root.bind('<Control-l>', lambda event: self.load_latest_provider_a_data())
        
        # Ctrl+B: Load latest ProviderB data
        self.root.bind('<Control-b>', lambda event: self.load_latest_provider_b_data())
        
        # Ctrl+D: Load latest differences
        self.root.bind('<Control-d>', lambda event: self.load_latest_differences())
        
        # Ctrl+J: Load latest ProviderA differences
        self.root.bind('<Control-j>', lambda event: self.load_latest_provider_a_differences())
        
        # Ctrl+Shift+B: Load latest ProviderB differences
        self.root.bind('<Control-B>', lambda event: self.load_latest_provider_b_differences())
        
        # Escape: Clear search highlights (both tabs)
        self.root.bind('<Escape>', lambda event: [self.clear_search_highlights(), self.clear_database_search_highlights()])
    
    
    def update_product_tracking(self):
        """Update product tracking (placeholder)"""
        if not self.low_movement_tracker:
            messagebox.showerror("Error", "Tracking system not initialized")
            return
        
        messagebox.showinfo("Info", "Product tracking updated.\nThis would process current product data to update tracking information.")
        
        # Update display
        self.update_tracking_display()
    
    def generate_movement_report(self):
        """Generate low movement report"""
        if not self.low_movement_tracker:
            messagebox.showerror("Error", "Tracking system not initialized")
            return
        
        try:
            report_path = self.low_movement_tracker.generate_low_movement_report()
            
            messagebox.showinfo("Success", f"Low movement report generated: {report_path}")
            
            # Update display
            self.update_tracking_display()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate low movement report: {e}")
    
    def refresh_tracking_data(self):
        """Refresh tracking data and update display"""
        if not self.low_movement_tracker:
            messagebox.showerror("Error", "Tracking system not initialized")
            return
        
        try:
            # Update display with latest data
            self.update_tracking_display()
            messagebox.showinfo("Success", "Tracking data refreshed successfully")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to refresh tracking data: {e}")
    
    def update_threshold(self):
        """Update the stock movement threshold"""
        if not self.low_movement_tracker:
            messagebox.showerror("Error", "Tracking system not initialized")
            return
        
        try:
            # Get threshold value from entry
            threshold_text = self.threshold_entry.get().strip()
            if not threshold_text:
                messagebox.showerror("Error", "Please enter a threshold value")
                return
            
            # Validate threshold
            try:
                threshold = int(threshold_text)
                if threshold < 1:
                    messagebox.showerror("Error", "Threshold must be at least 1")
                    return
                if threshold > 1000:
                    messagebox.showerror("Error", "Threshold cannot exceed 1000")
                    return
            except ValueError:
                messagebox.showerror("Error", "Threshold must be a valid number")
                return
            
            # Update the threshold in the tracker
            self.low_movement_tracker.stock_change_threshold = threshold
            
            # Update the display
            self.stats_label4.configure(text=f"🎯 Threshold: ±{threshold} units")
            
            messagebox.showinfo("Success", f"Threshold updated to ±{threshold} units")
            
            # Refresh the display to show updated statistics
            self.update_tracking_display()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to update threshold: {e}")
    
    def view_latest_report(self):
        """View the latest movement report"""
        if not self.low_movement_tracker:
            messagebox.showerror("Error", "Tracking system not initialized")
            return
        
        try:
            # Read latest report
            latest_data = self.low_movement_tracker.read_latest_report()
            
            if not latest_data:
                messagebox.showwarning("Warning", "No movement report found. Generate a report first.")
                return
            
            # Format and display the report
            self.display_movement_report(latest_data)
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to view latest report: {e}")
    
    def movement_first_page(self):
        """Go to first page of movement report"""
        if self.movement_total_pages > 0:
            self.movement_current_page = 1
            self.display_movement_report_page()
    
    def movement_prev_page(self):
        """Go to previous page of movement report"""
        if self.movement_current_page > 1:
            self.movement_current_page -= 1
            self.display_movement_report_page()
    
    def movement_next_page(self):
        """Go to next page of movement report"""
        if self.movement_current_page < self.movement_total_pages:
            self.movement_current_page += 1
            self.display_movement_report_page()
    
    def movement_last_page(self):
        """Go to last page of movement report"""
        if self.movement_total_pages > 0:
            self.movement_current_page = self.movement_total_pages
            self.display_movement_report_page()
    
    def movement_change_rows_per_page(self, value):
        """Change rows per page and refresh display"""
        self.movement_rows_per_page = int(value)
        self.movement_current_page = 1
        self.calculate_movement_pages()
        self.display_movement_report_page()
    
    def calculate_movement_pages(self):
        """Calculate total pages based on data and rows per page"""
        if not self.movement_total_data:
            self.movement_total_pages = 1
        else:
            self.movement_total_pages = max(1, (len(self.movement_total_data) + self.movement_rows_per_page - 1) // self.movement_rows_per_page)
    
    def display_movement_report_page(self):
        """Display current page of movement report"""
        if not self.movement_total_data:
            self.movement_text.delete("1.0", "end")
            self.movement_text.insert("end", "No movement data available.")
            return
        
        # Calculate page range
        start_idx = (self.movement_current_page - 1) * self.movement_rows_per_page
        end_idx = min(start_idx + self.movement_rows_per_page, len(self.movement_total_data))
        page_data = self.movement_total_data[start_idx:end_idx]
        
        # Clear and format the report
        self.movement_text.delete("1.0", "end")
        
        # Header
        self.movement_text.insert("end", "📊 LOW MOVEMENT REPORT\n")
        self.movement_text.insert("end", "=" * 50 + "\n")
        self.movement_text.insert("end", f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        self.movement_text.insert("end", f"Total Products: {len(self.movement_total_data)}\n")
        self.movement_text.insert("end", f"Showing: {start_idx + 1}-{end_idx} of {len(self.movement_total_data)} products\n\n")
        
        # Column headers
        self.movement_text.insert("end", f"{'ID':<20} {'Date':<12} {'Stock':<8} {'Price':<10} {'Status':<15}\n")
        self.movement_text.insert("end", "-" * 70 + "\n")
        
        # Data rows
        for product in page_data:
            # Handle both old and new data formats
            if isinstance(product, dict):
                if 'ID' in product:
                    # Old format
                    self.movement_text.insert("end", 
                        f"{product['ID']:<20} {product.get('date', 'N/A'):<12} {product['stock']:<8} "
                        f"{product['price']:<10} {product['status']:<15}\n")
                elif 'product_id' in product:
                    # New format
                    self.movement_text.insert("end", 
                        f"{product['product_id']:<20} {product.get('date', 'N/A'):<12} {product['current_stock']:<8} "
                        f"{product['current_price']:<10} {product['movement_type']:<15}\n")
            else:
                # Handle string format
                self.movement_text.insert("end", f"{str(product):<70}\n")
        
        # Update navigation controls
        self.update_movement_navigation()
    
    def update_movement_navigation(self):
        """Update navigation controls state and labels"""
        # Update page label
        if self.movement_total_data:
            start_idx = (self.movement_current_page - 1) * self.movement_rows_per_page + 1
            end_idx = min(self.movement_current_page * self.movement_rows_per_page, len(self.movement_total_data))
            self.movement_page_label.configure(
                text=f"Page {self.movement_current_page} of {self.movement_total_pages} ({start_idx}-{end_idx} of {len(self.movement_total_data)} products)"
            )
        else:
            self.movement_page_label.configure(text="Page 1 of 1 (0-0 of 0 products)")
        
        # Update button states
        self.movement_first_btn.configure(state="normal" if self.movement_current_page > 1 else "disabled")
        self.movement_prev_btn.configure(state="normal" if self.movement_current_page > 1 else "disabled")
        self.movement_next_btn.configure(state="normal" if self.movement_current_page < self.movement_total_pages else "disabled")
        self.movement_last_btn.configure(state="normal" if self.movement_current_page < self.movement_total_pages else "disabled")
    
    def display_movement_report(self, data):
        """Display movement report in the movement tab with pagination"""
        if not data:
            self.movement_total_data = []
            self.movement_text.delete("1.0", "end")
            self.movement_text.insert("end", "No movement data available.")
            return
        
        # Store all data for pagination
        self.movement_total_data = data
        self.movement_current_page = 1
        
        # Calculate total pages
        self.calculate_movement_pages()
        
        # Display first page
        self.display_movement_report_page()
        
        # Switch to movement tab
        self.tracking_tabview.set("📋 Movement Report")
    
    def display_statistics(self):
        """Display statistics in the stats tab"""
        if not self.low_movement_tracker:
            self.stats_text.delete("1.0", "end")
            self.stats_text.insert("end", "Tracking system not initialized.")
            return
        
        try:
            stats = self.low_movement_tracker.get_movement_stats()
            
            # Clear and format statistics
            self.stats_text.delete("1.0", "end")
            
            # Header
            self.stats_text.insert("end", "📈 MOVEMENT TRACKING STATISTICS\n")
            self.stats_text.insert("end", "=" * 40 + "\n\n")
            
            # Statistics
            for key, value in stats.items():
                key_display = key.replace('_', ' ').title()
                self.stats_text.insert("end", f"{key_display:<25}: {value}\n")
            
            self.stats_text.insert("end", "\n" + "=" * 40 + "\n")
            self.stats_text.insert("end", "📊 SYSTEM CONFIGURATION\n")
            self.stats_text.insert("end", f"Lookback Period: {stats.get('lookback_days', 7)} days\n")
            self.stats_text.insert("end", f"Stock Threshold: ±{stats.get('stock_threshold', 5)} units\n")
            self.stats_text.insert("end", f"Report Date: {stats.get('report_date', 'N/A')}\n")
            
            # Update summary labels
            self.stats_label1.configure(text=f"📊 Total Products: {stats.get('total_products_changed', 0)}")
            self.stats_label2.configure(text=f"⚡ Significant Movements: {stats.get('significant_products', 0)}")
            self.stats_label4.configure(text=f"🎯 Threshold: ±{stats.get('stock_threshold', 5)} units")
            
        except Exception as e:
            self.stats_text.delete("1.0", "end")
            self.stats_text.insert("end", f"Error loading statistics: {e}")
    
    def display_raw_data(self):
        """Display raw changelog data"""
        if not self.low_movement_tracker:
            self.raw_data_text.delete("1.0", "end")
            self.raw_data_text.insert("end", "Tracking system not initialized.")
            return
        
        try:
            # Get recent changes
            recent_changes = self.low_movement_tracker._get_recent_changes()
            
            # Clear and format raw data
            self.raw_data_text.delete("1.0", "end")
            
            # Header
            self.raw_data_text.insert("end", "🔍 RAW CHANGELOG DATA (Last 7 Days)\n")
            self.raw_data_text.insert("end", "=" * 50 + "\n")
            self.raw_data_text.insert("end", f"Total Changes: {len(recent_changes)}\n\n")
            
            # Show first 50 changes
            for i, change in enumerate(recent_changes[:50]):
                self.raw_data_text.insert("end", 
                    f"{i+1:3d}. {change['product_id']:<15} {change['event_date'].strftime('%Y-%m-%d'):<12} "
                    f"Stock:{change['stock']:<6} Price:{change['price']:<8} Status:{change['new_status']}\n")
            
            if len(recent_changes) > 50:
                self.raw_data_text.insert("end", f"\n... and {len(recent_changes) - 50} more changes\n")
                
        except Exception as e:
            self.raw_data_text.delete("1.0", "end")
            self.raw_data_text.insert("end", f"Error loading raw data: {e}")
    
    def show_tracking_stats(self):
        """Show tracking statistics"""
        if not self.low_movement_tracker:
            messagebox.showerror("Error", "Tracking system not initialized")
            return
        
        stats = self.low_movement_tracker.get_movement_stats()
        
        stats_text = "TRACKING STATISTICS\n" + "=" * 20 + "\n\n"
        for key, value in stats.items():
            key_display = key.replace('_', ' ').title()
            stats_text += f"{key_display}: {value}\n"
        
        messagebox.showinfo("Tracking Statistics", stats_text)
    
    
    
    
    def run(self):
        """Run the GUI application"""
        self.root.mainloop()
        
        # Cleanup when closing
        if self.low_movement_tracker:
            # New LowMovementTracker doesn't need save_and_close
            pass

    def load_listed_products(self):
        """Load listed products from the Listed folder"""
        try:
            listed_folder = os.path.join(self.base_path, "Listed")
            if not os.path.exists(listed_folder):
                self.listed_products_text.delete("1.0", "end")
                self.listed_products_text.insert("1.0", "Listed folder not found. Please ensure the Listed folder exists in Desktop/Extracted/")
                self.listed_products_status_label.configure(text="Status: Error - Folder not found")
                return
            
            # Look for CSV files in the Listed folder
            csv_files = [f for f in os.listdir(listed_folder) if f.endswith('.csv')]
            
            if not csv_files:
                self.listed_products_text.delete("1.0", "end")
                self.listed_products_text.insert("1.0", "No CSV files found in the Listed folder.")
                self.listed_products_status_label.configure(text="Status: No files found")
                return
            
            # Load the most recent CSV file
            latest_file = max(csv_files, key=lambda x: os.path.getmtime(os.path.join(listed_folder, x)))
            file_path = os.path.join(listed_folder, latest_file)
            
            # Read the CSV file
            self.listed_products_data = []
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    self.listed_products_data.append(row)
            
            # Update filtered data
            self.filtered_listed_products_data = self.listed_products_data.copy()
            
            # Update display
            self.display_listed_products()
            
            # Update statistics
            self.listed_products_count_label.configure(text=f"Total Products: {len(self.listed_products_data)}")
            self.listed_products_updated_label.configure(text=f"Last Updated: {datetime.fromtimestamp(os.path.getmtime(file_path)).strftime('%Y-%m-%d %H:%M:%S')}")
            self.listed_products_status_label.configure(text=f"Status: Loaded from {latest_file}")
            
            logging.info(f"Loaded {len(self.listed_products_data)} listed products from {latest_file}")
            
        except Exception as e:
            error_msg = f"Error loading listed products: {str(e)}"
            self.listed_products_text.delete("1.0", "end")
            self.listed_products_text.insert("1.0", error_msg)
            self.listed_products_status_label.configure(text="Status: Error loading data")
            logging.error(error_msg)

    def load_compare_emag(self):
        """Load and display Emag comparison results"""
        try:
            compare_folder = os.path.join(self.base_path, "Listed", "Compare")
            if not os.path.exists(compare_folder):
                self.listed_products_text.delete("1.0", "end")
                self.listed_products_text.insert("1.0", "Compare folder not found. Please run 'Compare Products' first.")
                return
            
            # Find the latest Emag comparison file
            emag_files = [f for f in os.listdir(compare_folder) if f.startswith('listed_compared_emag_') and f.endswith('.csv')]
            if not emag_files:
                self.listed_products_text.delete("1.0", "end")
                self.listed_products_text.insert("1.0", "No Emag comparison files found. Please run 'Compare Products' first.")
                return
            
            # Load the most recent Emag comparison file
            latest_file = max(emag_files, key=lambda x: os.path.getmtime(os.path.join(compare_folder, x)))
            file_path = os.path.join(compare_folder, latest_file)
            
            # Read and format the comparison results
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
                reader = csv.DictReader(file)
                rows = list(reader)
            
            # Store the data for interactive display
            self.listed_products_data = rows
            self.current_verification_file = latest_file
            
            # Load verification status if exists
            self.load_verification_status(latest_file)
            
            # Display products with hybrid verification (physical buttons + pagination)
            self.display_products_hybrid("Emag", latest_file, rows)
            
            # Update status
            self.listed_products_status_label.configure(text=f"Status: Loaded Emag comparison from {latest_file}")
            logging.info(f"Loaded Emag comparison from {latest_file}")
            
        except Exception as e:
            error_msg = f"Error loading Emag comparison: {str(e)}"
            self.listed_products_text.delete("1.0", "end")
            self.listed_products_text.insert("1.0", error_msg)
            self.listed_products_status_label.configure(text="Status: Error")
            logging.error(error_msg)

    def load_compare_fanbaie(self):
        """Load and display Fanbaie comparison results"""
        try:
            compare_folder = os.path.join(self.base_path, "Listed", "Compare")
            if not os.path.exists(compare_folder):
                self.listed_products_text.delete("1.0", "end")
                self.listed_products_text.insert("1.0", "Compare folder not found. Please run 'Compare Products' first.")
                return
            
            # Find the latest Fanbaie comparison file
            fanbaie_files = [f for f in os.listdir(compare_folder) if f.startswith('listed_compared_fanbaie_') and f.endswith('.csv')]
            if not fanbaie_files:
                self.listed_products_text.delete("1.0", "end")
                self.listed_products_text.insert("1.0", "No Fanbaie comparison files found. Please run 'Compare Products' first.")
                return
            
            # Load the most recent Fanbaie comparison file
            latest_file = max(fanbaie_files, key=lambda x: os.path.getmtime(os.path.join(compare_folder, x)))
            file_path = os.path.join(compare_folder, latest_file)
            
            # Read and format the comparison results
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
                reader = csv.DictReader(file)
                rows = list(reader)
            
            # Store the data for interactive display
            self.listed_products_data = rows
            self.current_verification_file = latest_file
            
            # Load verification status if exists
            self.load_verification_status(latest_file)
            
            # Display products with hybrid verification (physical buttons + pagination)
            self.display_products_hybrid("Fanbaie", latest_file, rows)
            
            # Update status
            self.listed_products_status_label.configure(text=f"Status: Loaded Fanbaie comparison from {latest_file}")
            logging.info(f"Loaded Fanbaie comparison from {latest_file}")
            
        except Exception as e:
            error_msg = f"Error loading Fanbaie comparison: {str(e)}"
            self.listed_products_text.delete("1.0", "end")
            self.listed_products_text.insert("1.0", error_msg)
            self.listed_products_status_label.configure(text="Status: Error")
            logging.error(error_msg)

    def display_products_hybrid(self, site_name, filename, rows):
        """Display products with hybrid verification (physical checkboxes + pagination)"""
        try:
            # Clear the scrollable frame
            for widget in self.products_scrollable_frame.winfo_children():
                widget.destroy()
            
            # Clear checkbox references for current page
            self.checkbox_widgets.clear()
            
            # Show the scrollable frame and hide the text widget
            self.products_scrollable_frame.grid()
            self.listed_products_text.grid_remove()
            
            # Calculate pagination
            total_products = len(rows)
            total_pages = (total_products + self.products_per_page - 1) // self.products_per_page
            start_idx = (self.current_page - 1) * self.products_per_page
            end_idx = min(start_idx + self.products_per_page, total_products)
            
            # Add header information
            header_frame = ctk.CTkFrame(self.products_scrollable_frame)
            header_frame.grid(row=0, column=0, sticky="ew", padx=5, pady=5)
            header_frame.columnconfigure(0, weight=1)
            
            header_label = ctk.CTkLabel(
                header_frame,
                text=f"📊 {site_name.upper()} COMPARISON RESULTS - {filename}",
                font=ctk.CTkFont(size=16, weight="bold")
            )
            header_label.grid(row=0, column=0, sticky="w", padx=10, pady=5)
            
            # Add pagination info
            pagination_info = ctk.CTkLabel(
                header_frame,
                text=f"📄 Showing {start_idx + 1}-{end_idx} of {total_products} products (Page {self.current_page} of {total_pages})",
                font=ctk.CTkFont(size=12)
            )
            pagination_info.grid(row=1, column=0, sticky="w", padx=10, pady=2)
            
            # Add column headers
            headers_frame = ctk.CTkFrame(self.products_scrollable_frame)
            headers_frame.grid(row=1, column=0, sticky="ew", padx=5, pady=2)
            headers_frame.columnconfigure(0, weight=0)  # Checkbox column
            headers_frame.columnconfigure(1, weight=1)  # Product info column
            headers_frame.columnconfigure(2, weight=0)  # Status column
            
            # Column headers
            ctk.CTkLabel(headers_frame, text="✅", font=ctk.CTkFont(size=12, weight="bold")).grid(row=0, column=0, padx=5, pady=2)
            ctk.CTkLabel(headers_frame, text="Product Information", font=ctk.CTkFont(size=12, weight="bold")).grid(row=0, column=1, sticky="w", padx=5, pady=2)
            ctk.CTkLabel(headers_frame, text="Status", font=ctk.CTkFont(size=12, weight="bold")).grid(row=0, column=2, padx=5, pady=2)
            
            # Display products for current page only
            for i in range(start_idx, end_idx):
                row = rows[i]
                self.create_product_row(i - start_idx + 2, row)  # +2 for header rows
            
            # Update statistics and pagination controls
            self.update_verification_statistics()
            self.update_pagination_controls()
            
        except Exception as e:
            logging.error(f"Error displaying products hybrid: {e}")
            # Fallback to text display
            self.products_scrollable_frame.grid_remove()
            self.listed_products_text.grid()
            formatted_content = self.format_comparison_results(site_name, filename, rows)
            self.listed_products_text.delete("1.0", "end")
            self.listed_products_text.insert("1.0", formatted_content)

    def create_product_row(self, row_index, product_data):
        """Create a single product row with verification checkbox"""
        try:
            product_id = product_data.get('ID', 'N/A')
            price = product_data.get('price', 'N/A')
            stock_provider_a = product_data.get('stock_ProviderA', 'N/A')
            stock_provider_b = product_data.get('stock_ProviderB', 'N/A')
            provider_a = product_data.get('ProviderA', 'N/A')
            provider_b = product_data.get('ProviderB', 'N/A')
            status = product_data.get('current_status', 'N/A')
            
            # Create product frame
            product_frame = ctk.CTkFrame(self.products_scrollable_frame)
            product_frame.grid(row=row_index, column=0, sticky="ew", padx=5, pady=1)
            product_frame.columnconfigure(0, weight=0)  # Checkbox column
            product_frame.columnconfigure(1, weight=1)  # Product info column
            product_frame.columnconfigure(2, weight=0)  # Status column
            
            # Verification checkbox
            is_verified = self.verification_status.get(product_id, False)
            checkbox = ctk.CTkCheckBox(
                product_frame,
                text="",
                width=20,
                height=20,
                command=lambda: self.toggle_verification(product_id)
            )
            checkbox.grid(row=0, column=0, padx=5, pady=5)
            if is_verified:
                checkbox.select()
            
            # Store checkbox reference for direct updates
            self.checkbox_widgets[product_id] = checkbox
            
            # Product information
            if price == 'not found - likely removed':
                product_info = f"❌ {product_id} - NOT FOUND - LIKELY REMOVED"
                status_text = "❌ Not Found"
                status_color = "#FF6347"  # Tomato
            else:
                # Format status with emoji
                status_emoji = {
                    'active': '🟢',
                    'out_of_stock': '🔴',
                    'duplicate': '🟡',
                    'unknown': '⚪'
                }.get(status, '⚪')
                
                product_info = f"{status_emoji} {product_id} | Price: {price} | ProviderA: {stock_provider_a} | ProviderB: {stock_provider_b}"
                status_text = f"{status_emoji} {status.title()}"
                status_color = {
                    'active': '#2E8B57',      # Sea Green
                    'out_of_stock': '#FF6347', # Tomato
                    'duplicate': '#FF8C00',    # Dark Orange
                    'unknown': '#808080'       # Gray
                }.get(status, '#808080')
            
            # Truncate long product info
            if len(product_info) > 80:
                product_info = product_info[:77] + "..."
            
            product_label = ctk.CTkLabel(
                product_frame,
                text=product_info,
                font=ctk.CTkFont(size=10),
                anchor="w"
            )
            product_label.grid(row=0, column=1, sticky="ew", padx=5, pady=5)
            
            # Status label
            status_label = ctk.CTkLabel(
                product_frame,
                text=status_text,
                font=ctk.CTkFont(size=10, weight="bold"),
                text_color=status_color
            )
            status_label.grid(row=0, column=2, padx=5, pady=5)
            
        except Exception as e:
            logging.error(f"Error creating product row: {e}")

    def toggle_verification(self, product_id):
        """Toggle verification status for a product"""
        try:
            # Toggle the verification status
            self.verification_status[product_id] = not self.verification_status.get(product_id, False)
            
            # Update the specific checkbox directly (no page reload needed)
            if product_id in self.checkbox_widgets:
                checkbox = self.checkbox_widgets[product_id]
                if self.verification_status[product_id]:
                    checkbox.select()
                else:
                    checkbox.deselect()
            
            # Update statistics
            self.update_verification_statistics()
                
        except Exception as e:
            logging.error(f"Error toggling verification for {product_id}: {e}")

    def update_verification_statistics(self):
        """Update verification statistics display"""
        try:
            total_products = len(self.listed_products_data)
            verified_count = sum(1 for status in self.verification_status.values() if status)
            unverified_count = total_products - verified_count
            progress_percent = (verified_count / total_products * 100) if total_products > 0 else 0
            
            self.verified_count_label.configure(text=f"✅ Verified: {verified_count}")
            self.unverified_count_label.configure(text=f"⏳ Unverified: {unverified_count}")
            self.verification_progress_label.configure(text=f"📊 Progress: {progress_percent:.1f}%")
            
            # Update total products count
            self.listed_products_count_label.configure(text=f"📊 Total Products: {total_products}")
            
        except Exception as e:
            logging.error(f"Error updating verification statistics: {e}")

    def load_verification_status(self, filename):
        """Load verification status from file"""
        try:
            verification_file = filename.replace('.csv', '_verification.json')
            verification_path = os.path.join(self.base_path, "Listed", "Compare", verification_file)
            
            if os.path.exists(verification_path):
                with open(verification_path, 'r', encoding='utf-8') as f:
                    self.verification_status = json.load(f)
                logging.info(f"Loaded verification status from {verification_file}")
            else:
                self.verification_status = {}
                logging.info(f"No verification file found, starting fresh")
                
        except Exception as e:
            logging.error(f"Error loading verification status: {e}")
            self.verification_status = {}

    def save_verification_status(self):
        """Save verification status to file"""
        try:
            if not self.current_verification_file:
                messagebox.showwarning("Warning", "No verification file loaded to save.")
                return
            
            verification_file = self.current_verification_file.replace('.csv', '_verification.json')
            verification_path = os.path.join(self.base_path, "Listed", "Compare", verification_file)
            
            # Ensure the directory exists
            os.makedirs(os.path.dirname(verification_path), exist_ok=True)
            
            with open(verification_path, 'w', encoding='utf-8') as f:
                json.dump(self.verification_status, f, indent=2, ensure_ascii=False)
            
            verified_count = sum(1 for status in self.verification_status.values() if status)
            total_count = len(self.listed_products_data)
            
            messagebox.showinfo(
                "Verification Saved", 
                f"Verification status saved successfully!\n\n"
                f"✅ Verified: {verified_count}/{total_count} products\n"
                f"📊 Progress: {(verified_count/total_count*100):.1f}%"
            )
            
            logging.info(f"Saved verification status to {verification_file}")
            
        except Exception as e:
            error_msg = f"Error saving verification status: {e}"
            messagebox.showerror("Error", error_msg)
            logging.error(error_msg)

    def clear_all_verification(self):
        """Clear all verification status"""
        try:
            if not self.verification_status:
                messagebox.showinfo("Info", "No verification status to clear.")
                return
            
            result = messagebox.askyesno(
                "Clear All Verification", 
                "Are you sure you want to clear all verification status?\n\nThis action cannot be undone."
            )
            
            if result:
                self.verification_status = {}
                self.update_verification_statistics()
                
                # Refresh the display to update verification status
                if self.current_verification_file and self.listed_products_data:
                    # Determine site name from current file
                    site_name = "Emag" if "emag" in self.current_verification_file.lower() else "Fanbaie"
                    self.display_products_hybrid(site_name, self.current_verification_file, self.listed_products_data)
                
                messagebox.showinfo("Verification Cleared", "All verification status has been cleared.")
                logging.info("All verification status cleared")
                
        except Exception as e:
            error_msg = f"Error clearing verification status: {e}"
            messagebox.showerror("Error", error_msg)
            logging.error(error_msg)

    def prev_page(self):
        """Go to previous page"""
        try:
            if self.current_page > 1:
                self.current_page -= 1
                if self.current_verification_file and self.listed_products_data:
                    site_name = "Emag" if "emag" in self.current_verification_file.lower() else "Fanbaie"
                    self.display_products_hybrid(site_name, self.current_verification_file, self.listed_products_data)
        except Exception as e:
            logging.error(f"Error going to previous page: {e}")

    def next_page(self):
        """Go to next page"""
        try:
            total_products = len(self.listed_products_data)
            total_pages = (total_products + self.products_per_page - 1) // self.products_per_page
            
            if self.current_page < total_pages:
                self.current_page += 1
                if self.current_verification_file and self.listed_products_data:
                    site_name = "Emag" if "emag" in self.current_verification_file.lower() else "Fanbaie"
                    self.display_products_hybrid(site_name, self.current_verification_file, self.listed_products_data)
        except Exception as e:
            logging.error(f"Error going to next page: {e}")

    def change_page_size(self, value):
        """Change the number of products per page"""
        try:
            self.products_per_page = int(value)
            self.current_page = 1  # Reset to first page
            
            if self.current_verification_file and self.listed_products_data:
                site_name = "Emag" if "emag" in self.current_verification_file.lower() else "Fanbaie"
                self.display_products_hybrid(site_name, self.current_verification_file, self.listed_products_data)
        except Exception as e:
            logging.error(f"Error changing page size: {e}")

    def update_pagination_controls(self):
        """Update pagination control states and labels"""
        try:
            total_products = len(self.listed_products_data)
            total_pages = (total_products + self.products_per_page - 1) // self.products_per_page if total_products > 0 else 1
            
            # Update pagination label
            self.pagination_label.configure(
                text=f"📄 Page {self.current_page} of {total_pages} ({self.products_per_page} products per page)"
            )
            
            # Update button states
            self.prev_page_button.configure(state="normal" if self.current_page > 1 else "disabled")
            self.next_page_button.configure(state="normal" if self.current_page < total_pages else "disabled")
            
        except Exception as e:
            logging.error(f"Error updating pagination controls: {e}")

    def format_comparison_results(self, site_name, filename, rows):
        """Format comparison results for better display"""
        if not rows:
            return f"{site_name} Comparison Results from {filename}:\n\nNo data available."
        
        # Header
        result = f"📊 {site_name.upper()} COMPARISON RESULTS\n"
        result += f"📁 File: {filename}\n"
        result += f"📅 Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        result += f"📈 Total Products: {len(rows)}\n"
        result += "=" * 80 + "\n\n"
        
        # Statistics
        found_count = sum(1 for row in rows if row.get('price', '') != 'not found - likely removed')
        not_found_count = len(rows) - found_count
        
        result += f"📊 SUMMARY:\n"
        result += f"   ✅ Found in database: {found_count} products\n"
        result += f"   ❌ Not found: {not_found_count} products\n"
        result += f"   📊 Success rate: {(found_count/len(rows)*100):.1f}%\n\n"
        
        # Product details
        result += "📋 PRODUCT DETAILS:\n"
        result += "-" * 80 + "\n"
        
        for i, row in enumerate(rows, 1):
            product_id = row.get('ID', 'N/A')
            price = row.get('price', 'N/A')
            stock_provider_a = row.get('stock_ProviderA', 'N/A')
            stock_provider_b = row.get('stock_ProviderB', 'N/A')
            provider_a = row.get('ProviderA', 'N/A')
            provider_b = row.get('ProviderB', 'N/A')
            status = row.get('current_status', 'N/A')
            
            # Check if product was found
            if price == 'not found - likely removed':
                # Format product ID with consistent width
                product_id_str = f"{product_id}" if product_id != 'N/A' else 'N/A'
                if len(product_id_str) > 18:
                    product_id_str = product_id_str[:18] + "..."
                
                result += f"❌ {i:3d}. {product_id_str}\tNOT FOUND - LIKELY REMOVED\n"
            else:
                # Format status with emoji
                status_emoji = {
                    'active': '🟢',
                    'out_of_stock': '🔴',
                    'duplicate': '🟡',
                    'unknown': '⚪'
                }.get(status, '⚪')
                
                # Format stock values with consistent width
                provider_a_stock = f"{stock_provider_a}" if stock_provider_a != 'N/A' else 'N/A'
                provider_b_stock = f"{stock_provider_b}" if stock_provider_b != 'N/A' else 'N/A'
                
                # Truncate long stock values to fit column width
                if len(provider_a_stock) > 15:
                    provider_a_stock = provider_a_stock[:15] + "..."
                if len(provider_b_stock) > 15:
                    provider_b_stock = provider_b_stock[:15] + "..."
                
                # Format availability
                provider_a_avail = "✅" if provider_a == 'YES' else "❌"
                provider_b_avail = "✅" if provider_b == 'YES' else "❌"
                
                # Format price with consistent width
                price_str = f"{price}" if price != 'N/A' else 'N/A'
                if len(price_str) > 15:
                    price_str = price_str[:15] + "..."
                
                # Format product ID with consistent width
                product_id_str = f"{product_id}" if product_id != 'N/A' else 'N/A'
                if len(product_id_str) > 18:
                    product_id_str = product_id_str[:18] + "..."
                
                result += f"{status_emoji} {i:3d}. {product_id_str}\t"
                result += f"💰 {price_str}\t"
                result += f"📦 J:{provider_a_stock}\tB:{provider_b_stock}\t"
                result += f"🏪 J:{provider_a_avail} B:{provider_b_avail}\t"
                result += f"📊 {status}\n"
        
        result += "\n" + "=" * 80 + "\n"
        result += f"📝 Legend: 🟢 Active | 🔴 Out of Stock | 🟡 Duplicate | ⚪ Unknown\n"
        result += f"🏪 J: ProviderA | B: ProviderB | ✅ Available | ❌ Not Available\n"
        
        return result

    def display_listed_products(self):
        """Display the listed products in the text widget"""
        if not self.filtered_listed_products_data:
            self.listed_products_text.delete("1.0", "end")
            self.listed_products_text.insert("1.0", "No listed products to display.")
            return
        
        # Clear the text widget
        self.listed_products_text.delete("1.0", "end")
        
        # Get column names from the first row
        if self.filtered_listed_products_data:
            columns = list(self.filtered_listed_products_data[0].keys())
            
            # Create header
            header = " | ".join(f"{col:^20}" for col in columns)
            separator = "-" * len(header)
            
            self.listed_products_text.insert("1.0", f"{header}\n{separator}\n")
            
            # Add data rows (limit to first 1000 for performance)
            display_count = min(1000, len(self.filtered_listed_products_data))
            for i, product in enumerate(self.filtered_listed_products_data[:display_count]):
                row_data = []
                for col in columns:
                    value = str(product.get(col, "")).strip()
                    # Truncate long values
                    if len(value) > 20:
                        value = value[:17] + "..."
                    row_data.append(f"{value:^20}")
                
                row_text = " | ".join(row_data)
                self.listed_products_text.insert("end", f"{row_text}\n")
            
            if len(self.filtered_listed_products_data) > 1000:
                self.listed_products_text.insert("end", f"\n... and {len(self.filtered_listed_products_data) - 1000} more products")

    def search_listed_products(self, event=None):
        """Search and filter listed products"""
        if not self.listed_products_data:
            return
        
        search_term = self.listed_products_search_entry.get().lower().strip()
        
        if not search_term:
            self.filtered_listed_products_data = self.listed_products_data.copy()
        else:
            self.filtered_listed_products_data = []
            for product in self.listed_products_data:
                # Search in all fields
                for value in product.values():
                    if search_term in str(value).lower():
                        self.filtered_listed_products_data.append(product)
                        break
        
        # Update display
        self.display_listed_products()
        
        # Update count
        self.listed_products_count_label.configure(text=f"Total Products: {len(self.filtered_listed_products_data)} (filtered from {len(self.listed_products_data)})")

    def refresh_listed_products(self):
        """Refresh the listed products data"""
        self.load_listed_products()

    def export_listed_products(self):
        """Export the filtered listed products to a CSV file"""
        if not self.filtered_listed_products_data:
            self.listed_products_text.delete("1.0", "end")
            self.listed_products_text.insert("1.0", "No data to export. Please load listed products first.")
            return
        
        try:
            # Ask user for save location
            file_path = filedialog.asksaveasfilename(
                title="Export Listed Products",
                defaultextension=".csv",
                filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
                initialdir=self.base_path
            )
            
            if file_path:
                # Write the filtered data to CSV
                with open(file_path, 'w', newline='', encoding='utf-8') as file:
                    if self.filtered_listed_products_data:
                        writer = csv.DictWriter(file, fieldnames=self.filtered_listed_products_data[0].keys())
                        writer.writeheader()
                        writer.writerows(self.filtered_listed_products_data)
                
                self.listed_products_text.delete("1.0", "end")
                self.listed_products_text.insert("1.0", f"Successfully exported {len(self.filtered_listed_products_data)} products to {os.path.basename(file_path)}")
                logging.info(f"Exported {len(self.filtered_listed_products_data)} listed products to {file_path}")
                
        except Exception as e:
            error_msg = f"Error exporting listed products: {str(e)}"
            self.listed_products_text.delete("1.0", "end")
            self.listed_products_text.insert("1.0", error_msg)
            logging.error(error_msg)

    def compare_listed_products(self):
        """Compare listed products with main database and generate comparison files"""
        try:
            # Create Compare folder if it doesn't exist
            compare_folder = os.path.join(self.base_path, "Listed", "Compare")
            os.makedirs(compare_folder, exist_ok=True)
            
            # Find latest listed files for each site
            listed_folder = os.path.join(self.base_path, "Listed")
            if not os.path.exists(listed_folder):
                self.listed_products_text.delete("1.0", "end")
                self.listed_products_text.insert("1.0", "Listed folder not found. Please ensure the Listed folder exists in Desktop/Extracted/")
                return
            
            # Find latest files for each site
            emag_file = self.find_latest_listed_file(listed_folder, "emag")
            fanbaie_file = self.find_latest_listed_file(listed_folder, "fanbaie")
            
            if not emag_file and not fanbaie_file:
                self.listed_products_text.delete("1.0", "end")
                self.listed_products_text.insert("1.0", "No listed files found for emag or fanbaie sites.")
                return
            
            # Load main database CSV
            main_db_path = os.path.join(self.base_path, "Database", "A_database_main.csv")
            if not os.path.exists(main_db_path):
                self.listed_products_text.delete("1.0", "end")
                self.listed_products_text.insert("1.0", "Main database not found. Please ensure A_database_main.csv exists in Desktop/Extracted/Database/")
                return
            
            # Load main database into a dictionary for fast lookup
            database_lookup = {}
            with open(main_db_path, 'r', encoding='utf-8', errors='ignore') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    product_id = row.get('ID', '').strip()
                    if product_id:
                        database_lookup[product_id] = row
            
            # Process each site
            results = []
            if emag_file:
                emag_results = self.simple_site_comparison(emag_file, "emag", database_lookup, compare_folder)
                results.append(f"✅ Emag: {emag_results} products processed")
            
            if fanbaie_file:
                fanbaie_results = self.simple_site_comparison(fanbaie_file, "fanbaie", database_lookup, compare_folder)
                results.append(f"✅ Fanbaie: {fanbaie_results} products processed")
            
            # Update display
            self.listed_products_text.delete("1.0", "end")
            result_msg = "Comparison completed successfully!\n\n"
            result_msg += "\n".join(results)
            result_msg += f"\n\nOutput files saved to: {compare_folder}"
            
            self.listed_products_text.insert("1.0", result_msg)
            logging.info("Listed products comparison completed successfully")
            
        except Exception as e:
            error_msg = f"Error comparing listed products: {str(e)}"
            self.listed_products_text.delete("1.0", "end")
            self.listed_products_text.insert("1.0", error_msg)
            logging.error(error_msg)

    def find_latest_listed_file(self, listed_folder, site_name):
        """Find the latest listed file for a specific site"""
        try:
            # Look for files with the site name in the filename
            site_files = []
            for file in os.listdir(listed_folder):
                if file.endswith('.csv') and site_name.lower() in file.lower():
                    file_path = os.path.join(listed_folder, file)
                    site_files.append((file_path, os.path.getmtime(file_path)))
            
            if not site_files:
                return None
            
            # Return the file with the latest modification time
            latest_file = max(site_files, key=lambda x: x[1])[0]
            return latest_file
            
        except Exception as e:
            logging.error(f"Error finding latest {site_name} file: {e}")
            return None

    def simple_site_comparison(self, listed_file, site_name, database_lookup, compare_folder):
        """Simple comparison for a single site - just match IDs and output data"""
        try:
            logging.info(f"Processing {site_name} comparison with file: {os.path.basename(listed_file)}")
            
            # Load listed products
            listed_products = []
            with open(listed_file, 'r', encoding='utf-8', errors='ignore') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    listed_products.append(row)
            
            logging.info(f"Loaded {len(listed_products)} listed products from {os.path.basename(listed_file)}")
            
            # Generate output filename
            today = datetime.now().strftime("%Y-%m-%d")
            output_filename = f"listed_compared_{site_name}_{today}.csv"
            output_path = os.path.join(compare_folder, output_filename)
            
            # Process each listed product
            comparison_data = []
            processed_count = 0
            
            for product in listed_products:
                # Extract product ID from 'Cod produs' or 'cod produs' column (handle both cases)
                product_id = None
                for col_name in ['Cod produs', 'cod produs', '\ufeffCod produs', '\ufeffcod produs']:
                    if col_name in product and product[col_name]:
                        product_id = str(product[col_name]).strip()
                        break
                
                if not product_id:
                    continue
                
                # Check if product exists in database (try original ID first, then without prefix)
                db_row = None
                matched_id = product_id
                
                if product_id in database_lookup:
                    db_row = database_lookup[product_id]
                else:
                    # Try without the first 3 characters (prefix)
                    if len(product_id) > 3:
                        id_without_prefix = product_id[3:]
                        if id_without_prefix in database_lookup:
                            db_row = database_lookup[id_without_prefix]
                            matched_id = id_without_prefix
                
                if db_row:
                    # Found in database - get all required information
                    output_row = {
                        'ID': product_id,
                        'price': db_row.get('price', '0'),
                        'stock_ProviderA': db_row.get('stock_ProviderA', '0'),
                        'stock_ProviderB': db_row.get('stock_ProviderB', '0'),
                        'ProviderA': db_row.get('ProviderA', 'NO'),
                        'ProviderB': db_row.get('ProviderB', 'NO'),
                        'current_status': db_row.get('current_status', 'unknown')
                    }
                else:
                    # Not found in database
                    output_row = {
                        'ID': product_id,
                        'price': 'not found - likely removed',
                        'stock_ProviderA': 'not found - likely removed',
                        'stock_ProviderB': 'not found - likely removed',
                        'ProviderA': 'not found - likely removed',
                        'ProviderB': 'not found - likely removed',
                        'current_status': 'not found - likely removed'
                    }
                
                comparison_data.append(output_row)
                processed_count += 1
            
            # Write comparison file
            if comparison_data:
                with open(output_path, 'w', newline='', encoding='utf-8') as file:
                    fieldnames = ['ID', 'price', 'stock_ProviderA', 'stock_ProviderB', 'ProviderA', 'ProviderB', 'current_status']
                    writer = csv.DictWriter(file, fieldnames=fieldnames)
                    writer.writeheader()
                    writer.writerows(comparison_data)
                
                logging.info(f"Generated comparison file for {site_name}: {output_filename} with {len(comparison_data)} products")
                return len(comparison_data)
            else:
                logging.warning(f"No comparison data generated for {site_name}")
                return 0
                
        except Exception as e:
            logging.error(f"Error processing {site_name} comparison: {e}")
            raise

    def setup_ai_chat_tab(self):
        """Setup AI Chat tab with command interface"""
        try:
            # Create AI Chat tab
            ai_chat_tab = self.tabview.add("🤖 AI Chat")
            ai_chat_tab.columnconfigure(0, weight=1)
            ai_chat_tab.rowconfigure(1, weight=1)
            
            # Title
            title_label = ctk.CTkLabel(
                ai_chat_tab,
                text="🤖 AI Assistant",
                font=ctk.CTkFont(size=24, weight="bold"),
                fg_color="#2E8B57",  # Sea Green
                height=40
            )
            title_label.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
            
            # Chat display area
            chat_frame = ctk.CTkFrame(ai_chat_tab)
            chat_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
            chat_frame.columnconfigure(0, weight=1)
            chat_frame.rowconfigure(0, weight=1)
            
            # Chat text widget
            self.chat_text = ctk.CTkTextbox(chat_frame, height=500)
            self.chat_text.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
            
            # Add welcome message
            welcome_msg = """🤖 AI Assistant Ready!

Available Commands:
• status - Check if all files are up to date
• product <ID> - Get product information and listing status
• history <ID> - Show all changes for a product over time

Type a command below and press Enter to execute.

"""
            self.chat_text.insert("1.0", welcome_msg)
            
            # Input frame
            input_frame = ctk.CTkFrame(ai_chat_tab)
            input_frame.grid(row=2, column=0, sticky="ew", padx=10, pady=10)
            input_frame.columnconfigure(0, weight=1)
            input_frame.columnconfigure(1, weight=0)
            input_frame.columnconfigure(2, weight=0)
            
            # Command input
            self.chat_input = ctk.CTkEntry(
                input_frame,
                placeholder_text="Enter command (e.g., status, product ABC123, history XYZ789)...",
                height=35
            )
            self.chat_input.grid(row=0, column=0, sticky="ew", padx=(10, 5), pady=10)
            self.chat_input.bind("<Return>", self.process_ai_command)
            
            # Send button
            send_button = ctk.CTkButton(
                input_frame,
                text="Send",
                command=self.process_ai_command,
                width=80,
                height=35,
                fg_color="#4169E1",  # Royal Blue
                font=ctk.CTkFont(size=12, weight="bold")
            )
            send_button.grid(row=0, column=1, sticky="e", padx=5, pady=10)
            
            # Restart button
            restart_button = ctk.CTkButton(
                input_frame,
                text="🔄 Restart",
                command=self.clear_ai_chat,
                width=100,
                height=35,
                fg_color="#FF6347",  # Tomato
                font=ctk.CTkFont(size=12, weight="bold")
            )
            restart_button.grid(row=0, column=2, sticky="e", padx=(5, 10), pady=10)
            
            # Help frame
            help_frame = ctk.CTkFrame(ai_chat_tab)
            help_frame.grid(row=3, column=0, sticky="ew", padx=10, pady=10)
            
            help_label = ctk.CTkLabel(
                help_frame,
                text="💡 Tip: Use 'status' to check system health, 'product <ID>' for product details, 'history <ID>' for change history",
                font=ctk.CTkFont(size=11),
                text_color="#808080"
            )
            help_label.grid(row=0, column=0, sticky="w", padx=10, pady=5)
            
        except Exception as e:
            logging.error(f"Error setting up AI Chat tab: {e}")

    def process_ai_command(self, event=None):
        """Process AI chat commands"""
        try:
            command = self.chat_input.get().strip()
            if not command:
                return
            
            # Clear input
            self.chat_input.delete(0, "end")
            
            # Add user command to chat
            self.add_to_chat(f"👤 You: {command}")
            
            # Process command
            response = self.execute_ai_command(command)
            
            # Add AI response to chat
            self.add_to_chat(f"🤖 AI: {response}")
            
        except Exception as e:
            error_msg = f"Error processing command: {e}"
            self.add_to_chat(f"❌ Error: {error_msg}")
            logging.error(error_msg)

    def add_to_chat(self, message):
        """Add message to chat display"""
        try:
            self.chat_text.insert("end", f"{message}\n\n")
            self.chat_text.see("end")  # Scroll to bottom
        except Exception as e:
            logging.error(f"Error adding to chat: {e}")

    def clear_ai_chat(self):
        """Clear the AI chat"""
        try:
            self.chat_text.delete("1.0", "end")
            welcome_msg = """🤖 AI Assistant Ready!

Available Commands:
• status - Check if all files are up to date
• product <ID> - Get product information and listing status
• history <ID> - Show all changes for a product over time

Type a command below and press Enter to execute.

"""
            self.chat_text.insert("1.0", welcome_msg)
        except Exception as e:
            logging.error(f"Error clearing AI chat: {e}")

    def execute_ai_command(self, command):
        """Execute AI commands and return response"""
        try:
            parts = command.lower().split()
            if not parts:
                return "Please enter a valid command."
            
            cmd = parts[0]
            
            if cmd == "status":
                return self.handle_status_command()
            elif cmd == "product":
                if len(parts) < 2:
                    return "Please provide a product ID. Usage: product <ID>"
                product_id = parts[1]
                return self.handle_product_command(product_id)
            elif cmd == "history":
                if len(parts) < 2:
                    return "Please provide a product ID. Usage: history <ID>"
                product_id = parts[1]
                return self.handle_history_command(product_id)
            else:
                return f"Unknown command: {cmd}. Available commands: status, product <ID>, history <ID>"
                
        except Exception as e:
            return f"Error executing command: {e}"

    def handle_status_command(self):
        """Handle status command - check if files are up to date"""
        try:
            status_info = []
            base_dir = self.base_path
            
            # Check main database file
            main_db_path = os.path.join(base_dir, "Database", "A_database_main.csv")
            if os.path.exists(main_db_path):
                mod_time = datetime.fromtimestamp(os.path.getmtime(main_db_path))
                status_info.append(f"✅ Main Database: {mod_time.strftime('%Y-%m-%d %H:%M:%S')}")
            else:
                status_info.append("❌ Main Database: Missing")
            
            # Check changelog
            changelog_path = os.path.join(base_dir, "Database", "B_database_changelog.csv")
            if os.path.exists(changelog_path):
                mod_time = datetime.fromtimestamp(os.path.getmtime(changelog_path))
                status_info.append(f"✅ Changelog: {mod_time.strftime('%Y-%m-%d %H:%M:%S')}")
            else:
                status_info.append("❌ Changelog: Missing")
            
            # Check cross references
            crossref_path = os.path.join(base_dir, "Database", "C_cross_references.csv")
            if os.path.exists(crossref_path):
                mod_time = datetime.fromtimestamp(os.path.getmtime(crossref_path))
                status_info.append(f"✅ Cross References: {mod_time.strftime('%Y-%m-%d %H:%M:%S')}")
            else:
                status_info.append("❌ Cross References: Missing")
            
            # Check today's files
            today = datetime.now().strftime('%Y-%m-%d')
            
            # Check ProviderA files
            provider_a_path = os.path.join(base_dir, "ProviderA", "Products", f"product_{today}.txt")
            if os.path.exists(provider_a_path):
                mod_time = datetime.fromtimestamp(os.path.getmtime(provider_a_path))
                status_info.append(f"✅ ProviderA Products ({today}): {mod_time.strftime('%H:%M:%S')}")
            else:
                status_info.append(f"❌ ProviderA Products ({today}): Missing")
            
            # Check ProviderB files
            provider_b_path = os.path.join(base_dir, "ProviderB", "List", f"product_list_{today}.csv")
            if os.path.exists(provider_b_path):
                mod_time = datetime.fromtimestamp(os.path.getmtime(provider_b_path))
                status_info.append(f"✅ ProviderB Products ({today}): {mod_time.strftime('%H:%M:%S')}")
            else:
                status_info.append(f"❌ ProviderB Products ({today}): Missing")
            
            # Check comparison files
            emag_compare = os.path.join(base_dir, "Listed", "Compare", f"listed_compared_emag_{today}.csv")
            if os.path.exists(emag_compare):
                mod_time = datetime.fromtimestamp(os.path.getmtime(emag_compare))
                status_info.append(f"✅ Emag Comparison ({today}): {mod_time.strftime('%H:%M:%S')}")
            else:
                status_info.append(f"❌ Emag Comparison ({today}): Missing")
            
            fanbaie_compare = os.path.join(base_dir, "Listed", "Compare", f"listed_compared_fanbaie_{today}.csv")
            if os.path.exists(fanbaie_compare):
                mod_time = datetime.fromtimestamp(os.path.getmtime(fanbaie_compare))
                status_info.append(f"✅ Fanbaie Comparison ({today}): {mod_time.strftime('%H:%M:%S')}")
            else:
                status_info.append(f"❌ Fanbaie Comparison ({today}): Missing")
            
            return "📊 System Status:\n" + "\n".join(status_info)
            
        except Exception as e:
            return f"Error checking status: {e}"

    def handle_product_command(self, product_id):
        """Handle product command - show product information"""
        try:
            # Load main database
            main_db_path = os.path.join(self.base_path, "Database", "A_database_main.csv")
            if not os.path.exists(main_db_path):
                return "❌ Main database not found"
            
            # Find product in database
            with open(main_db_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row.get('ID', '').upper() == product_id.upper():
                        # Found the product
                        info = []
                        info.append(f"📦 Product: {row.get('ID', 'N/A')}")
                        info.append(f"🏷️ Name: {row.get('brand/name', 'N/A')}")
                        info.append(f"💰 Price: {row.get('price', 'N/A')}")
                        info.append(f"📦 ProviderA Stock: {row.get('stock_ProviderA', 'N/A')}")
                        info.append(f"📦 ProviderB Stock: {row.get('stock_ProviderB', 'N/A')}")
                        info.append(f"🟢 ProviderA Listed: {row.get('ProviderA', 'N/A')}")
                        info.append(f"🟢 ProviderB Listed: {row.get('ProviderB', 'N/A')}")
                        info.append(f"📊 Status: {row.get('current_status', 'N/A')}")
                        info.append(f"🕒 Last Updated: {row.get('last_updated', 'N/A')}")
                        
                        # Check if listed on external sites
                        today = datetime.now().strftime('%Y-%m-%d')
                        listing_info = []
                        
                        # Check Emag
                        emag_path = os.path.join(self.base_path, "Listed", "Compare", f"listed_compared_emag_{today}.csv")
                        if os.path.exists(emag_path):
                            with open(emag_path, 'r', encoding='utf-8') as f:
                                emag_reader = csv.DictReader(f)
                                for emag_row in emag_reader:
                                    if emag_row.get('ID', '').upper() == product_id.upper():
                                        listing_info.append(f"🛒 Emag: Listed (Price: {emag_row.get('price', 'N/A')})")
                                        break
                                else:
                                    listing_info.append("🛒 Emag: Not listed")
                        else:
                            listing_info.append("🛒 Emag: No data available")
                        
                        # Check Fanbaie
                        fanbaie_path = os.path.join(self.base_path, "Listed", "Compare", f"listed_compared_fanbaie_{today}.csv")
                        if os.path.exists(fanbaie_path):
                            with open(fanbaie_path, 'r', encoding='utf-8') as f:
                                fanbaie_reader = csv.DictReader(f)
                                for fanbaie_row in fanbaie_reader:
                                    if fanbaie_row.get('ID', '').upper() == product_id.upper():
                                        listing_info.append(f"🛒 Fanbaie: Listed (Price: {fanbaie_row.get('price', 'N/A')})")
                                        break
                                else:
                                    listing_info.append("🛒 Fanbaie: Not listed")
                        else:
                            listing_info.append("🛒 Fanbaie: No data available")
                        
                        return "\n".join(info) + "\n\n" + "\n".join(listing_info)
            
            return f"❌ Product '{product_id}' not found in database"
            
        except Exception as e:
            return f"Error getting product info: {e}"

    def handle_history_command(self, product_id):
        """Handle history command - show product change history"""
        try:
            # Load changelog
            changelog_path = os.path.join(self.base_path, "Database", "B_database_changelog.csv")
            if not os.path.exists(changelog_path):
                return "❌ Changelog not found"
            
            changes = []
            with open(changelog_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row.get('product_id', '').upper() == product_id.upper():
                        # Get key information from the row
                        event_date = row.get('event_date', 'N/A')
                        event_type = row.get('event_type', 'N/A')
                        provider = row.get('provider', 'N/A')
                        name = row.get('name', 'N/A')
                        price = row.get('price', 'N/A')
                        stock = row.get('stock', 'N/A')
                        previous_status = row.get('previous_status', 'N/A')
                        new_status = row.get('new_status', 'N/A')
                        event_id = row.get('event_id', 'N/A')
                        
                        # Create a nicely formatted entry
                        change_entry = f"📅 {event_date} | {event_type.upper()}"
                        change_entry += f"\n   🏷️  Product: {name}"
                        change_entry += f"\n   🏪 Provider: {provider}"
                        change_entry += f"\n   💰 Price: {price}"
                        change_entry += f"\n   📦 Stock: {stock}"
                        change_entry += f"\n   📊 Status: {previous_status} → {new_status}"
                        change_entry += f"\n   🆔 Event ID: {event_id}"
                        
                        changes.append(change_entry)
            
            if changes:
                return f"📈 Change History for {product_id}:\n" + "="*60 + "\n\n" + "\n\n".join(changes)
            else:
                return f"❌ No changes found for product '{product_id}'"
                
        except Exception as e:
            return f"Error getting product history: {e}"


class MigrationProgressDialog:
    """Real-time progress dialog for migration process"""
    
    def __init__(self, parent, total_files):
        self.parent = parent
        self.total_files = total_files
        self.dialog = None
        self.progress_bar = None
        self.status_label = None
        self.log_text = None
        self.is_closed = False
        
    def show(self):
        """Show the progress dialog"""
        self.dialog = ctk.CTkToplevel(self.parent)
        self.dialog.title("Migration Progress")
        self.dialog.geometry("600x400")
        self.dialog.resizable(True, True)
        
        # Make dialog modal
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        # Center the dialog
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (600 // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (400 // 2)
        self.dialog.geometry(f"600x400+{x}+{y}")
        
        # Create main frame
        main_frame = ctk.CTkFrame(self.dialog)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Title
        title_label = ctk.CTkLabel(
            main_frame, 
            text="🔄 Products Migration", 
            font=ctk.CTkFont(size=18, weight="bold")
        )
        title_label.pack(pady=(0, 20))
        
        # Progress bar
        self.progress_bar = ctk.CTkProgressBar(main_frame, width=500)
        self.progress_bar.pack(pady=(0, 10))
        self.progress_bar.set(0)
        
        # Status label
        self.status_label = ctk.CTkLabel(
            main_frame, 
            text="Initializing migration...", 
            font=ctk.CTkFont(size=12)
        )
        self.status_label.pack(pady=(0, 10))
        
        # Log text area
        log_frame = ctk.CTkFrame(main_frame)
        log_frame.pack(fill="both", expand=True, pady=(0, 10))
        
        self.log_text = ctk.CTkTextbox(
            log_frame, 
            height=200, 
            font=ctk.CTkFont(family="Consolas", size=10)
        )
        self.log_text.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Close button (initially disabled)
        self.close_button = ctk.CTkButton(
            main_frame, 
            text="Close", 
            command=self.close,
            state="disabled"
        )
        self.close_button.pack(pady=(10, 0))
        
        # Initial log message
        self.add_log_message("🚀 Starting ProviderA products migration...")
        self.add_log_message(f"📁 Found {self.total_files} files to process")
        
    def update_progress(self, current, status_text):
        """Update progress bar and status"""
        if self.is_closed:
            return
            
        try:
            if self.dialog and self.dialog.winfo_exists() and self.progress_bar and self.status_label:
                # Calculate progress percentage
                total_steps = self.total_files + 2  # +2 for database writing and completion
                progress = current / total_steps
                self.progress_bar.set(progress)
                
                # Update status text
                self.status_label.configure(text=status_text)
                
                # Enable close button when complete
                if current >= total_steps:
                    self.close_button.configure(state="normal")
                
                # Force update
                self.dialog.update_idletasks()
        except Exception as e:
            # Dialog was destroyed, ignore the error
            logging.debug(f"Progress dialog update failed (dialog destroyed): {e}")
            self.is_closed = True
            pass
    
    def add_log_message(self, message):
        """Add a message to the log"""
        if self.is_closed:
            return
            
        try:
            if self.dialog and self.dialog.winfo_exists() and self.log_text:
                timestamp = datetime.now().strftime("%H:%M:%S")
                log_entry = f"[{timestamp}] {message}\n"
                self.log_text.insert("end", log_entry)
                self.log_text.see("end")
                self.dialog.update_idletasks()
        except Exception as e:
            # Dialog was destroyed, ignore the error
            logging.debug(f"Log message update failed (dialog destroyed): {e}")
            self.is_closed = True
            pass
    
    def close(self):
        """Close the dialog"""
        if self.is_closed:
            return
            
        try:
            if self.dialog and self.dialog.winfo_exists():
                self.dialog.destroy()
                self.is_closed = True
        except Exception as e:
            # Dialog was already destroyed, ignore the error
            logging.debug(f"Dialog close failed (already destroyed): {e}")
            self.is_closed = True
            pass


def main():
    """Main function to run the enhanced GUI"""
    app = EnhancedDataManager()
    app.run()

if __name__ == "__main__":
    main()


