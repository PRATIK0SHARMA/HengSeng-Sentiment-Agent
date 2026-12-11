
import json
from pathlib import Path

import pandas as pd
import streamlit as st
import plotly.express as px

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="HengSeng Sentiment Agent",
    page_icon="📈",
    layout="wide"
)

ROOT = Path(__file__).resolve().parent
PROCESSED = ROOT / "data" / "processed"
PRICES = ROOT / "data" / "raw" / "prices"

st.title("📈 HengSeng Sentiment Price Prediction Agent")
st.caption(
    "Social sentiment • Financial news • Historical prices • "
    "Next-session prediction evaluation"
)

# --------------------------------------------------
# DATA LOADING
# --------------------------------------------------

@st.cache_data
def load_csv(path):
    return pd.read_csv(path, dtype={"ticker": str})


@st.cache_data
def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


@st.cache_data
def load_all_data():
    ticker_sentiment = load_csv(
        PROCESSED / "sentiment_ticker_summary.csv"
    )

    source_sentiment = load_csv(
        PROCESSED / "sentiment_source_summary.csv"
    )

    prediction_features = load_csv(
        PROCESSED / "prediction_features.csv"
    )

    predictions = load_csv(
        PROCESSED / "walk_forward_predictions.csv"
    )

    prices = load_csv(
        PRICES / "all_prices.csv"
    )

    news_summary = load_json(
        PROCESSED / "news_comparison_summary.json"
    )

    metrics = load_json(
        PROCESSED / "walk_forward_metrics.json"
    )

    # Preserve leading zeros in ticker codes
    for df in [
        ticker_sentiment,
        source_sentiment,
        prediction_features,
        predictions,
        prices
    ]:
        df["ticker"] = df["ticker"].astype(str).str.zfill(4)

    # Parse dates
    for df, columns in [
        (prediction_features, ["date", "target_date"]),
        (predictions, ["date", "target_date"]),
        (prices, ["date"])
    ]:
        for column in columns:
            if column in df.columns:
                df[column] = pd.to_datetime(
                    df[column], errors="coerce"
                )

    return (
        ticker_sentiment,
        source_sentiment,
        prediction_features,
        predictions,
        prices,
        news_summary,
        metrics
    )


try:
    (
        ticker_sentiment,
        source_sentiment,
        prediction_features,
        predictions,
        prices,
        news_summary,
        metrics
    ) = load_all_data()

except Exception as error:
    st.error(f"Unable to load project data: {error}")
    st.stop()


# --------------------------------------------------
# SIDEBAR FILTERS
# --------------------------------------------------

st.sidebar.header("Dashboard Filters")

exchange_options = ["All", "HKEX", "KRX"]

selected_exchange = st.sidebar.selectbox(
    "Select exchange",
    exchange_options
)

if selected_exchange == "All":
    filtered_sentiment = ticker_sentiment.copy()
    filtered_sources = source_sentiment.copy()
    filtered_predictions = predictions.copy()
    filtered_prices = prices.copy()
else:
    filtered_sentiment = ticker_sentiment[
        ticker_sentiment["exchange"] == selected_exchange
    ].copy()

    filtered_sources = source_sentiment[
        source_sentiment["exchange"] == selected_exchange
    ].copy()

    filtered_predictions = predictions[
        predictions["ticker"].isin(
            filtered_sentiment["ticker"]
        )
    ].copy()

    filtered_prices = prices[
        prices["exchange"] == selected_exchange
    ].copy()


# --------------------------------------------------
# OVERVIEW METRICS
# --------------------------------------------------

st.header("Project Overview")

total_social = int(ticker_sentiment["total_records"].sum())
total_predictions = len(predictions)
total_assets = ticker_sentiment["ticker"].nunique()
total_price_rows = len(prices)

c1, c2, c3, c4 = st.columns(4)

c1.metric("Assets covered", total_assets)
c2.metric("Social records", f"{total_social:,}")
c3.metric("Price records", f"{total_price_rows:,}")
c4.metric("Test predictions", total_predictions)

st.info(
    "The dashboard uses stored historical datasets. "
    "It does not display live market prices or generate live forecasts."
)

st.divider()


# --------------------------------------------------
# STOCK SENTIMENT RANKINGS
# --------------------------------------------------

st.header("1. Stock Sentiment Rankings")

