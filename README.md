# DSV AI Financial Intelligence

Streamlit dashboard for the DSV APAC financial intelligence and XFusion billing demo.

## Run locally

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

The app reads `XFusion AI Calculation (Rev A) June.xlsx` from the same directory.

## Deploy with Streamlit Community Cloud

1. Push this directory to a GitHub repository.
2. Open Streamlit Community Cloud and choose **Create app**.
3. Select the repository, branch `main`, and entrypoint `app.py`.
4. Deploy.

The repository includes:

- `app.py` - Streamlit entrypoint
- `xfusion_pages.py` - XFusion dashboard pages
- `dsv_engine.py` - Excel billing and anomaly engine
- `portfolio.py` and `pages_extra.py` - portfolio and country views
- `XFusion AI Calculation (Rev A) June.xlsx` - demo workbook
- `requirements.txt` - Python dependencies

Do not commit passwords, API keys, or private customer data. Use Streamlit secrets for credentials if they are added later.
