# MediaIQ - AI-Powered Marketing Mix Modeling and ROI Intelligence

MediaIQ is a Streamlit application with four recruiter-facing sections:

1. Data Engineering Agent
2. MMM Model Agent
3. Business Insights
4. Model Results

The application uses synthetic FMCG marketing data and a prototype Ridge-based Marketing Mix Model.

## Architecture

- `app.py`: Streamlit interface and session orchestration
- `agents/`: Data, MMM, and business-insight agent implementations
- `core/`: data quality, MMM, ROI, database, query, optimizer, LLM, and demo utilities
- `data/raw/`: committed synthetic sales, media, and promotion inputs
- `data/processed/`: analytical dataset prepared by the data pipeline
- `data/reports/`: quarantined invalid or duplicate media records
- `data/synthetic_ground_truth.csv`: synthetic reference parameters

## Application Modes

### Local mode

Set `DEMO_MODE=false` in `.env`, install Ollama, and pull the configured model:

```powershell
ollama pull qwen2.5:1.5b
```

Local mode uses the existing agent implementations and Ollama for intent classification and business explanations.

### Hosted demo mode

The default is `DEMO_MODE=true`. Hosted demo mode does not require Ollama or a local server. It:

- prepares the committed synthetic datasets deterministically
- runs the real Python cleaning and aggregation pipeline
- trains the existing Ridge/adstock/Hill MMM for each brand
- calculates model contributions and iROAS
- uses deterministic, clearly labelled responses for supported business questions

Set this in Streamlit Cloud under **Settings > Secrets**:

```toml
DEMO_MODE = "true"
```

## Run Locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

Open `http://localhost:8501`.

## Generate or Refresh Synthetic Data

```powershell
python generate_data.py
python introduce_issues.py
python -m pytest -q
streamlit run app.py
```

The generated raw data is synthetic and contains no private or employer data.

## Model Limitations

- The MMM is a prototype Ridge regression with adstock, Hill saturation, promotion, trend, and seasonality variables.
- Results are model estimates, not causal evidence.
- iROAS is an estimated incremental revenue-to-media-spend ratio.
- The holdout R-squared can be negative for an underperforming model.
- Budget optimization uses fitted model response functions and should not be presented as guaranteed outcomes.
- Production use would require stronger validation, uncertainty estimation, marketing-domain review, and approved data governance.

## Tests

```powershell
python -m pytest -q
```
