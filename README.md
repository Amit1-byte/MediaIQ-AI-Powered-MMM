# MediaIQ — AI-Powered MMM & Marketing ROI Intelligence

An AI-powered multi-agent marketing analytics system designed
to streamline Marketing Mix Modeling (MMM), media ROI analysis,
data preparation and business decision-making.

## Business Problem

Marketing analytics teams spend significant time preparing
analytical datasets, iterating on MMM models and extracting
business insights from complex marketing data.

MediaIQ addresses these challenges using three specialized agents.

## The Three Agents

### 1. Data Engineering Agent
- Inspects incoming datasets and schemas.
- Identifies data quality issues.
- Standardizes marketing channel names.
- Validates and prepares analytical datasets.

### 2. MMM Model Agent
- Performs Marketing Mix Modeling.
- Applies adstock and saturation transformations.
- Evaluates model performance.
- Estimates channel-level contribution and ROI.
- Supports model experimentation and budget optimization.

### 3. Business Insight Agent
- Accepts natural-language business questions.
- Retrieves relevant data and model outputs.
- Explains brand-level and channel-level performance.
- Supports marketing decision-making.

## Architecture

User
  ↓
Business Insight Agent
  ↓
Approved Python / SQL Tools
  ↓
Data Engineering Agent → Analytical Dataset
  ↓
MMM Model Agent → ROI / Contribution / Optimization
  ↓
Business Insights

## Technology Stack

- Python
- Ollama / Qwen 2.5
- Pandas and NumPy
- DuckDB
- Scikit-learn
- Statsmodels
- SciPy
- Streamlit
- Plotly

## Running Locally

1. Clone the repository.
2. Create and activate a Python virtual environment.
3. Install requirements.
4. Install Ollama and pull the configured model.
5. Start the Streamlit application.



## Limitations

This is an assignment prototype built using synthetic data.
Model outputs are analytical estimates and should be validated
before being used for real-world budget decisions.

The local LLM configuration requires Ollama to be running.
The hosted demo, if enabled, may use a separate demonstration
mode without local Ollama inference.

## Author

Amit