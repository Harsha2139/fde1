# Netflix Movies and TV Shows Analysis - Interactive Data Analytics Website

Flask + Pandas/NumPy backend, HTML/CSS/JavaScript frontend, Chart.js charts, Font Awesome icons. Data is stored in a SQLite database (`dataset/netflix.db`, table `titles`). On first run the app creates it automatically from `dataset/netflix_titles.csv` (Kaggle: shivamb/netflix-shows, included); a pre-built `netflix.db` is also included.

## Run on Windows (VS Code terminal / PowerShell)
```powershell
cd netflix_analysis
py -m venv .venv
.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py app.py
```
Open http://127.0.0.1:5000

If PowerShell blocks the activate script, run once: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`.

## Pages
Dashboard, Content Type, Genres (interactive genre filter), Release Years, Countries (world map + two-country comparison), Ratings, Content Explorer (search, 5 filters, year range, sortable columns, pagination), Insights (auto-generated), Data Management (upload CSV, validation, preview, missing values, duplicate removal toggle, cleaned CSV download, export results as JSON/CSV).

## How it works
- `app.py`: Flask routes and JSON API (`/api/...`).
- `utils/data_processing.py`: loading, validation, cleaning (missing values -> "Unknown", ratings containing durations -> "Unknown", duplicates = same title + type + release year).
- `utils/analysis.py`: every statistic and insight, computed with Pandas from the loaded data (nothing hardcoded).
- `static/`: CSS, JS and bundled libraries (works offline). `templates/`: Jinja pages.

Multi-valued columns (country, listed_in) are split on commas, so a title counts once per country/genre.
An uploaded CSV replaces the contents of the SQLite `titles` table and is used on next start; "Restore default dataset" reloads the original CSV into the database. Delete `dataset/netflix.db` to rebuild it from the CSV. Inspect it with any SQLite tool, e.g. `sqlite3 dataset/netflix.db "SELECT type, COUNT(*) FROM titles GROUP BY type"`.
