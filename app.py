%%writefile app.py
# Streamlit app for the saved TMAX and TMIN linear regression models.
# app.py runs as an independent program, so it imports its own libraries.

from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Michigan Temperature Trend Predictor")

# Typical error of the linear models on the 2021-2025 hold-out test (from the notebook)
HOLDOUT_RMSE = {"TMAX": 0.873, "TMIN": 0.844}

# __file__ is the path of app.py, and .parent is the folder containing it.
MODEL_DIR = Path(__file__).parent

# Load the saved models and training details once and reuse them across reruns.
@st.cache_resource
def load_models():
    max_model = joblib.load(MODEL_DIR / "tmax_linear_model.joblib")
    min_model = joblib.load(MODEL_DIR / "tmin_linear_model.joblib")
    with open(MODEL_DIR / "model_info.json") as f:
        info = json.load(f)
    return max_model, min_model, info

try:
    max_model, min_model, info = load_models()
except FileNotFoundError:
    st.error(
        "Model files missing. Place tmax_linear_model.joblib, "
        "tmin_linear_model.joblib, and model_info.json in the same folder as app.py."
    )
    st.stop()

train_start, train_end = info["training_years"]


# Build the web interface.
st.title("Michigan Temperature Trend Predictor")
st.caption(
    "Educational demo using NOAA data from five Michigan stations. "
    "Not a weather forecast."
)

st.sidebar.header("Model details")
st.sidebar.write(f"Trained on: {train_start}-{train_end}")
st.sidebar.metric("TMAX trend", f"{info['TMAX_trend_per_decade']:.2f} °C / decade")
st.sidebar.metric("TMIN trend", f"{info['TMIN_trend_per_decade']:.2f} °C / decade")
st.sidebar.caption(
    f"Hold-out test RMSE (2021-2025): TMAX {HOLDOUT_RMSE['TMAX']:.2f}°C, "
    f"TMIN {HOLDOUT_RMSE['TMIN']:.2f}°C"
)

# A form groups the input so the model runs once when the user submits.
with st.form("year_form"):
    year = st.number_input(
        "Year to predict",
        min_value=int(train_start),
        max_value=2050,
        value=int(train_end),
        step=1
    )
    submitted = st.form_submit_button("Predict temperatures")


# Send the year to the saved models and show the results.
if submitted:
    # The models were trained on raw calendar years, shaped as a single column.
    X_new = np.array([[year]])

    tmax_pred = float(max_model.predict(X_new)[0])
    tmin_pred = float(min_model.predict(X_new)[0])

    st.subheader(f"Predicted annual averages for {year}")
    col1, col2, col3 = st.columns(3)
    col1.metric("Average maximum (TMAX)", f"{tmax_pred:.2f} °C")
    col2.metric("Average minimum (TMIN)", f"{tmin_pred:.2f} °C")
    col3.metric("Gap (TMAX - TMIN)", f"{tmax_pred - tmin_pred:.2f} °C")

    st.caption(
        f"Typical prediction error is roughly +/- {HOLDOUT_RMSE['TMAX']:.1f}°C "
        "because individual years vary widely around the trend."
    )

    if year > train_end:
        st.warning(
            f"{year} is beyond the training data ({train_start}-{train_end}). "
            "This is a straight-line extension of a weak trend, not a forecast."
        )

    # Show the fitted trend lines up to the chosen year.
    years = np.arange(train_start, max(int(year), int(train_end)) + 1)
    trend_df = pd.DataFrame(
        {
            "TMAX trend": max_model.predict(years.reshape(-1, 1)),
            "TMIN trend": min_model.predict(years.reshape(-1, 1)),
        },
        index=years
    )
    st.line_chart(trend_df)
    st.caption("Chart shows the fitted trend lines, not observed temperatures.")