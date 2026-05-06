import streamlit as st
from auth import logout

st.title("Finance Tools Dashboard")
st.write("Welcome:", st.session_state.user["preferred_username"])

if st.button("Logout"):
    logout()