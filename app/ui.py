"""Shared UI helpers: toast, logo, robot mascot, ticket cards and charts."""
import html, inspect
import streamlit as st
import plotly.graph_objects as go

def esc(v):
    return html.escape(str(v if v is not None else ""))

def stretch(fn):
    """Full-width kwargs that work on old and new Streamlit versions."""
    return {"width": "stretch"} if "width" in inspect.signature(fn).parameters else {"use_container_width": True}

# ------------------------------------------------------------------ toast
_ICON = {"error": "!", "success": "✓", "info": "i"}
def toast_html(kind, title, message=""):
    return f'<div class="siq-toast {kind}"><div class="ic">{_ICON.get(kind,"i")}</div><div><b>{esc(title)}</b><span>{esc(message)}</span></div></div>'

def toast(kind, title, message=""):
    """Show a toast at the top-right of the page (auto-hides after ~5 s)."""
    st.markdown(toast_html(kind, title, message), unsafe_allow_html=True)

def flash(kind, title, message=""):
    """Queue a toast that survives st.rerun(); shown once by show_flash()."""
    st.session_state["_flash"] = (kind, title, message)

def show_flash():
    f = st.session_state.pop("_flash", None)
    if f: toast(*f)

# ------------------------------------------------------------------ brand
LOGO = """<svg viewBox="0 0 48 48" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><defs><linearGradient id="lg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#D97706"/><stop offset="1" stop-color="#78350F"/></linearGradient></defs>
<path d="M9 8h30a4 4 0 0 1 4 4v7a5 5 0 0 0 0 10v7a4 4 0 0 1-4 4H9a4 4 0 0 1-4-4v-7a5 5 0 0 0 0-10v-7a4 4 0 0 1 4-4z" fill="url(#lg)"/>
<path d="M24 14l2.2 6.1L32 22l-5.8 1.9L24 30l-2.2-6.1L16 22l5.8-1.9z" fill="#FFF3E0"/><path d="M13 35h22" stroke="#FFF3E0" stroke-opacity=".55" stroke-width="2" stroke-linecap="round" stroke-dasharray="1 4"/></svg>"""
def brand():
    return f'<div class="siq-brand">{LOGO}<span>Support<i>IQ</i></span></div>'

ROBOT = """<svg class="robot" viewBox="0 0 300 380" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="SupportIQ assistant holding a ticket">
<defs><linearGradient id="rv" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F59E0B"/><stop offset="1" stop-color="#B45309"/></linearGradient>
<linearGradient id="rb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#E3D5C4"/></linearGradient></defs>
<style>.eye{animation:blink 4.5s infinite;transform-origin:center;transform-box:fill-box}@keyframes blink{0%,92%,100%{transform:scaleY(1)}95%{transform:scaleY(.1)}}
.ant{animation:glow 1.8s ease-in-out infinite}@keyframes glow{50%{opacity:.35}}.arm{animation:wave 2.8s ease-in-out infinite;transform-origin:212px 222px}@keyframes wave{50%{transform:rotate(-9deg)}}</style>
<ellipse cx="150" cy="364" rx="70" ry="9" fill="#000" opacity=".35"/>
<line x1="150" y1="28" x2="150" y2="52" stroke="#E3D5C4" stroke-width="5"/><circle class="ant" cx="150" cy="24" r="9" fill="#FBBF24"/>
<rect x="60" y="48" width="180" height="140" rx="62" fill="url(#rb)"/><rect x="78" y="70" width="144" height="96" rx="40" fill="url(#rv)"/>
<ellipse class="eye" cx="120" cy="116" rx="13" ry="16" fill="#1B140F"/><ellipse class="eye" cx="180" cy="116" rx="13" ry="16" fill="#1B140F"/>
<circle cx="124" cy="110" r="4" fill="#fff"/><circle cx="184" cy="110" r="4" fill="#fff"/><path d="M136 144q14 10 28 0" stroke="#1B140F" stroke-width="4" fill="none" stroke-linecap="round"/>
<rect x="42" y="96" width="18" height="44" rx="9" fill="#78350F"/><rect x="240" y="96" width="18" height="44" rx="9" fill="#78350F"/>
<rect x="88" y="196" width="124" height="104" rx="40" fill="url(#rb)"/><rect x="116" y="218" width="68" height="46" rx="16" fill="url(#rv)" opacity=".95"/><path d="M128 242h12l6-10 8 18 6-8h8" stroke="#fff" stroke-width="3.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
<rect x="104" y="296" width="30" height="52" rx="14" fill="#78350F"/><rect x="166" y="296" width="30" height="52" rx="14" fill="#78350F"/><rect x="96" y="338" width="46" height="20" rx="10" fill="#C9B8A6"/><rect x="158" y="338" width="46" height="20" rx="10" fill="#C9B8A6"/>
<rect x="56" y="206" width="30" height="64" rx="15" fill="#B45309" transform="rotate(14 71 206)"/>
<g class="arm"><rect x="210" y="204" width="28" height="60" rx="14" fill="#B45309" transform="rotate(-24 224 210)"/>
<g transform="rotate(-8 262 214)"><path d="M214 160h86a6 6 0 0 1 6 6v12a8 8 0 0 0 0 16v12a6 6 0 0 1-6 6h-86a6 6 0 0 1-6-6v-12a8 8 0 0 0 0-16v-12a6 6 0 0 1 6-6z" fill="#FFF3E0" transform="translate(-6 20)"/>
<text x="254" y="204" font-size="11" font-weight="800" fill="#78350F" text-anchor="middle" font-family="Sora">SUPPORT</text><rect x="214" y="212" width="76" height="5" rx="2.5" fill="#D97706"/><rect x="214" y="224" width="52" height="5" rx="2.5" fill="#B45309" opacity=".5"/></g></g></svg>"""

