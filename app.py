import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="My Power BI Dashboard",
    layout="wide"
)

st.title("📊 My Interactive Dashboard")

# Load dataset
df = pd.read_csv("dataset.csv")

# Show dataset
st.subheader("Dataset Overview")

col1, col2, col3 = st.columns(3)

col1.metric("Total Records", len(df))
col2.metric("Total Columns", len(df.columns))
col3.metric("Missing Values", int(df.isnull().sum().sum()))

# Filters
st.sidebar.header("Dashboard Filters")

for column in df.select_dtypes(include="object").columns[:3]:
    options = ["All"] + sorted(df[column].dropna().astype(str).unique().tolist())
    selected = st.sidebar.selectbox(column, options)

    if selected != "All":
        df = df[df[column].astype(str) == selected]

# Data table
st.subheader("Filtered Data")
st.dataframe(df, use_container_width=True)

# Charts
numeric_columns = df.select_dtypes(include="number").columns

if len(numeric_columns) > 0:
    st.subheader("Data Visualization")

    selected_column = st.selectbox(
        "Select a metric",
        numeric_columns
    )

    st.bar_chart(df[selected_column])
else:
    st.info("No numeric columns available for charts.")
