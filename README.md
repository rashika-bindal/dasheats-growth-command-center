# DashEats Dubai — Growth Decision Brief Generator

Fictional food-delivery dataset and Streamlit prototype for a Careem Growth Manager take-home challenge.

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

The prototype deliberately separates deterministic analytics from AI: revenue variance and business signals are calculated in Python first; the generated AI prompt receives verified metrics and signals only.