st.write(
    "Sentiment score = (positive classifications - negative "
    "classifications) / total records. The score ranges from -1 to +1."
)

ranking = filtered_sentiment.sort_values(
    "sentiment_score",
    ascending=False
)

if not ranking.empty:

    fig = px.bar(
        ranking,
        x="ticker",
        y="sentiment_score",
        color="exchange",
        hover_data=[
            "company",
            "total_records",
            "positive",
            "neutral",
            "negative"
        ],
        title="Social Sentiment Score by Stock"
    )

    fig.add_hline(y=0, line_dash="dash")
    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        ranking[
            [
                "ticker",
                "company",
                "exchange",
                "total_records",
                "positive",
                "neutral",
                "negative",
                "sentiment_score",
                "high_confidence_sentiment_score"
            ]
        ],
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Interpretation warning: assets with very few social records "
        "should not be treated as reliably ranked."
    )
else:
    st.warning("No sentiment records for this exchange.")

st.divider()


# --------------------------------------------------
# SENTIMENT DISTRIBUTION
# --------------------------------------------------

st.header("2. Sentiment Distribution")

if not filtered_sentiment.empty:

    distribution = filtered_sentiment[
        ["positive", "neutral", "negative"]
    ].sum().reset_index()

    distribution.columns = ["Sentiment", "Records"]

    fig = px.pie(
        distribution,
        names="Sentiment",
        values="Records",
        hole=0.4,
        title="Overall Social Sentiment Distribution"
    )

    st.plotly_chart(fig, use_container_width=True)

st.divider()


# --------------------------------------------------
# SOURCE-WISE SENTIMENT
# --------------------------------------------------

st.header("3. Source-wise Sentiment Analysis")

st.write(
    "Compare sentiment results from different social platforms. "
    "Different platforms may produce conflicting signals."
)

if not filtered_sources.empty:

    fig = px.bar(
        filtered_sources,
        x="ticker",
        y="sentiment_score",
        color="source",
        barmode="group",
        hover_data=[
            "company",
            "total_records",
            "high_confidence_sentiment_score"
        ],
        title="Sentiment Score by Source and Stock"
    )

    fig.add_hline(y=0, line_dash="dash")
    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        filtered_sources,
        use_container_width=True,
        hide_index=True
    )
else:
    st.warning("No source-wise records available.")

st.divider()


# --------------------------------------------------
# NEWS ANALYSIS
# --------------------------------------------------

st.header("4. Financial News Sentiment")

news_df = pd.DataFrame(news_summary)

