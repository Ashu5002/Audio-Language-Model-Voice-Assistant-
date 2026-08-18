def get_css() -> str:
    return """<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

/* ═══ 1. PREVENT WHITE FLASH & OVERFLOW ═══ */
html, body, [data-testid="stAppViewContainer"], .stApp {
    background-color: #0d0d0e !important;
    overflow: hidden !important;
    height: 100vh !important;
}

/* ═══ 2. THE "PROPER FIT" LAYOUT ═══ */
[data-testid="stMainBlockContainer"] {
    max-width: 100% !important;
    padding: 0 !important;
}

/* Sidebar Column */
[data-testid="column"]:nth-of-type(1) {
    background: #111113 !important;
    flex: 0 0 18% !important;
    min-width: 200px !important;
    border-right: 1px solid #2d2d30 !important;
}

/* Main Chat Column */
[data-testid="column"]:nth-of-type(2) {
    background: #0d0d0e !important;
    flex: 0 0 52% !important;
    overflow-y: auto !important;
    height: 100vh !important;
}

/* Stats/Monitor Column */
[data-testid="column"]:nth-of-type(3) {
    background: #111113 !important;
    flex: 0 0 30% !important;
    border-left: 1px solid #2d2d30 !important;
}

/* ═══ 3. VISIBILITY: FORCE WHITE TEXT ═══ */
/* This stops text from being invisible on dark backgrounds */
p, span, div, label, h1, h2, h3 {
    color: #e0e0e0 !important;
}

/* Fix for the specific white boxes in your sidebar */
div[style*="background:#f5f2ec"], 
div[style*="background:white"],
div[style*="background:#ede9fe"] {
    background: #1e1e22 !important;
    border: 1px solid #333336 !important;
    color: white !important;
}

/* ═══ 4. CHAT BUBBLES ═══ */
.msg-alm, .msg-intro {
    background: #1e1e22 !important;
    border: 1px solid #333336 !important;
    border-radius: 4px 16px 16px 16px !important;
    padding: 15px !important;
    margin-bottom: 20px !important;
    box-shadow: 0 4px 12px rgba(0,0,0,0.5);
}

.msg-user {
    background: #6d28d9 !important;
    color: white !important;
    border-radius: 16px 16px 4px 16px !important;
    padding: 12px 18px !important;
}

.msg-label {
    color: #a78bfa !important;
    font-size: 10px;
    font-weight: 700;
    text-transform: uppercase;
}

/* ═══ 5. UI CLEANUP ═══ */
header, footer, [data-testid="stToolbar"] { visibility: hidden !important; }
* { font-family: 'Inter', sans-serif !important; }

/* Input field visibility */
.stTextArea textarea {
    background: #1a1a1c !important;
    color: white !important;
    border: 1px solid #333336 !important;
}
</style>"""