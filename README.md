
# Hang Seng & KRX Sentiment Price Prediction Agent

A Python-based AI agent that combines social media sentiment,
financial news, and historical market prices to predict
the next trading session's stock price.

## Markets Covered

- Hong Kong Stock Exchange (HKEX)
- Korea Exchange (KRX)

## Technologies

- Python
- Apify
- Exa
- NLP / Sentiment Analysis
- Scikit-learn
- Pandas
- Streamlit

## Main Features

1. Social media data collection
2. Financial news ingestion
3. AI-powered sentiment analysis
4. Stock trend classification
5. Next-session price prediction
6. Out-of-sample model evaluation
7. Interactive visual dashboard

## Installation

```bash
pip install -r requirements.txt
```

## Configuration

Create a `.env` file using `.env.example` as a template.
Add your own API credentials.

## Execution

```bash
python -m hengseng_agent.check_setup
```

## Project Status

Initial development and configuration.