if not news_df.empty:

    news_df["ticker"] = (
        news_df["ticker"].astype(str).str.zfill(4)
    )

    if selected_exchange != "All":
        news_tickers = filtered_sentiment["ticker"].tolist()
        news_df = news_df[
            news_df["ticker"].isin(news_tickers)
        ]

    if not news_df.empty:

        news_df["full_article_score"] = news_df[
            "full_article"
        ].apply(lambda x: x.get("sentiment_score", 0))

        news_df["headline_score"] = news_df[
            "headline"
        ].apply(lambda x: x.get("sentiment_score", 0))

        news_chart = news_df[
            [
                "ticker",
                "company",
                "full_article_score",
                "headline_score"
            ]
        ].melt(
            id_vars=["ticker", "company"],
            var_name="Text Type",
            value_name="Sentiment Score"
        )

        fig = px.bar(
            news_chart,
            x="ticker",
            y="Sentiment Score",
            color="Text Type",
            barmode="group",
            title="Headline vs Full-Article Sentiment"
        )

        fig.add_hline(y=0, line_dash="dash")
        st.plotly_chart(fig, use_container_width=True)

        st.dataframe(
            news_df[
                [
                    "ticker",
                    "company",
                    "article_count",
                    "full_article_score",
                    "headline_score",
                    "agreement_rate"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            "Headline and full-article predictions are separate "
            "features. They are not combined into one score."
        )

st.divider()


# --------------------------------------------------
# HISTORICAL PRICE INFORMATION
# --------------------------------------------------

st.header("5. Historical Stock Prices")

if not filtered_prices.empty:

    available_tickers = sorted(
        filtered_prices["ticker"].unique().tolist()
    )

    selected_ticker = st.selectbox(
        "Choose a stock",
        available_tickers
    )

    stock_prices = filtered_prices[
        filtered_prices["ticker"] == selected_ticker
    ].sort_values("date")

    if not stock_prices.empty:

        latest = stock_prices.iloc[-1]

        p1, p2, p3 = st.columns(3)

        p1.metric(
            "Latest stored close",
            f'{latest["close"]:,.2f} {latest["currency"]}'
        )

        p2.metric(
            "Latest available date",
            latest["date"].strftime("%Y-%m-%d")
        )

        p3.metric(
            "Trading records",
            len(stock_prices)
        )

        fig = px.line(
            stock_prices,
            x="date",
            y="close",
            title=f"{selected_ticker} Historical Closing Price"
        )

        st.plotly_chart(fig, use_container_width=True)

st.divider()


# --------------------------------------------------
# HISTORICAL PREDICTION RESULTS
# --------------------------------------------------

st.header("6. Next-Session Prediction Evaluation")

st.write(
    "These are historical walk-forward predictions. "
    "N+1 means the next available trading session, not necessarily "
    "the next calendar day."
)

m1, m2, m3 = st.columns(3)

m1.metric(
    "Model price MAPE",
    f'{metrics["model_price_mape_percent"]:.2f}%'
)

m2.metric(
    "Previous-close baseline MAPE",
    f'{metrics["baseline_price_mape_percent"]:.2f}%'
)

m3.metric(
    "Model directional accuracy",
    f'{metrics["model_direction_accuracy"] * 100:.2f}%'
)

st.subheader("Prediction Model vs Previous-Close Baseline")

comparison = pd.DataFrame({
    "Method": ["Ridge Regression", "Previous-Close Baseline"],
    "Return MAE": [
        metrics["model_return_mae_percentage_points"],
        metrics["baseline_return_mae_percentage_points"]
    ],
    "Return RMSE": [
        metrics["model_return_rmse_percentage_points"],
        metrics["baseline_return_rmse_percentage_points"]
    ],
    "Price MAPE (%)": [
        metrics["model_price_mape_percent"],
        metrics["baseline_price_mape_percent"]
    ]
})

st.dataframe(
    comparison,
    use_container_width=True,
    hide_index=True
)

st.warning(
    "In this small historical test, the Ridge model performed worse "
    "than the previous-close baseline on return MAE, return RMSE, "
    "and price MAPE. Its directional accuracy was also only 6.67%. "
    "These results do not establish reliable forecasting ability."
)

st.subheader("Individual Historical Predictions")

if not filtered_predictions.empty:

    st.dataframe(
        filtered_predictions[
            [
                "date",
                "target_date",
                "ticker",
                "company",
                "current_close",
                "actual_next_close",
                "predicted_next_close",
                "actual_direction",
                "predicted_direction"
            ]
        ],
        width="stretch",
        hide_index=True
    )

    st.caption(
        "The test contains 15 predictions across two test dates. "
        "Only nine distinct tickers appear in this prediction sample."
    )
else:
    st.info("No test predictions for the selected exchange.")

st.divider()


# --------------------------------------------------
# DATA COVERAGE AND LIMITATIONS
# --------------------------------------------------

st.header("7. Data Coverage and Limitations")

coverage = filtered_sentiment[
    ["ticker", "company", "exchange", "total_records"]
].copy()

coverage = coverage.rename(
    columns={"total_records": "Social Records"}
)

coverage["Coverage Status"] = coverage[
    "Social Records"
].apply(
    lambda n: "Very limited" if n < 10
    else "Limited" if n < 30
    else "More observations"
)

st.dataframe(
    coverage,
    use_container_width=True,
    hide_index=True
)

st.markdown(
    """
    **Important project limitations**

    - Social data coverage is uneven across assets and exchanges.
    - Some sources returned limited content or incomplete metadata.
    - Author follower counts were not consistently available.
    - The sentiment model can misclassify financial and multilingual text.
    - Long texts may be truncated during model inference.
    - News sentiment was predominantly neutral in the collected sample.
    - The prediction dataset contains only 39 usable observations.
    - The walk-forward evaluation contains only 15 test predictions
      over two dates.
    - Historical results are not evidence of live trading performance.
    """
)

st.divider()

st.caption(
    "HengSeng Sentiment Price Prediction Agent | "
    "Research prototype | Historical data and experimental results"
)

