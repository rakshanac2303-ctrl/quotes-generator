# QuoteVerse – Daily Inspiration Hub

A responsive, colourful web application built with **HTML, CSS, JavaScript, Python Flask, and SQLite** that fetches inspirational quotes from the **DummyJSON Quotes API** and automatically archives every generated quote with its date and time.

## Features

- **DummyJSON Quotes Integration**: Fetches random quotes and authors live from `https://dummyjson.com/quotes` (with automatic offline fallback if disconnected).
- **Mood-Based Categories**: Generate and filter quotes across **Motivation**, **Wisdom**, **Happiness**, **Calm**, **Resilience**, and **Creativity**.
- **Automatic SQLite Persistence**: Every generated quote is automatically stored in `quoteverse.db` with timestamp, mood, and source metadata.
- **Modern Colourful Dashboard (`/`)**: Spotlight animated quote card, live summary stats, interactive mood explorer bars, and recent inspirations feed.
- **Quote History Page (`/history`)**: Real-time search across quote text, author, and mood; filter by mood or favourites; sort by newest, oldest, favourites, or author; delete individual entries or clear non-favourites.
- **Favourite, Copy & Share**: Toggle favourites in SQLite, copy formatted quotes to clipboard, share via X / WhatsApp / Web Share API, or download a PNG quote card.
- **Dark & Light Mode**: Smooth theme toggle persisted in `localStorage`.

## Project Structure

```text
quotes/
├── app.py                  # Flask server, pages, REST API, DummyJSON client
├── database.py             # SQLite schema & query helpers
├── moods.py                # Mood categories, classifier, and offline fallback
├── requirements.txt        # Python dependencies
├── static/
│   ├── css/style.css       # Responsive themes & animations
│   └── js/
│       ├── main.js         # Shared theme, toast, copy & share modal utilities
│       ├── dashboard.js    # Dashboard interactions & live stats
│       └── history.js      # History search, filters & card management
└── templates/
    ├── base.html           # Shared layout, navbar & share modal
    ├── index.html          # Dashboard page
    └── history.html        # Quote History page
```

## Running Locally

1. **Navigate to the project folder**:
   ```bash
   cd path/to/quotes
   ```

2. **(Optional) Create and activate a virtual environment**:
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # macOS/Linux:
   source .venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Start the Flask server**:
   ```bash
   python app.py
   ```

5. **Open in your browser**:
   - Dashboard: `http://127.0.0.1:5000/`
   - Quote History: `http://127.0.0.1:5000/history`
