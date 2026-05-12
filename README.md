# Chat with Customer Data

A simple data-driven chat tool for Pune real estate customer leads. The tool answers natural language questions using the provided Excel dataset without relying purely on AI guesses.

## Project Overview

This project loads `pune_real_estate_leads_updated.xlsx` and supports queries such as:
- `How many customers have budget above 90 lakhs?`
- `List customers looking for 2BHK in Pune`
- `What is the average budget?`
- `Give a summary of all high-intent customers`

It uses `pandas` to process the dataset and a lightweight rule-based query parser to return accurate, data-backed answers.

## Files

- `chat_customer_data.py`: CLI chat tool for querying the dataset.
- `streamlit_app.py`: Optional Streamlit UI for interactive questions.
- `pune_real_estate_leads_updated.xlsx`: Input dataset.
- `requirements.txt`: Python dependencies.

## Installation

1. Create and activate a Python environment.
2. Install dependencies:
   ```bash
   python -m pip install -r requirements.txt
   ```

## Run the CLI tool

```bash
python chat_customer_data.py
```

Then enter questions like:
- `How many customers have budget above 90 lakhs?`
- `List customers looking for 2BHK in Pune`
- `What is the average budget?`
- `Give a summary of all high-intent customers`

## Run the Streamlit app

```bash
streamlit run streamlit_app.py
```

## Example Queries

- `How many customers have budget above 90 lakhs?`
- `List customers looking for 2BHK in Magarpatta`
- `What is the average budget?`
- `Show top locations by lead count`
- `Give a summary of all high-intent customers`
