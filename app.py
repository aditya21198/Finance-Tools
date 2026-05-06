import streamlit as st
from auth import require_auth

st.set_page_config(layout="wide")

# init auth state
require_auth(check_only=True)

if not st.session_state.get("authenticated", False):
    require_auth()
    st.stop()

pages = {
    "Main": [
        st.Page("dashboard.py", title="Dashboard"),
    ],
    "Finance": [
        st.Page("pages/tanda_terima.py", title="Tanda Terima"),
        st.Page("pages/approval_payment_check.py", title="Approval Payment Check/Internet Banking")
    ]
}

st.markdown("""
    <style>
        /* Hide deploy button & toolbar */
        [data-testid="stToolbar"] {display: none !important;}
        
        /* Hide top decoration line */
        [data-testid="stDecoration"] {display: none !important;}
    </style>
""", unsafe_allow_html=True)
pg = st.navigation(pages)
pg.run()