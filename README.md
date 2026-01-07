# VintedAI Automation Suite

An AI-powered automation tool for Vinted sellers. Organize photos, generate listings, and schedule sales using Google's Gemini AI.

## Features

- **🔍 The Sorter** - Automatically groups photos by item using AI verification
- **🏷️ The Appraiser** - Generates SEO-optimized listings with market-based pricing
- **📅 The Strategist** - Schedules listings to Google Calendar for optimal posting times

## Setup

### 1. Clone & Install

```bash
git clone https://github.com/casius-connect/vinted-agent.git
cd vinted-agent
python -m venv venv
.\venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

### 2. Configure API Keys

Copy `.env.example` to `.env` and fill in your API keys:

```
GEMINI_API_KEY=your_gemini_api_key
SEARCH_API_KEY=your_google_custom_search_key
SEARCH_ENGINE_ID=your_search_engine_cx
GOOGLE_CLIENT_SECRET_PATH=credentials.json
```

### 3. Run

```bash
streamlit run app.py
```

## Requirements

- Python 3.11+
- Gemini API Key (from [Google AI Studio](https://aistudio.google.com/))
- Google Custom Search API Key (optional, for pricing)
- Google Cloud OAuth credentials (optional, for Calendar sync)

## License

MIT
