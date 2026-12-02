import streamlit as st

# One typeface for the whole product.
FONT = "Sora"
CSS = r"""
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@300;400;500;600;700;800&display=swap');
:root{--bg:#0C0907;--bg2:#15100C;--panel:#1B140F;--panel2:#261B13;--line:rgba(217,119,6,.24);--line2:rgba(247,238,228,.10);
--copper:#B45309;--deep:#92400E;--brown:#78350F;--amber:#D97706;--text:#F7EEE4;--muted:#CDBBA8;--ok:#5B9A6F;--bad:#C2410C}
html,body,.stApp,.stApp *:not(svg):not(path):not([data-testid="stIconMaterial"]){font-family:'Sora',sans-serif!important}
.stApp{background:radial-gradient(ellipse at 12% 18%,rgba(180,83,9,.30),transparent 38%),radial-gradient(ellipse at 92% 90%,rgba(120,53,15,.35),transparent 40%),linear-gradient(160deg,#0C0907,#120D09 60%,#0C0907);color:var(--text)}
.block-container{max-width:1380px;padding:1rem 3.5vw 4rem}
[data-testid="stHeader"]{background:transparent}[data-testid="stSidebar"]{display:none}
h1,h2,h3,h4{color:var(--text)!important;letter-spacing:-.03em;font-weight:700!important}
p,li,label,.stMarkdown,[data-testid="stWidgetLabel"] p{color:var(--text)}
.stCaption,small,[data-testid="stCaptionContainer"]{color:var(--muted)!important}
hr{border-color:var(--line2)!important}
/* ---------- buttons: white text on copper, always readable ---------- */
.stButton>button,.stFormSubmitButton>button{background:linear-gradient(110deg,var(--copper),var(--deep))!important;border:1px solid rgba(217,119,6,.65)!important;border-radius:999px!important;min-height:2.8rem;padding:.4rem 1.4rem;color:#fff!important;font-weight:700;transition:filter .12s}
.stButton>button *,.stFormSubmitButton>button *{color:#fff!important;font-weight:700!important}
.stButton>button:hover,.stFormSubmitButton>button:hover{filter:brightness(1.15);border-color:var(--amber)!important}
.stButton>button:active{filter:brightness(.92)}
.stButton>button:focus-visible,.stFormSubmitButton>button:focus-visible{outline:2px solid var(--amber);outline-offset:2px}
/* ---------- top navigation (light and instant) ---------- */
.st-key-topnav{padding:.35rem 0 .9rem;border-bottom:1px solid var(--line2);margin-bottom:1.4rem}
.st-key-topnav button{min-height:2.4rem;background:transparent!important;border:1px solid transparent!important;box-shadow:none}
.st-key-topnav button *{color:var(--muted)!important;font-weight:600!important;font-size:.92rem}
.st-key-topnav button:hover{background:rgba(217,119,6,.12)!important;filter:none}
.st-key-topnav button:hover *{color:var(--text)!important}
.st-key-topnav button[kind="primary"],.st-key-topnav button[data-testid="stBaseButton-primary"]{background:rgba(217,119,6,.16)!important;border-color:var(--line)!important}
.st-key-topnav button[kind="primary"] *,.st-key-topnav button[data-testid="stBaseButton-primary"] *{color:#FFD9A8!important}
.st-key-topnav .st-key-nav_login button,.st-key-topnav .st-key-nav_logout button{background:linear-gradient(110deg,var(--copper),var(--deep))!important;border-color:rgba(217,119,6,.65)!important}
.st-key-topnav .st-key-nav_login button *,.st-key-topnav .st-key-nav_logout button *{color:#fff!important}
/* ---------- inputs ---------- */
/* one border on the OUTER wrapper only; the inner element is transparent (no double edges) */
.stTextInput [data-baseweb="input"],.stTextArea [data-baseweb="textarea"],.stSelectbox [data-baseweb="select"]>div,.stMultiSelect [data-baseweb="select"]>div{background:rgba(255,255,255,.06)!important;border:1px solid rgba(247,238,228,.18)!important;border-radius:14px!important;overflow:hidden;box-shadow:none!important}
.stTextInput [data-baseweb="base-input"],.stTextArea [data-baseweb="base-input"]{background:transparent!important;border:none!important;border-radius:0!important}
.stTextInput input,.stTextArea textarea{background:transparent!important;color:var(--text)!important;border:none!important;border-radius:0!important;box-shadow:none!important;outline:none!important;padding-left:1rem!important}
.stTextInput [data-baseweb="input"]:focus-within,.stTextArea [data-baseweb="textarea"]:focus-within,.stSelectbox [data-baseweb="select"]:focus-within>div{border-color:var(--amber)!important;box-shadow:0 0 0 2px rgba(217,119,6,.25)!important}
[data-testid="stForm"]{border:none!important;padding:0!important;background:transparent!important}
.stTextInput input::placeholder,.stTextArea textarea::placeholder{color:#B9A793!important;opacity:1!important}
[data-baseweb="popover"] *,[role="listbox"],[role="option"]{background:#21170F!important;color:var(--text)!important}
[role="option"]:hover,[aria-selected="true"]{background:#3A2412!important}
/* ---------- tabs as a pill switcher ---------- */
[data-baseweb="tab-list"]{gap:.4rem;background:rgba(255,255,255,.04);border:1px solid var(--line2);border-radius:999px;padding:.3rem;width:max-content;max-width:100%}
[data-baseweb="tab-highlight"],[data-baseweb="tab-border"]{display:none!important}
button[data-baseweb="tab"]{border-radius:999px!important;padding:.55rem 1.2rem!important;background:transparent!important;color:var(--muted)!important;font-weight:600}
button[data-baseweb="tab"][aria-selected="true"]{background:linear-gradient(110deg,var(--copper),var(--deep))!important;color:#fff!important}
button[data-baseweb="tab"] p{color:inherit!important;font-weight:600}
[data-baseweb="tab-panel"]{padding-top:1.4rem!important}
/* ---------- panels / cards ---------- */
.st-key-newreq,.st-key-authcard,.st-key-finder,.st-key-detail,.st-key-aireview{background:linear-gradient(150deg,rgba(38,27,19,.92),rgba(21,16,12,.94));border:1px solid var(--line);border-radius:26px;padding:1.5rem 1.6rem}
[class*="st-key-chart_"]{background:linear-gradient(150deg,rgba(38,27,19,.85),rgba(21,16,12,.9));border:1px solid var(--line2);border-radius:22px;padding:1.1rem 1.2rem .6rem}
.chart-h{font-weight:700;font-size:1rem;margin:0}.chart-s{color:var(--muted);font-size:.8rem;margin:.15rem 0 .4rem}
[data-testid="stMetric"]{background:linear-gradient(150deg,rgba(38,27,19,.9),rgba(21,16,12,.95));border:1px solid var(--line2);border-radius:20px;padding:16px 18px}
[data-testid="stMetricLabel"] *{color:var(--muted)!important;font-size:.82rem}
[data-testid="stMetricValue"]{color:#FBBF77!important;font-weight:700}
.stat{padding:1.1rem 1.3rem;border-radius:20px;border:1px solid var(--line2);background:linear-gradient(150deg,rgba(38,27,19,.9),rgba(21,16,12,.95));position:relative;overflow:hidden}
.stat:after{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:var(--c,var(--amber))}
.stat b{display:block;font-size:1.8rem;font-weight:700;line-height:1.1;color:#FFE7C7}.stat span{color:var(--muted);font-size:.82rem}
/* ---------- logo, greeting ---------- */
.siq-brand{display:flex;align-items:center;gap:.65rem;font-weight:800;font-size:1.25rem;letter-spacing:-.04em;color:var(--text)}
.siq-brand i{font-style:normal;color:var(--amber)}.siq-brand svg{width:40px;height:40px;flex:none}
.greet{margin:.2rem 0 1.6rem}.greet .k{color:var(--amber);font-weight:700;font-size:.8rem;letter-spacing:.06em}
.greet h1{font-size:clamp(1.8rem,3.2vw,2.8rem);line-height:1.1;margin:.35rem 0 .5rem}.greet p{color:var(--muted);max-width:640px;margin:0}
/* ---------- landing ---------- */
.hero{display:grid;grid-template-columns:1.05fr 1fr;gap:2rem;align-items:center;min-height:520px}
.hero-copy h1{font-size:clamp(2.6rem,5.4vw,5rem);line-height:1.02;margin:0 0 1.2rem;font-weight:700!important}
.hero-copy p{color:var(--muted);font-size:1.05rem;line-height:1.8;max-width:560px}
.robot-stage{position:relative;border:1px solid var(--line);border-radius:36px;min-height:470px;background:radial-gradient(circle at 30% 30%,rgba(217,119,6,.28),transparent 55%),rgba(255,255,255,.03);display:grid;place-items:center;overflow:hidden}
.robot-stage{padding:1.2rem 1rem 6.2rem}.robot-stage svg.robot{width:min(60%,290px);animation:bob 4.5s ease-in-out infinite}
.spark{position:absolute;color:#FFD9A8;animation:twinkle 3s ease-in-out infinite}.spark.a{top:14%;right:16%}.spark.b{bottom:18%;left:12%;animation-delay:1.2s;font-size:.8rem}
.glass-tag{position:absolute;left:5%;right:5%;bottom:5%;padding:.9rem 1.2rem;border:1px solid var(--line);border-radius:20px;background:rgba(12,9,7,.9);font-size:.85rem;color:var(--muted)}
.glass-tag b{color:var(--text);display:block;font-size:.95rem}
.features{display:grid;grid-template-columns:repeat(3,1fr);gap:1.2rem;margin-top:2rem}
.fcard{border:1px solid var(--line);border-radius:24px;padding:1.5rem;background:linear-gradient(150deg,rgba(38,27,19,.9),rgba(21,16,12,.95));animation:rise .7s both}
.fcard:nth-child(2){animation-delay:.12s}.fcard:nth-child(3){animation-delay:.24s}
.fcard .k{color:var(--amber);font-weight:700;font-size:.78rem;letter-spacing:.08em}.fcard h3{font-size:1.2rem;margin:.9rem 0 .5rem}.fcard p{color:var(--muted);font-size:.92rem;line-height:1.65;margin:0}
.viz{height:92px;border-radius:16px;background:rgba(255,255,255,.04);position:relative;overflow:hidden;display:flex;align-items:center;gap:7px;padding:0 16px}
.viz.scan i{height:7px;border-radius:4px;background:rgba(247,238,228,.28);display:block}
.viz.scan{flex-direction:column;align-items:flex-start;justify-content:center;gap:9px}.viz.scan i:nth-child(1){width:80%}.viz.scan i:nth-child(2){width:62%}.viz.scan i:nth-child(3){width:72%}
.viz.scan:after{content:"";position:absolute;top:0;bottom:0;width:36px;background:linear-gradient(90deg,transparent,rgba(217,119,6,.65),transparent);animation:sweep 2.6s ease-in-out infinite}
.viz.bars{align-items:flex-end;padding-bottom:14px}.viz.bars i{width:14%;border-radius:6px 6px 0 0;background:linear-gradient(var(--amber),var(--brown));display:block;animation:grow 2.4s ease-in-out infinite;transform-origin:bottom}
.viz.bars i:nth-child(1){height:30%}.viz.bars i:nth-child(2){height:55%;animation-delay:.25s}.viz.bars i:nth-child(3){height:80%;animation-delay:.5s}.viz.bars i:nth-child(4){height:45%;animation-delay:.75s}.viz.bars i:nth-child(5){height:65%;animation-delay:1s}
.viz.chat{justify-content:flex-start}.viz.chat .b{padding:.5rem .9rem;border-radius:16px 16px 16px 4px;background:rgba(217,119,6,.22);display:flex;gap:5px;animation:rise .8s both}
.viz.chat .b i{width:7px;height:7px;border-radius:50%;background:#FFD9A8;animation:dot 1.2s infinite}.viz.chat .b i:nth-child(2){animation-delay:.2s}.viz.chat .b i:nth-child(3){animation-delay:.4s}
.viz.chat .face{margin-left:auto;font-size:1.6rem}
.tagline{margin-top:2.2rem;font-size:clamp(1.3rem,2.2vw,1.9rem);font-weight:600;letter-spacing:-.03em}
/* ---------- auth (split layout) ---------- */
.auth-left{padding:3.2rem 0 0}.auth-left h1{font-size:clamp(2.6rem,5vw,4.6rem);line-height:1.02;margin:1.6rem 0 1rem}
.auth-left .sub{font-size:1.15rem;font-weight:600;color:var(--text)}.auth-left .rule{width:96px;height:3px;background:var(--amber);border-radius:2px;margin:2rem 0 1.4rem}
.auth-left p.lead{color:var(--muted);max-width:430px;line-height:1.75}
.st-key-authcard{border-radius:40px;padding:2.2rem 2.4rem 2.4rem;background:rgba(52,38,28,.92);box-shadow:0 30px 80px rgba(0,0,0,.45)}
.st-key-authcard h2{text-align:center;font-size:2.4rem;margin:0 0 1rem}
.st-key-authcard [data-testid="stWidgetLabel"] p{font-weight:700;font-size:.8rem;letter-spacing:.05em;text-transform:uppercase;color:#F3E3CF}
.st-key-authcard [data-baseweb="input"]{border-radius:999px!important;background:rgba(255,255,255,.14)!important}.st-key-authcard input{padding:.85rem 1.3rem!important}
.st-key-authcard .stFormSubmitButton{display:flex;justify-content:center}.st-key-authcard .stFormSubmitButton button{min-width:190px;margin-top:.6rem}
.st-key-authswitch button{background:transparent!important;border:none!important;padding:0!important;min-height:0;justify-content:flex-start;text-decoration:underline;text-underline-offset:5px}
.st-key-authswitch button *{font-size:1.1rem;color:var(--text)!important}
/* ---------- tickets ---------- */
.tk{display:grid;grid-template-columns:auto 1fr auto;gap:1rem;align-items:center;padding:1rem 1.2rem;border:1px solid var(--line2);border-radius:20px;background:linear-gradient(150deg,rgba(38,27,19,.85),rgba(21,16,12,.9));margin-bottom:.7rem;border-left:4px solid var(--c,var(--amber))}
.tk .no{width:52px;height:52px;border-radius:16px;display:grid;place-items:center;background:rgba(217,119,6,.14);color:#FFD9A8;font-weight:800}
.tk .t{font-weight:700;margin:0 0 .15rem}.tk .d{color:var(--muted);font-size:.85rem;margin:0;max-width:640px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.tk .m{display:flex;gap:.4rem;flex-wrap:wrap;justify-content:flex-end}
.chip{display:inline-block;padding:.28rem .7rem;border-radius:999px;font-size:.74rem;font-weight:700;background:rgba(247,238,228,.08);color:#E9D9C6;border:1px solid var(--line2)}
.chip.s{color:#fff;border-color:transparent;background:var(--c)}.chip.dim{color:#B9A793;font-weight:500}
.tl{border-left:2px solid var(--line);margin:.4rem 0 0 .6rem;padding-left:1.2rem}.tl .e{position:relative;margin-bottom:1rem}.tl .e:before{content:"";position:absolute;left:-1.62rem;top:.35rem;width:11px;height:11px;border-radius:50%;background:var(--amber);box-shadow:0 0 0 4px rgba(217,119,6,.2)}
.tl .w{color:var(--muted);font-size:.78rem}.tl .n{margin:.15rem 0 0}
.tip{display:flex;gap:.8rem;align-items:flex-start;margin:.55rem 0;color:var(--text);font-size:.92rem}.tip b{flex:none;width:26px;height:26px;border-radius:50%;display:grid;place-items:center;font-size:.8rem}
.tip.y b{background:rgba(91,154,111,.25);color:#9BE0B0}.tip.n b{background:rgba(194,65,12,.28);color:#FFB48A}
.steps{counter-reset:s;margin:0;padding:0;list-style:none}.steps li{position:relative;padding:.1rem 0 1rem 2.6rem;color:var(--text);font-size:.92rem}
.steps li:before{counter-increment:s;content:counter(s);position:absolute;left:0;top:0;width:28px;height:28px;border-radius:50%;background:linear-gradient(110deg,var(--copper),var(--deep));color:#fff;font-weight:700;font-size:.8rem;display:grid;place-items:center}
.steps li:not(:last-child):after{content:"";position:absolute;left:13px;top:30px;bottom:2px;width:2px;background:var(--line)}
.panel-t{font-weight:700;font-size:1.05rem;margin:0 0 .3rem}.panel-s{color:var(--muted);font-size:.88rem;margin:0 0 1rem}
.profile{padding:2rem;border-radius:28px;border:1px solid var(--line);background:linear-gradient(135deg,#2A1B10,#15100C);max-width:560px}
.avatar{width:80px;height:80px;border-radius:50%;display:grid;place-items:center;background:linear-gradient(145deg,var(--amber),var(--deep));color:#fff;font-weight:800;font-size:1.7rem;margin-bottom:1rem}
/* ---------- toast (top-right, readable) ---------- */
.siq-toast{position:fixed;top:76px;right:24px;z-index:999999;width:min(380px,calc(100vw - 32px));display:flex;gap:.8rem;align-items:flex-start;padding:.95rem 1.1rem;border-radius:16px;color:#fff;border-left:6px solid;box-shadow:0 18px 50px rgba(0,0,0,.55);animation:toastIn .35s cubic-bezier(.2,.9,.3,1) both,toastOut .4s ease-in 5s forwards;pointer-events:none}
.siq-toast .ic{flex:none;width:28px;height:28px;border-radius:50%;display:grid;place-items:center;font-weight:800;background:rgba(255,255,255,.22)}
.siq-toast b{display:block;font-size:.95rem;color:#fff}.siq-toast span{font-size:.86rem;color:#FFF3E6;line-height:1.45}
.siq-toast.error{background:#7F1D1D;border-color:#FCA5A5}.siq-toast.success{background:#14532D;border-color:#86EFAC}.siq-toast.info{background:#78350F;border-color:#FBBF24}
@keyframes toastIn{from{opacity:0;transform:translateX(40px)}to{opacity:1;transform:none}}@keyframes toastOut{to{opacity:0;transform:translateX(40px)}}
@keyframes rise{from{opacity:0;transform:translateY(18px)}to{opacity:1;transform:none}}@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-14px)}}
@keyframes twinkle{0%,100%{opacity:.25;transform:scale(.8)}50%{opacity:1;transform:scale(1.15)}}@keyframes sweep{0%{left:-40px}100%{left:100%}}
@keyframes grow{0%,100%{transform:scaleY(.55)}50%{transform:scaleY(1)}}@keyframes dot{0%,100%{opacity:.3;transform:translateY(0)}50%{opacity:1;transform:translateY(-3px)}}
@media(max-width:900px){.hero{grid-template-columns:1fr}.features{grid-template-columns:1fr}.tk{grid-template-columns:auto 1fr}.tk .m{grid-column:1/-1;justify-content:flex-start}}
[data-testid="stBaseButton-pills"]{background:rgba(255,255,255,.06)!important;border:1px solid var(--line2)!important;color:var(--text)!important;border-radius:999px!important}
[data-testid="stBaseButton-pills"] *{color:var(--text)!important}
[data-testid="stBaseButton-pillsActive"]{background:linear-gradient(110deg,var(--copper),var(--deep))!important;border:1px solid var(--amber)!important;border-radius:999px!important}
[data-testid="stBaseButton-pillsActive"] *{color:#fff!important}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
"""

def apply_theme():
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)
