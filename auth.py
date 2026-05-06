import streamlit as st
import requests
import hashlib
import base64
import secrets
import urllib.parse
import json
import jwt

KEYCLOAK_URL = "http://localhost:8200"
REALM = "finance-tools"
CLIENT_ID = "finance-tools-client"
REDIRECT_URI = "http://localhost:8501"

AUTH_URL = f"{KEYCLOAK_URL}/realms/{REALM}/protocol/openid-connect/auth"
TOKEN_URL = f"{KEYCLOAK_URL}/realms/{REALM}/protocol/openid-connect/token"


def generate_code_verifier():
    return secrets.token_urlsafe(64)


def generate_code_challenge(v):
    digest = hashlib.sha256(v.encode()).digest()
    return base64.urlsafe_b64encode(digest).decode().rstrip("=")


def encode_state(v):
    raw = json.dumps({"verifier": v}).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def decode_state(s):
    padding = "=" * (-len(s) % 4)
    return json.loads(base64.urlsafe_b64decode(s + padding).decode())


def init_auth():
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

    if "user" not in st.session_state:
        st.session_state.user = None

    if "silent_failed" not in st.session_state:
        st.session_state.silent_failed = False


def login(silent=False):
    verifier = generate_code_verifier()
    challenge = generate_code_challenge(verifier)
    state = encode_state(verifier)

    params = {
        "client_id": CLIENT_ID,
        "response_type": "code",
        "scope": "openid profile email",
        "redirect_uri": REDIRECT_URI,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "state": state
    }

    if silent:
        params["prompt"] = "none"

    url = AUTH_URL + "?" + urllib.parse.urlencode(params)

    if silent:
        st.markdown(
            f'<meta http-equiv="refresh" content="0; url={url}">',
            unsafe_allow_html=True
        )
    else:
        st.link_button("Login with Keycloak", url, use_container_width=True)


def callback():
    params = st.query_params

    # silent login gagal
    if "error" in params:
        st.session_state.silent_failed = True
        st.query_params.clear()
        st.rerun()
        return

    if "code" in params and not st.session_state.authenticated:
        code = params["code"]
        state = params["state"]

        if isinstance(code, list):
            code = code[0]

        if isinstance(state, list):
            state = state[0]

        verifier = decode_state(state)["verifier"]

        data = {
            "grant_type": "authorization_code",
            "client_id": CLIENT_ID,
            "code": code,
            "redirect_uri": REDIRECT_URI,
            "code_verifier": verifier
        }

        token = requests.post(TOKEN_URL, data=data).json()

        access_token = token["access_token"]

        user = jwt.decode(access_token, options={"verify_signature": False})

        st.session_state.authenticated = True
        st.session_state.user = user
        st.session_state.silent_failed = False

        st.query_params.clear()
        st.rerun()


def require_auth(role="common-user", check_only=False):
    init_auth()
    callback()

    if not st.session_state.authenticated:
        if check_only:
            return False

        # coba silent login sekali
        if not st.session_state.silent_failed:
            login(silent=True)
            st.stop()

        st.info("Please login first")
        login()
        st.stop()

    roles = st.session_state.user.get("realm_access", {}).get("roles", [])

    if role not in roles:
        st.error("ACCESS DENIED")
        st.stop()

    return True


def logout():
    st.session_state.clear()
    st.cache_data.clear()
    st.cache_resource.clear()
    st.query_params.clear()

    logout_url = (
        f"{KEYCLOAK_URL}/realms/{REALM}/protocol/openid-connect/logout"
        f"?post_logout_redirect_uri={urllib.parse.quote(REDIRECT_URI)}"
        f"&client_id={CLIENT_ID}"
    )

    st.markdown(
        f'<meta http-equiv="refresh" content="0; url={logout_url}">',
        unsafe_allow_html=True
    )
    st.stop()