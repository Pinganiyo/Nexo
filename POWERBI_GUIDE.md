# 📊 Connecting FilmRecomender to Power BI

This guide explains how to connect the FilmRecomender data to Microsoft Power BI for creating dashboards and visualizations.

---

## 🎯 Available Data Sources

Your project provides multiple ways to connect to Power BI:

| Method | Best For | Real-time? |
|--------|----------|------------|
| **CSV File** | Quick analysis, static data | No |
| **REST API** | Live dashboards | Yes |
| **OData Feed** | DirectQuery mode | Yes |

---

## 📁 Method 1: Direct CSV Connection (Easiest)

### Step-by-step:

1. **Open Power BI Desktop**
2. Click **Home** → **Get Data** → **Text/CSV**
3. Navigate to: `data/processed/movies-cinemagoer.csv`
4. Click **Load** or **Transform Data**

### Available Columns (21,393 movies):
- `title`, `year`, `rating`, `votes`
- `genres`, `director`, `cast`
- `countries`, `languages`, `runtimes`
- `plot`, `plot outline`

### Recommended Transformations:
```powerquery
// Split genres into rows for better analysis
= Table.ExpandListColumn(
    Table.TransformColumns(Source, {{"genres", each Text.Split(_, ", ")}}), 
    "genres"
)
```

---

## 🌐 Method 2: REST API Connection

### Prerequisites:
- Start the API: `uvicorn src.api.app:app --reload --port 8000`

### Available Export Endpoints:

| Endpoint | Description | Power BI Use |
|----------|-------------|--------------|
| `/api/v1/export/movies/csv` | Full movie data as CSV | Tables, Cards |
| `/api/v1/export/clusters/summary` | Cluster statistics | Cluster analysis |
| `/api/v1/export/genres/distribution` | Genre breakdown | Pie/Bar charts |
| `/api/v1/export/years/distribution` | Year distribution | Time series |
| `/api/v1/export/ratings/distribution` | Rating stats | Histograms |

### Connection Steps:

1. **Open Power BI Desktop**
2. Click **Home** → **Get Data** → **Web**
3. Enter URL: `http://localhost:8000/api/v1/export/genres/distribution`
4. Power BI will detect JSON and allow you to expand records

### Example: Genre Distribution Dashboard

```
URL: http://localhost:8000/api/v1/export/genres/distribution

Response:
{
  "total_movies": 21393,
  "genres": [
    {"genre": "Drama", "count": 8234, "percentage": 38.49},
    {"genre": "Comedy", "count": 4521, "percentage": 21.13},
    ...
  ]
}
```

---

## 📡 Method 3: OData Feed (Best for DirectQuery)

The OData endpoint provides paginated data optimized for Power BI's DirectQuery mode.

### Connection Steps:

1. **Open Power BI Desktop**
2. Click **Home** → **Get Data** → **OData Feed**
3. Enter URL: `http://localhost:8000/api/v1/export/powerbi/odata?table=movies`

### Available Tables:

| Table | URL Parameter |
|-------|---------------|
| Movies | `?table=movies` |
| Clusters | `?table=clusters` |
| Genres | `?table=genres` |
| Years | `?table=years` |

### Pagination:
- Use `top` and `skip` parameters: `?table=movies&top=1000&skip=0`

---

## 📈 Recommended Visualizations

### 1. Genre Analysis Dashboard
- **Pie Chart**: Genre distribution
- **Stacked Bar**: Genres by decade
- **Treemap**: Genre popularity

### 2. Temporal Analysis
- **Line Chart**: Movies per year
- **Area Chart**: Movies by decade
- **Slicer**: Filter by year range

### 3. Quality Metrics
- **Histogram**: Rating distribution
- **Scatter Plot**: Rating vs Votes
- **Card**: Average rating, total movies

### 4. Cluster Analysis
- **Scatter Plot**: UMAP visualization (x, y coordinates)
- **Table**: Cluster statistics
- **Bar Chart**: Cluster sizes

---

## 🔄 Scheduled Refresh

For automatic data updates:

1. Publish report to Power BI Service
2. Configure **Gateway** for on-premises data
3. Set refresh schedule in dataset settings

### API Requirements for Refresh:
- API must be accessible from Power BI Service
- Consider deploying API to cloud (Azure, AWS, etc.)
- Use environment variables for API URLs

---

## 📊 Sample DAX Measures

```dax
// Average Rating
Avg Rating = AVERAGE(movies[rating])

// Movies with high ratings
High Rated = CALCULATE(COUNTROWS(movies), movies[rating] >= 7)

// Genre Count
Genre Count = DISTINCTCOUNT(genres[genre])

// Year-over-Year Growth
YoY Growth = 
VAR CurrentYear = SUM(movies[count])
VAR PreviousYear = CALCULATE(SUM(movies[count]), DATEADD(years[year], -1, YEAR))
RETURN DIVIDE(CurrentYear - PreviousYear, PreviousYear, 0)
```

---

## 🐍 Export Script (Alternative)

If you need custom exports, run this script:

```python
import pandas as pd
from pathlib import Path

# Load data
df = pd.read_csv("data/processed/movies-cinemagoer.csv")

# Export for Power BI (with optimizations)
df_export = df[['title', 'year', 'genres', 'director', 'rating', 'votes', 'countries']].copy()
df_export.to_csv("data/exports/powerbi_movies.csv", index=True, index_label='movie_id')
df_export.to_json("data/exports/powerbi_movies.json", orient='records')
df_export.to_excel("data/exports/powerbi_movies.xlsx", index=True, index_label='movie_id')
```

---

## 🔗 Quick Reference URLs

When API is running on `localhost:8000`:

| Data | URL |
|------|-----|
| Movies CSV | `http://localhost:8000/api/v1/export/movies/csv` |
| Clusters | `http://localhost:8000/api/v1/export/clusters/summary` |
| Genres | `http://localhost:8000/api/v1/export/genres/distribution` |
| Years | `http://localhost:8000/api/v1/export/years/distribution` |
| Ratings | `http://localhost:8000/api/v1/export/ratings/distribution` |
| OData | `http://localhost:8000/api/v1/export/powerbi/odata?table=movies` |
| API Docs | `http://localhost:8000/docs` |

---

## ❓ Troubleshooting

### "Cannot connect to web source"
- Ensure API is running: `uvicorn src.api.app:app --port 8000`
- Check firewall settings

### "Data format not recognized"
- Use JSON.Document() in Power Query for API responses
- For CSV endpoints, ensure proper Content-Type

### "Too many rows"
- Use `limit` parameter: `/export/movies/csv?limit=5000`
- Use OData pagination with `top` and `skip`
