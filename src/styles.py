"""styles.py — ALM UI — No black box, mobile-responsive, zero gaps"""

def get_css() -> str:
    return """<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Geist+Mono:wght@400;500&display=swap');

:root {
  --bg:#eeeae3; --surface:#f5f2ec; --white:#ffffff;
  --text:#1c1c1c; --text2:#444444; --muted:#888888; --dim:#bbbbbb;
  --bord:rgba(0,0,0,0.09); --bord2:rgba(0,0,0,0.14);
  --acc:#6d28d9; --acc3:#ede9fe;
  --green:#059669; --red:#dc2626; --yellow:#d97706;
}

*,*::before,*::after{box-sizing:border-box;}

/* HIDE ALL STREAMLIT CHROME */
#MainMenu,footer,header,
[data-testid="stToolbar"],
[data-testid="stDecoration"],
[data-testid="stStatusWidget"],
[data-testid="stSidebar"],
[data-testid="collapsedControl"],
.stDeployButton,
section[data-testid="stSidebar"]{display:none!important;}

/* FIX BLACK BOX - force background everywhere */
html,body{background:var(--bg)!important;margin:0!important;padding:0!important;}
[data-testid="stAppViewContainer"]{background:var(--bg)!important;}
[data-testid="stAppViewContainer"]>.main{background:var(--bg)!important;padding:0!important;}
.main,[data-testid="stMainBlockContainer"]{background:var(--bg)!important;padding:0!important;}
.main .block-container{background:var(--bg)!important;padding:0!important;margin:0!important;max-width:100%!important;min-width:100%!important;}

/* KILL ALL GAPS */
[data-testid="stVerticalBlock"]{gap:0!important;padding:0!important;margin:0!important;}
[data-testid="stVerticalBlockBorderWrapper"]{padding:0!important;border:none!important;background:transparent!important;}
[data-testid="stHorizontalBlock"]{gap:0!important;padding:0!important;margin:0!important;}
[data-testid="column"],[data-testid="stColumn"],div[data-testid="column"]{padding:0!important;margin:0!important;}
.element-container{padding:0!important;margin:0!important;}
.stMarkdown{padding:0!important;margin:0!important;}
[data-testid="stMarkdownContainer"]{padding:0!important;}
iframe{border:none!important;display:block!important;margin:0!important;padding:0!important;}

body,[data-testid="stAppViewContainer"],[class*="st-"]{font-family:'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif!important;color:var(--text)!important;}

/* CHAT HEADER */
.chat-col-header{display:flex;align-items:center;justify-content:space-between;padding:8px 16px;border-bottom:1px solid var(--bord);background:rgba(245,242,236,0.95);}
.chat-col-title{font-size:13.5px;font-weight:600;color:var(--text);}
.chat-col-sub{font-size:10px;color:var(--muted);margin-top:1px;}
.together-badge{display:inline-flex;align-items:center;padding:3px 10px;border-radius:99px;background:rgba(109,40,217,0.07);border:1px solid rgba(109,40,217,0.18);font-size:10.5px;font-weight:600;color:var(--acc);white-space:nowrap;}

/* MESSAGES */
.msg-intro{background:var(--white);border:1px solid var(--bord);border-left:3px solid var(--acc);border-radius:0 13px 13px 0;padding:12px 16px;font-size:13.5px;line-height:1.7;color:var(--text2);margin:8px 10% 8px 0;box-shadow:0 2px 8px rgba(0,0,0,0.05);animation:mpop .4s cubic-bezier(0.175,0.885,0.32,1.275);}
.msg-intro strong{color:var(--acc);}
.msg-user-wrap{display:flex;justify-content:flex-end;margin-bottom:8px;}
.msg-user{background:var(--text);color:white;border-radius:15px 15px 3px 15px;padding:10px 14px;font-size:13.5px;line-height:1.62;max-width:78%;box-shadow:0 2px 10px rgba(0,0,0,0.12);animation:mpop .3s cubic-bezier(0.175,0.885,0.32,1.275);}
.msg-alm-wrap{display:flex;align-items:flex-start;gap:7px;margin-bottom:8px;}
.msg-alm-gem{width:25px;height:25px;border-radius:7px;flex-shrink:0;margin-top:2px;background:linear-gradient(135deg,#7c3aed,#2563eb,#059669);display:inline-flex;align-items:center;justify-content:center;font-size:9px;color:white;font-weight:700;}
.msg-alm{background:var(--white);border:1px solid var(--bord);border-radius:3px 15px 15px 15px;padding:10px 14px;font-size:13.5px;line-height:1.62;color:var(--text);max-width:82%;box-shadow:0 2px 6px rgba(0,0,0,0.05);animation:mpop .3s cubic-bezier(0.175,0.885,0.32,1.275);}
.msg-label{font-size:9px;font-weight:700;letter-spacing:0.09em;text-transform:uppercase;margin-bottom:4px;}
.msg-intro .msg-label,.msg-alm .msg-label{color:var(--acc);}
.msg-user .msg-label{color:rgba(255,255,255,0.45);}
.msg-action{text-align:center;font-family:'Geist Mono',monospace;font-size:9.5px;color:var(--dim);margin:0 0 8px;animation:mpop .2s ease;}
.msg-analysis{background:var(--white);border:1px solid rgba(109,40,217,0.15);border-left:3px solid var(--acc);border-radius:0 12px 12px 0;padding:10px 14px;margin:0 10% 8px 0;box-shadow:0 2px 6px rgba(109,40,217,0.05);animation:mpop .25s ease;}
.analysis-title{font-size:8.5px;font-weight:700;letter-spacing:0.1em;text-transform:uppercase;color:var(--acc);margin-bottom:5px;opacity:.75;}
.a-row{display:flex;gap:6px;align-items:baseline;margin-bottom:2px;font-size:12.5px;}
.a-key{color:var(--muted);font-size:11.5px;min-width:88px;}
.a-val{color:var(--text2);}
.a-val.lang{color:var(--acc);font-weight:600;}

/* MUSIC BAR */
.music-bar{display:flex;align-items:center;gap:10px;padding:9px 14px;background:var(--white);border:1px solid var(--bord);border-radius:11px;margin-bottom:8px;box-shadow:0 2px 6px rgba(0,0,0,0.05);animation:mpop .3s ease;}
.eq{display:flex;gap:2px;align-items:flex-end;height:13px;}
.eq span{width:2.5px;border-radius:1px;background:linear-gradient(to top,#6d28d9,#a78bfa);animation:eqb .65s ease-in-out infinite alternate;}
.eq span:nth-child(1){height:3px;animation-delay:0s}.eq span:nth-child(2){height:10px;animation-delay:.11s}.eq span:nth-child(3){height:6px;animation-delay:.22s}.eq span:nth-child(4){height:12px;animation-delay:.06s}.eq span:nth-child(5){height:4px;animation-delay:.17s}
@keyframes eqb{from{transform:scaleY(.25);opacity:.25}to{transform:scaleY(1.2);opacity:1}}
.music-title{font-size:12.5px;font-weight:600;color:var(--text);}
.music-sub{font-family:'Geist Mono',monospace;font-size:8.5px;color:var(--muted);margin-top:1px;}
.input-hint{text-align:center;font-size:10px;color:var(--dim);margin-top:5px;}
@keyframes mpop{from{opacity:0;transform:translateY(7px)scale(0.97)}to{opacity:1;transform:none}}

/* SIDEBAR NAV BUTTONS — look like sidebar items, not generic buttons */
div[data-testid="column"]:first-child .stButton > button {
    font-family: 'Inter', sans-serif !important;
    font-size: 12.5px !important;
    font-weight: 500 !important;
    border-radius: 8px !important;
    background: transparent !important;
    border: none !important;
    color: #777 !important;
    padding: 6px 9px !important;
    text-align: left !important;
    justify-content: flex-start !important;
    box-shadow: none !important;
    margin-bottom: 1px !important;
    transition: all .15s !important;
    width: 100% !important;
}
div[data-testid="column"]:first-child .stButton > button:hover {
    background: rgba(109,40,217,0.06) !important;
    color: #6d28d9 !important;
}
div[data-testid="column"]:first-child .stButton > button[kind="primary"] {
    background: #ede9fe !important;
    color: #6d28d9 !important;
    font-weight: 600 !important;
    border: none !important;
    box-shadow: none !important;
}

/* BUTTONS */
.stButton>button{font-family:'Inter',sans-serif!important;font-size:12.5px!important;font-weight:500!important;border-radius:9px!important;border:1px solid var(--bord2)!important;background:var(--white)!important;color:var(--text2)!important;padding:6px 12px!important;box-shadow:0 1px 3px rgba(0,0,0,0.06)!important;transition:all .18s!important;margin:0!important;}
.stButton>button:hover{background:var(--surface)!important;color:var(--text)!important;transform:translateY(-1px)!important;}
.stButton>button[kind="primary"]{background:var(--text)!important;color:white!important;border-color:var(--text)!important;box-shadow:0 2px 8px rgba(0,0,0,0.18)!important;}
.stButton>button[kind="primary"]:hover{background:#333!important;}

/* INPUTS */
.stTextArea textarea{font-family:'Inter',sans-serif!important;font-size:13.5px!important;background:var(--white)!important;border:1px solid var(--bord2)!important;border-radius:11px!important;color:var(--text)!important;padding:10px 13px!important;resize:none!important;}
.stTextArea textarea:focus{border-color:rgba(109,40,217,0.35)!important;box-shadow:0 0 0 3px rgba(109,40,217,0.06)!important;}
.stTextArea textarea::placeholder{color:var(--dim)!important;}
.stTextArea>div>div{padding:0!important;}.stTextArea label{display:none!important;}
.stTextInput input{font-family:'Inter',sans-serif!important;font-size:13px!important;background:var(--white)!important;border:1px solid var(--bord2)!important;border-radius:11px!important;color:var(--text)!important;padding:9px 13px!important;}
.stTextInput label{font-size:11px!important;color:var(--muted)!important;}
[data-testid="stToggle"] label{font-size:12px!important;color:var(--text2)!important;}
.stAlert{border-radius:10px!important;}

/* MOBILE */
@media(max-width:768px){
  .chat-col-header{flex-direction:column;align-items:flex-start;gap:4px;padding:8px 12px;}
  .together-badge{font-size:9px!important;}
  .msg-user,.msg-alm{font-size:12.5px!important;max-width:92%!important;}
  .msg-intro{margin-right:4%!important;font-size:12.5px!important;}
  .msg-analysis{margin-right:4%!important;}
}
</style>"""