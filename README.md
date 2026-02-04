# Data Analysis Tool

## XML Product Data Extraction and Analysis System

A comprehensive Python-based system for extracting, analyzing, comparing, and tracking product data from multiple B2B XML feeds. The system supports multiple data providers (ProviderA and ProviderB), provides cross-reference matching, low movement tracking, and features an enhanced GUI for data management.

---

## Table of Contents

1. [Overview](#overview)
2. [Features](#features)
3. [Project Structure](#project-structure)
4. [Installation](#installation)
5. [Configuration](#configuration)
6. [Usage](#usage)
7. [Module Documentation](#module-documentation)
8. [Data Flow](#data-flow)
9. [Output Files](#output-files)
10. [AI Integration](#ai-integration)
11. [GUI Features](#gui-features)
12. [Troubleshooting](#troubleshooting)

---

## Overview

This system automates the daily process of:

1. **Downloading** product data from XML feeds (ProviderA and ProviderB providers)
2. **Extracting** relevant product information (name, reference, price, stock)
3. **Comparing** daily data to identify changes (new products, removed products, stock changes, price changes)
4. **Tracking** product movements and identifying stagnant inventory
5. **Cross-referencing** products across multiple providers
6. **Reporting** comprehensive summaries and categorized difference files

---

## Features

### Core Features
- ✅ **Multi-Provider Support**: Handles ProviderA (XML feed) and ProviderB (web scraping + XML) data sources
- ✅ **Daily Comparison**: Automatically compares today's data with previous day's data
- ✅ **Categorized Output**: Separate files for new products, removed products, stock changes, and price changes
- ✅ **Smart Extraction**: Handles paginated XML feeds and various data formats

### Advanced Features
- ✅ **Cross-Reference System**: Matches products across providers using prefix-based ID matching
- ✅ **Low Movement Tracking**: Identifies stagnant products that haven't changed
- ✅ **Product Unification**: Unified view of products across all providers
- ✅ **Parallel Processing**: Multi-threaded data extraction for better performance

### AI Integration
- ✅ **AI Chat Assistant**: Query product data using natural language
- ✅ **Multiple AI Providers**: Support for OpenAI GPT, Google Gemini, and local LLMs
- ✅ **Pattern Matching Fallback**: Works without AI API keys using intelligent patterns

### GUI Features
- ✅ **Dark Theme Interface**: Modern, responsive CustomTkinter GUI
- ✅ **Real-time Status**: Live updates on extraction and processing status
- ✅ **Data Visualization**: Status indicators and summary dashboards
- ✅ **Search & Filter**: Find products quickly across all data

---

## Project Structure

```
Data_Analysis_Tool/
├── main.py                       # Main entry point - runs daily workflow
├── Combined.py                   # XML download and extraction (ProviderA)
├── Difference.py                 # Product comparison engine
├── products.py                   # Reference/CSV loading utilities
├── site_ProviderB.py             # ProviderB stock site scraper (Selenium)
├── product_list_providerB.py     # ProviderB XML product feed extractor
│
├── Enhanced_GUI.py               # Main GUI application (6000+ lines)
├── enhanced_main.py              # Enhanced main program with all features
├── enhanced_config.py            # System configuration settings
│
├── product_unification.py        # Basic product unification system
├── enhanced_product_unification.py # Advanced cross-provider matching
├── cross_reference_system.py     # Prefix-based cross-reference detection
│
├── low_movement_tracker.py       # Stagnant product tracking
├── low_movement_tracker_new.py   # Enhanced movement tracking with changelog
├── parallel_extraction_manager.py # Multi-threaded extraction manager
│
├── ai_chat_system.py             # Basic AI chat (pattern matching)
├── enhanced_ai_chat_system.py    # Enhanced AI with real API integration
├── ai_config.json                # AI provider configuration
│
├── requirements.txt              # Python dependencies
└── README.md                     # This documentation file
```

---

## Installation

### Prerequisites

- Python 3.8 or higher
- Chrome browser (for Selenium-based scraping)
- ChromeDriver (matching your Chrome version)

### Steps

1. **Clone/Copy the repository:**
   ```bash
   cd C:\Users\YourUser\Desktop\
   # Copy the Data_Analysis_Tool folder
   ```

2. **Create a virtual environment:**
   ```bash
   cd Data_Analysis_Tool
   python -m venv venv
   venv\Scripts\activate  # Windows
   # source venv/bin/activate  # Linux/Mac
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Install ChromeDriver:**
   - Download from: https://chromedriver.chromium.org/
   - Place in PATH or project directory

---

## Configuration

### 1. Data Feed URLs

Edit the following files with your actual URLs:

**`Combined.py`** - Line 9:
```python
XML_FEED_URL = "https://YOUR_B2B_DOMAIN/product_feed/YOUR_FEED_TOKEN.xml"
```

**`site_ProviderB.py`** - Line 11:
```python
STOCK_PAGE_URL = "https://YOUR_USERNAME:YOUR_PASSWORD@YOUR_STOCK_DOMAIN/stock/stock.htm"
```

**`product_list_providerB.py`** - Line 12:
```python
XML_PRODUCT_FEED_URL = "https://YOUR_B2B_DOMAIN/YOUR_FEED_TOKEN/products.xml"
```

### 2. AI Configuration (Optional)

Edit **`ai_config.json`**:
```json
{
  "ai_provider": "gemini",  // "openai", "gemini", or "local"
  "openai_api_key": "YOUR_OPENAI_API_KEY_HERE",
  "gemini_api_key": "YOUR_GEMINI_API_KEY_HERE",
  "local_llm_url": "http://localhost:11434",
  "fallback_to_patterns": true
}
```

### 3. System Configuration

Edit **`enhanced_config.py`** for:
- Base paths
- Threshold settings
- GUI preferences
- Performance tuning

---

## Usage

### Basic Usage (Console)

Run the daily extraction and comparison:
```bash
python main.py
```

This will:
1. Download today's product data from ProviderA XML feed
2. Download today's product data from ProviderB (web scraping + XML)
3. Compare with previous day's data
4. Generate difference reports

### Enhanced Usage (with GUI)

Run the enhanced system with full GUI:
```bash
python Enhanced_GUI.py
```

Or run the enhanced main program:
```bash
python enhanced_main.py
```

### Automated/Headless Mode

For scheduled tasks (no GUI):
```python
from enhanced_main import EnhancedMainProgram

program = EnhancedMainProgram()
program.initialize_systems()
program.run_headless()
```

---

## Module Documentation

### `main.py` - Main Entry Point

**Purpose:** Orchestrates the daily data extraction workflow.

**Functions:**
- `get_output_folders(base_path)` - Creates/returns output folder paths
- `get_latest_file(folder_path, file_prefix)` - Finds most recent data file
- `main()` - Main execution loop

### `Combined.py` - ProviderA Data Extraction

**Purpose:** Downloads and parses paginated XML product feeds.

**Key Features:**
- Automatic pagination handling
- Retry logic with exponential backoff
- Outputs both TXT and CSV formats

**Output:**
- `product_YYYY-MM-DD.txt` - Human-readable product list
- `product_YYYY-MM-DD.csv` - Machine-readable product data

### `Difference.py` - Comparison Engine

**Purpose:** Compares two product files and generates detailed difference reports.

**Outputs:**
- `differences_DATE1_DATE2.txt` - Comprehensive differences
- `New_Products/` - Newly added products
- `Removed_Products/` - Products no longer available
- `Stock_Changes/` - Stock level changes
- `Price_Changes/` - Price modifications
- `Summary/` - Daily comparison summary

### `site_ProviderB.py` - ProviderB Web Scraper

**Purpose:** Scrapes stock data from ProviderB's web interface using Selenium.

**Features:**
- Headless Chrome operation
- Automatic navigation through category pages
- Handles authentication via URL credentials

### `product_list_providerB.py` - ProviderB XML Extractor

**Purpose:** Extracts product information from ProviderB's XML feed.

**Output:**
- `product_list_YYYY-MM-DD.csv` - Product catalog with stock status

### `cross_reference_system.py` - Cross-Reference Detection

**Purpose:** Matches products between ProviderA and ProviderB using prefix-based ID matching.

**Example Matching:**
- `A7206AA` (ProviderA) ↔ `IDSA7206AA` (ProviderB)
- `123456` (ProviderA) ↔ `GRO123456` (ProviderB)

**Known Prefixes:** ART, BIS, DEF, IDS, IDSA, GRO, etc.

### `low_movement_tracker.py` - Stagnant Product Tracking

**Purpose:** Identifies products with no stock/price changes over time.

**Thresholds:**
- Stagnant: 7 days without changes
- Exclusion: 14 days without changes (removed from daily monitoring)

---

## Data Flow

```
┌─────────────────────┐     ┌─────────────────────┐
│  ProviderA XML Feed │     │  ProviderB Sources  │
│    (Combined.py)    │     │  (site_ProviderB.py)│
└──────────┬──────────┘     └──────────┬──────────┘
           │                           │
           ▼                           ▼
┌───────────────────────────────────────────────┐
│              Product Files                     │
│   ~/Desktop/Extracted/ProviderA/Products/     │
│   ~/Desktop/Extracted/ProviderB/Products/     │
└───────────────────────┬───────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────┐
│         Difference.py                   │
│    Compare today vs yesterday          │
└────────────────────┬────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────┐
│         Output Reports                   │
│   - Differences                         │
│   - Stock Changes                       │
│   - Price Changes                       │
│   - New/Removed Products                │
└─────────────────────────────────────────┘
```

---

## Output Files

### Default Output Location
```
~/Desktop/Extracted/
├── ProviderA/
│   ├── Products/
│   │   ├── product_2024-01-15.txt
│   │   └── product_2024-01-15.csv
│   ├── Differences/
│   │   ├── New_Products/
│   │   ├── Removed_Products/
│   │   ├── Stock_Changes/
│   │   ├── Price_Changes/
│   │   └── Summary/
│   └── Unlisted/
├── ProviderB/
│   ├── Products/
│   ├── Differences/
│   └── List/
├── Database/
│   ├── A_database_main.csv
│   └── B_database_changelog.csv
└── Movement/
    └── low_movement_YYYY-MM-DD.csv
```

---

## AI Integration

### Supported Providers

1. **Google Gemini** (Recommended)
   - Model: `gemini-1.5-flash`
   - Free tier available
   - Get API key: https://makersuite.google.com/app/apikey

2. **OpenAI GPT**
   - Model: `gpt-3.5-turbo`
   - Paid API
   - Get API key: https://platform.openai.com/api-keys

3. **Local LLM (Ollama)**
   - Model: `llama2`
   - Free, runs locally
   - Install: https://ollama.ai/

### AI Chat Examples

```
User: "What's the stock for ABC123?"
AI: "The stock level for ABC123 is 45 units."

User: "Show me products from ProviderA"
AI: "Currently tracking 1,234 products from ProviderA..."

User: "System status"
AI: "🖥️ System Status: All systems operational..."
```

---

## GUI Features

### Enhanced Data Manager GUI

The GUI provides:

1. **Dashboard Tab**
   - Provider status overview
   - Total products count
   - Quick statistics

2. **Data View Tab**
   - Browse all products
   - Search and filter
   - Sort by any column

3. **Unification Tab**
   - Cross-reference matches
   - Provider comparison
   - Unified product view

4. **Tracking Tab**
   - Low movement products
   - Stagnant inventory alerts
   - Movement statistics

5. **AI Chat Tab**
   - Natural language queries
   - Product information lookup
   - System status checks

### Keyboard Shortcuts
- `F11` - Toggle fullscreen
- `Escape` - Exit fullscreen
- `Ctrl++` - Increase font size
- `Ctrl+-` - Decrease font size

---

## Troubleshooting

### Common Issues

1. **ChromeDriver version mismatch**
   ```
   Error: Chrome version must match ChromeDriver version
   Solution: Download matching ChromeDriver from chromedriver.chromium.org
   ```

2. **XML Feed timeout**
   ```
   Error: Connection timeout
   Solution: Check URL, increase DOWNLOAD_TIMEOUT in enhanced_config.py
   ```

3. **No data files found**
   ```
   Error: No matching files found
   Solution: Run extraction first with `python main.py`
   ```

4. **AI not responding**
   ```
   Error: AI model not available
   Solution: Check API key in ai_config.json, verify internet connection
   ```

### Log Files

Logs are stored in:
- `~/Desktop/Extracted/logs/` (main program)
- `logs/` (GUI debug logs)

---

## License

This project is proprietary software. All rights reserved.

---

## Support

For issues or feature requests, please contact the development team.

---

*Last updated: 2026*