# ------------------------------------------------------------------ colors
STATUS_COLORS = {"Pending": "#D97706", "Open": "#B45309", "In Progress": "#CA8A04", "Resolved": "#4F8A63", "Closed": "#78716C"}
PRIORITY_COLORS = {"High": "#C2410C", "Medium": "#D97706", "Low": "#8A7F72"}
SENTIMENT_COLORS = {"Negative": "#C2410C", "Neutral": "#8A7F72", "Positive": "#4F8A63"}
TYPE_COLORS = ["#B45309", "#D97706", "#92400E", "#E8B04B", "#78350F", "#A8A29E"]

# ------------------------------------------------------------------ tickets
def chips(t, show_sentiment=True):
    st_ = t.get("status") or "Pending"
    out = [f'<span class="chip s" style="--c:{STATUS_COLORS.get(st_, "#D97706")}">{esc(st_)}</span>']
    for key in ("predicted_priority", "ticket_type") + (("sentiment",) if show_sentiment else ()):
        if t.get(key): out.append(f'<span class="chip">{esc(t[key])}</span>')
    if show_sentiment and t.get("confidence") is not None:      # staff-only signal, like sentiment
        out.append(f'<span class="chip dim">{t["confidence"]:.0%} confidence</span>')
    if not t.get("predicted_priority"):
        out.append('<span class="chip dim">Awaiting analysis</span>')
    out.append(f'<span class="chip dim">{esc(t.get("department_name") or "Not routed")}</span>')
    return "".join(out)

def ticket_card(t, show_customer=False, show_sentiment=True):
    c = STATUS_COLORS.get(t.get("status") or "Pending", "#D97706")
    who = f' · {esc(t.get("name",""))}' if show_customer and t.get("name") else ""
    return (f'<div class="tk" style="--c:{c}"><div class="no">{esc(t["ticket_id"])}</div>'
            f'<div><p class="t">{esc(t["subject"])}</p><p class="d">{esc(t["description"])}</p>'
            f'<p class="d" style="margin-top:.2rem">{esc((t.get("created_at") or "")[:16])}{who}</p></div><div class="m">{chips(t, show_sentiment)}</div></div>')

