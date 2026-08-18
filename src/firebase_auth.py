import json
import os

import streamlit as st
from dotenv import load_dotenv


load_dotenv()


FIREBASE_ENV_MAP = {
    "apiKey": "FIREBASE_API_KEY",
    "authDomain": "FIREBASE_AUTH_DOMAIN",
    "projectId": "FIREBASE_PROJECT_ID",
    "storageBucket": "FIREBASE_STORAGE_BUCKET",
    "messagingSenderId": "FIREBASE_MESSAGING_SENDER_ID",
    "appId": "FIREBASE_APP_ID",
    "measurementId": "FIREBASE_MEASUREMENT_ID",
}

FIREBASE_REQUIRED_KEYS = (
    "apiKey",
    "authDomain",
    "projectId",
    "messagingSenderId",
    "appId",
)


def load_firebase_config() -> dict[str, str]:
    config = {}
    for config_key, env_key in FIREBASE_ENV_MAP.items():
        value = os.getenv(env_key, "").strip()
        if not value:
            try:
                value = str(st.secrets.get(env_key, "")).strip()
            except Exception:
                value = ""
        config[config_key] = value
    return {key: value for key, value in config.items() if value}


def firebase_auth_ready(config: dict[str, str]) -> bool:
    return all(config.get(key) for key in FIREBASE_REQUIRED_KEYS)


_FIREBASE_AUTH_HTML = """
<div id="firebase-auth-root"></div>
"""


_FIREBASE_AUTH_CSS = """
:host {
  display: block;
  width: 100%;
}

#firebase-auth-root {
  width: 100%;
}

.auth-card {
  background: #111113;
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 14px;
  padding: 14px 12px;
  color: #e5e7eb;
  font-family: Inter, sans-serif;
  box-shadow: 0 10px 24px rgba(0, 0, 0, 0.22);
}

.auth-eyebrow {
  color: #6b7280;
  font-size: 8px;
  font-weight: 700;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  margin-bottom: 8px;
}

.auth-title {
  color: #f9fafb;
  font-size: 14px;
  font-weight: 700;
  margin-bottom: 4px;
}

.auth-copy {
  color: #9ca3af;
  font-size: 11px;
  line-height: 1.55;
}

.auth-button {
  width: 100%;
  margin-top: 12px;
  border: 1px solid rgba(255, 255, 255, 0.14);
  border-radius: 11px;
  background: linear-gradient(135deg, #ffffff 0%, #eef2ff 100%);
  color: #111827;
  font-size: 12px;
  font-weight: 700;
  padding: 11px 12px;
  cursor: pointer;
  transition: transform 120ms ease, box-shadow 120ms ease;
  box-shadow: 0 8px 18px rgba(255, 255, 255, 0.08);
}

.auth-button:hover {
  transform: translateY(-1px);
  box-shadow: 0 12px 22px rgba(255, 255, 255, 0.12);
}

.auth-button:disabled {
  opacity: 0.7;
  cursor: wait;
  transform: none;
}

.auth-google {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.auth-note {
  margin-top: 9px;
  color: #6b7280;
  font-size: 10px;
  line-height: 1.45;
}

.auth-status {
  margin-top: 10px;
  padding: 9px 10px;
  border-radius: 10px;
  font-size: 10.5px;
  line-height: 1.45;
}

.auth-status.info {
  background: rgba(96, 165, 250, 0.08);
  border: 1px solid rgba(96, 165, 250, 0.18);
  color: #bfdbfe;
}

.auth-status.error {
  background: rgba(239, 68, 68, 0.08);
  border: 1px solid rgba(239, 68, 68, 0.18);
  color: #fecaca;
}

.auth-user {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 12px;
  padding: 10px;
  border-radius: 12px;
  background: rgba(109, 40, 217, 0.14);
  border: 1px solid rgba(109, 40, 217, 0.22);
}

.auth-avatar {
  width: 38px;
  height: 38px;
  border-radius: 50%;
  object-fit: cover;
  background: linear-gradient(135deg, #7c3aed, #2563eb);
  flex-shrink: 0;
}

.auth-avatar-fallback {
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 13px;
  font-weight: 700;
  color: #f9fafb;
}

.auth-user-name {
  color: #f9fafb;
  font-size: 12px;
  font-weight: 700;
}

.auth-user-email {
  color: #c4b5fd;
  font-size: 10.5px;
  word-break: break-word;
}

.auth-signout {
  width: 100%;
  margin-top: 10px;
  border: 1px solid rgba(255, 255, 255, 0.14);
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.04);
  color: #e5e7eb;
  font-size: 11px;
  font-weight: 600;
  padding: 9px 12px;
  cursor: pointer;
}
"""


