import datetime
import streamlit as st

min_date = datetime.date(2024, 1, 1)
max_date = datetime.date(2100, 12, 31)  # Represents 'never'

d = st.date_input(
    "Select your vacation period",
    (min_date, min_date + datetime.timedelta(days=6)),
    min_date,
    max_date,
)
date1 = d[0]
date2 = d[1]

print(type(date1), date2)