def timeline(history):
    out = []
    for h in history:
        a, b = h.get("old_status") or "Created", h.get("new_status") or "Update"
        out.append(f'<div class="e"><div class="w">{esc(h.get("changed_at"))} · {esc(h.get("changed_by_name",""))}</div>'
                   f'<div><b>{esc(a)}</b> → <b>{esc(b)}</b></div><p class="n">{esc(h.get("note") or "")}</p></div>')
    return f'<div class="tl">{"".join(out)}</div>'

def stat(label, value, color="#D97706"):
    return f'<div class="stat" style="--c:{color}"><b>{esc(value)}</b><span>{esc(label)}</span></div>'

# ------------------------------------------------------------------ charts
_BASE = dict(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Sora", color="#F7EEE4", size=12), margin=dict(l=6, r=6, t=8, b=6))
_CFG = {"displayModeBar": False}

def donut(counts, colors=None, key="d"):
    labels = list(counts); vals = list(counts.values())
    cols = [(colors or {}).get(l, TYPE_COLORS[i % len(TYPE_COLORS)]) for i, l in enumerate(labels)]
    fig = go.Figure(go.Pie(labels=labels, values=vals, hole=.66, sort=False, marker=dict(colors=cols, line=dict(color="#15100C", width=3)),
                           textinfo="value", textfont=dict(color="#fff", size=13), hovertemplate="%{label}: %{value}<extra></extra>"))
    fig.update_layout(**_BASE, height=250, showlegend=True, legend=dict(orientation="h", y=-.05, x=.5, xanchor="center", font=dict(size=11)),
                      annotations=[dict(text=f"<b>{sum(vals)}</b><br><span style='font-size:11px;color:#CDBBA8'>total</span>", showarrow=False, font=dict(size=24))])
    st.plotly_chart(fig, config=_CFG, key=key, **stretch(st.plotly_chart))

def hbars(counts, colors=None, key="b"):
    labels = list(counts); vals = list(counts.values())
    cols = [(colors or {}).get(l, TYPE_COLORS[i % len(TYPE_COLORS)]) for i, l in enumerate(labels)]
    fig = go.Figure(go.Bar(y=labels, x=vals, orientation="h", marker=dict(color=cols, cornerradius=8) if hasattr(go.bar.Marker, "cornerradius") else dict(color=cols),
                           text=vals, textposition="outside", textfont=dict(color="#F7EEE4"), hovertemplate="%{y}: %{x}<extra></extra>"))
    fig.update_layout(**_BASE, height=max(190, 52 * len(labels) + 40), bargap=.45,
                      xaxis=dict(visible=False, range=[0, max(vals) * 1.25 if vals else 1]), yaxis=dict(autorange="reversed", tickfont=dict(size=12), showgrid=False))
    st.plotly_chart(fig, config=_CFG, key=key, **stretch(st.plotly_chart))

def chart_card(key, title, sub, kind, counts, colors=None):
    with st.container(key=f"chart_{key}"):
        st.markdown(f'<p class="chart-h">{esc(title)}</p><p class="chart-s">{esc(sub)}</p>', unsafe_allow_html=True)
        (donut if kind == "donut" else hbars)(counts, colors, key=f"fig_{key}")

def count_by(rows, field, default="Not analyzed", order=None):
    out = {}
    for r in rows:
        k = r.get(field) or default
        out[k] = out.get(k, 0) + 1
    if order:
        out = {k: out[k] for k in order if k in out} | {k: v for k, v in out.items() if k not in order}
    return out

def status_filter(options, key, label="Status"):
    """Chip-style multi filter (falls back to multiselect on older Streamlit)."""
    if not options: return []
    if hasattr(st, "pills"):
        return list(st.pills(label, options, selection_mode="multi", key=key, label_visibility="collapsed") or [])
    return st.multiselect(label, options, key=key)

def more_button(key, total, step=12):
    """Simple pagination: returns how many rows to show (no full-page rerun)."""
    n = st.session_state.get(key, step)
    if total > n:
        st.button(f"Show more ({total - n} left)", key=f"{key}_btn", on_click=lambda: st.session_state.__setitem__(key, n + step))
    return n