_FIREBASE_AUTH_JS = """
let firebaseModulesPromise = null;

function getModules() {
  if (!firebaseModulesPromise) {
    firebaseModulesPromise = Promise.all([
      import("https://www.gstatic.com/firebasejs/10.12.5/firebase-app.js"),
      import("https://www.gstatic.com/firebasejs/10.12.5/firebase-auth.js"),
    ]).then(([appMod, authMod]) => ({ appMod, authMod }));
  }
  return firebaseModulesPromise;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function initialOf(name) {
  const safeName = String(name || "").trim();
  return safeName ? escapeHtml(safeName[0].toUpperCase()) : "G";
}

async function getAuthInstance(config) {
  const { appMod, authMod } = await getModules();
  const app = appMod.getApps().length ? appMod.getApps()[0] : appMod.initializeApp(config);
  return {
    auth: authMod.getAuth(app),
    GoogleAuthProvider: authMod.GoogleAuthProvider,
    getRedirectResult: authMod.getRedirectResult,
    signInWithRedirect: authMod.signInWithRedirect,
    signOut: authMod.signOut,
  };
}

function setBusy(root, busyLabel) {
  const btn = root.querySelector("[data-auth-signin]");
  const signOutBtn = root.querySelector("[data-auth-signout]");
  if (btn) {
    btn.disabled = true;
    btn.textContent = busyLabel;
  }
  if (signOutBtn) {
    signOutBtn.disabled = true;
    signOutBtn.textContent = "Signing out...";
  }
}

function setAuthEvent(setStateValue, payload) {
  setStateValue("auth_event", {
    ...payload,
    event_id: String(Date.now()),
  });
}

function currentOrigin() {
  try {
    return window.location.origin || "unknown-origin";
  } catch (error) {
    return "unknown-origin";
  }
}

function topOrigin() {
  try {
    return window.top && window.top.location ? window.top.location.origin : "unavailable";
  } catch (error) {
    return "cross-origin";
  }
}

function decorateAuthError(error) {
  const message = error?.message || "Google sign-in failed.";
  return `${message} (component=${currentOrigin()}, top=${topOrigin()})`;
}

async function syncRedirectResult(config, setStateValue) {
  try {
    const { auth, getRedirectResult } = await getAuthInstance(config);
    const result = await getRedirectResult(auth);
    if (!result?.user) {
      return;
    }
    const signedInUser = result.user;
    setAuthEvent(setStateValue, {
      action: "login",
      user: {
        uid: signedInUser.uid || "",
        display_name: signedInUser.displayName || "",
        email: signedInUser.email || "",
        photo_url: signedInUser.photoURL || "",
      },
      error: "",
    });
  } catch (error) {
    setAuthEvent(setStateValue, {
      action: "error",
      user: null,
      error: decorateAuthError(error),
    });
  }
}

export default function(component) {
  const { parentElement, data, setStateValue } = component;
  const root = parentElement.querySelector("#firebase-auth-root");
  const config = data?.config ?? {};
  const enabled = Boolean(data?.enabled);
  const user = data?.user ?? null;
  const lastError = data?.error ?? "";

  function renderDisabled() {
    root.innerHTML = `
      <div class="auth-card">
        <div class="auth-eyebrow">Account</div>
        <div class="auth-title">Google sign-in</div>
        <div class="auth-copy">Guest access is active. Add your Firebase web configuration to enable Gmail sign-in.</div>
        <div class="auth-status info">Waiting for Firebase configuration.</div>
      </div>
    `;
  }

  function renderLoggedOut() {
    root.innerHTML = `
      <div class="auth-card">
        <div class="auth-eyebrow">Account</div>
        <div class="auth-title">Login is optional</div>
        <div class="auth-copy">Use ALM as a guest, or sign in with Google for a personalized session.</div>
        <button class="auth-button" data-auth-signin>
          <span class="auth-google">
            <span>G</span>
            <span>Sign in with Google</span>
          </span>
        </button>
        <div class="auth-note">Google sign-in will open so the user can choose or enter their Gmail account.</div>
        ${lastError ? `<div class="auth-status error">${escapeHtml(lastError)}</div>` : ""}
      </div>
    `;

    const btn = root.querySelector("[data-auth-signin]");
    if (!btn) {
      return;
    }

    btn.onclick = async () => {
      try {
        setBusy(root, "Opening Google sign-in...");
        const { auth, GoogleAuthProvider, signInWithRedirect } = await getAuthInstance(config);
        const provider = new GoogleAuthProvider();
        provider.setCustomParameters({ prompt: "select_account" });
        await signInWithRedirect(auth, provider);
      } catch (error) {
        setAuthEvent(setStateValue, {
          action: "error",
          user: null,
          error: decorateAuthError(error),
        });
      }
    };
  }

  function renderLoggedIn() {
    const safeName = user?.display_name || "Google user";
    const safeEmail = user?.email || "";
    const safePhoto = user?.photo_url || "";

    root.innerHTML = `
      <div class="auth-card">
        <div class="auth-eyebrow">Account</div>
        <div class="auth-title">Signed in with Google</div>
        <div class="auth-copy">You can keep using ALM normally, and sign out any time.</div>
        <div class="auth-user">
          ${
            safePhoto
              ? `<img class="auth-avatar" src="${escapeHtml(safePhoto)}" alt="Profile" />`
              : `<div class="auth-avatar auth-avatar-fallback">${initialOf(safeName)}</div>`
          }
          <div>
            <div class="auth-user-name">${escapeHtml(safeName)}</div>
            <div class="auth-user-email">${escapeHtml(safeEmail)}</div>
          </div>
        </div>
        <button class="auth-signout" data-auth-signout>Sign out</button>
      </div>
    `;

    const signOutBtn = root.querySelector("[data-auth-signout]");
    if (!signOutBtn) {
      return;
    }

    signOutBtn.onclick = async () => {
      try {
        setBusy(root, "Signing out...");
        const { auth, signOut } = await getAuthInstance(config);
        await signOut(auth);
        setAuthEvent(setStateValue, {
          action: "logout",
          user: null,
          error: "",
        });
      } catch (error) {
        setAuthEvent(setStateValue, {
          action: "error",
          user,
          error: `${error?.message || "Sign-out failed."} (component=${currentOrigin()}, top=${topOrigin()})`,
        });
      }
    };
  }

  if (!enabled) {
    renderDisabled();
    return;
  }

  syncRedirectResult(config, setStateValue);

  if (user?.email) {
    renderLoggedIn();
    return;
  }

  renderLoggedOut();
}
"""


firebase_auth_component = st.components.v2.component(
    "firebase_google_auth",
    html=_FIREBASE_AUTH_HTML,
    css=_FIREBASE_AUTH_CSS,
    js=_FIREBASE_AUTH_JS,
)


def render_firebase_auth(
    config: dict[str, str],
    user: dict[str, str] | None,
    error_message: str = "",
    key: str = "firebase_google_auth",
):
    return firebase_auth_component(
        key=key,
        data={
            "config": config,
            "enabled": firebase_auth_ready(config),
            "user": user,
            "error": error_message,
        },
        default={"auth_event": None},
        on_auth_event_change=lambda: None,
        width="stretch",
        height="content",
    )


def firebase_env_help_text() -> str:
    lines = [
        f"{env_name}=..."
        for env_name in FIREBASE_ENV_MAP.values()
    ]
    return "\\n".join(lines)
