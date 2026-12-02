"""End-to-end checks for the database, auth, services and AI models.
Run with:  python -m pytest -q      (or)      python -m tests.test_project
Uses a throw-away database, never your real supportiq.db.
"""
import os, sys, tempfile, py_compile, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
_TMP = tempfile.mkdtemp()
os.environ["SUPPORTIQ_DB"] = os.path.join(_TMP, "test.db")
os.environ["SUPPORTIQ_SENTIMENT"] = "off"      # tests must not download the HF model

from database.seed import seed
from database.connection import get_connection
from database.users import hash_password, verify_password, create_user
from database.tickets import get_ticket, get_all_tickets, DEFAULT_STATUS
from database.history import get_ticket_history
from auth.login import login_user
from auth.register import register_customer
from services.customer_service import submit_customer_ticket, DuplicateTicketError
from services import agent_service as agents
from src.ai_service import analyze_ticket, TYPES, PRIORITIES

seed()
CUSTOMER = login_user("customer@test.com", "123456")
AGENT = login_user("agent@test.com", "123456")
MANAGER = login_user("manager@test.com", "123456")
BODY = "I was charged twice for my order and nobody answers my emails. Please fix this today."


# ---------------------------------------------------------------- database
def test_schema_seed_and_indexes():
    conn = get_connection()
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    idx = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='index'")}
    n_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    n_deps = conn.execute("SELECT COUNT(*) FROM departments").fetchone()[0]
    conn.close()
    assert {"users", "departments", "tickets", "predictions", "ticket_history"} <= tables
    assert {"idx_history_ticket_pred", "idx_tickets_user"} <= idx
    assert n_users >= 3 and n_deps >= 5

def test_seed_is_idempotent():
    seed(); seed()
    conn = get_connection()
    n = conn.execute("SELECT COUNT(*) FROM users WHERE email='agent@test.com'").fetchone()[0]
    conn.close()
    assert n == 1


# ---------------------------------------------------------------- auth
def test_login_ok_and_wrong_password():
    assert CUSTOMER and CUSTOMER["role"] == "customer" and "password_hash" not in CUSTOMER
    assert login_user("customer@test.com", "wrong") is None
    assert login_user("nobody@test.com", "123456") is None

def test_password_hash_is_salted():
    a, b = hash_password("secret1"), hash_password("secret1")
    assert a != b and verify_password("secret1", a) and not verify_password("secret2", a)

def test_register_always_creates_customer():
    ok, _ = register_customer("New Person", "new@test.com", "abcdef")
    assert ok and login_user("new@test.com", "abcdef")["role"] == "customer"
    assert register_customer("Dup", "new@test.com", "abcdef")[0] is False
    assert register_customer("X", "bad-email", "abcdef")[0] is False
    assert register_customer("X", "x@test.com", "123")[0] is False


# ---------------------------------------------------------------- AI models
def test_model_files_exist():
    for f in ("models/priority_model.pkl", "models/ticket_type/ticket_type_model.pkl", "models/priority_model_meta.json"):
        assert (ROOT / f).exists(), f"missing {f}"

def test_ai_predicts_valid_labels():
    r = analyze_ticket("Payment deducted twice", BODY)
    assert r and r["ticket_type"] in TYPES and r["predicted_priority"] in PRIORITIES
    assert r["sentiment"] is None            # sentiment is off in tests (never faked)

def test_confidence_is_a_real_calibrated_value():
    r = analyze_ticket("Payment deducted twice", BODY)
    assert r["confidence"] is not None and 0.3 < r["confidence"] <= 1.0
    low = analyze_ticket("hello", "ok")["confidence"]
    assert low is not None and low <= 1.0

def test_no_sentiment_engine_means_empty_never_faked():
    import src.ai_service as ai
    saved = (dict(ai._state), os.environ.get("SUPPORTIQ_SENTIMENT"), sys.modules.get("vaderSentiment"), sys.modules.get("transformers"))
    try:
        sys.modules["vaderSentiment"] = None; sys.modules["transformers"] = None      # make both imports fail
        os.environ["SUPPORTIQ_SENTIMENT"] = "on"
        ai._state.update(roberta=None, roberta_failed=False, vader=None, vader_failed=False)
        r = analyze_ticket("Refund", BODY)
        assert r["sentiment"] is None and r["model_version"].endswith("none") and r["confidence"] is not None
    finally:
        ai._state.clear(); ai._state.update(saved[0]); os.environ["SUPPORTIQ_SENTIMENT"] = saved[1]
        for k, v in (("vaderSentiment", saved[2]), ("transformers", saved[3])):
            sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v)

def test_confidence_is_reported():
    r = analyze_ticket("Payment deducted twice", BODY)
    assert r["confidence"] is not None and 0 < r["confidence"] <= 1

def test_sentiment_engine_mapping_and_fallback():
    """VADER is faked here so the test needs no extra install: checks labels, confidence and the staged fallback."""
    import types
    import src.ai_service as ai
    scores = {"great": 0.8, "awful": -0.7, "table": 0.0}
    class Fake:
        def polarity_scores(self, t): return {"compound": next((v for k, v in scores.items() if k in t), 0.0)}
    mod = types.ModuleType("vaderSentiment.vaderSentiment"); mod.SentimentIntensityAnalyzer = Fake
    pkg = types.ModuleType("vaderSentiment"); pkg.vaderSentiment = mod
    saved = (dict(ai._state), os.environ.get("SUPPORTIQ_SENTIMENT"), sys.modules.get("vaderSentiment"), sys.modules.get("vaderSentiment.vaderSentiment"))
    try:
        sys.modules["vaderSentiment"], sys.modules["vaderSentiment.vaderSentiment"] = pkg, mod
        os.environ["SUPPORTIQ_SENTIMENT"] = "on"
        ai._state.update(roberta_failed=True, vader=None, vader_failed=False)     # skip RoBERTa -> fall back to VADER
        assert ai._sentiment("great service") == ("Positive", 0.8, "vader")
        assert ai._sentiment("awful service")[0] == "Negative"
        assert ai._sentiment("a table")[0] == "Neutral"
        os.environ["SUPPORTIQ_SENTIMENT"] = "off"
        assert ai._sentiment("great service") == (None, None, None)
    finally:
        ai._state.clear(); ai._state.update(saved[0])
        os.environ["SUPPORTIQ_SENTIMENT"] = saved[1]
        for k, v in (("vaderSentiment", saved[2]), ("vaderSentiment.vaderSentiment", saved[3])):
            sys.modules.pop(k, None) if v is None else sys.modules.__setitem__(k, v)


# ---------------------------------------------------------------- services
def test_new_ticket_is_pending_and_analysed():
    tid = submit_customer_ticket(CUSTOMER["user_id"], "Payment deducted twice", BODY, "Web")
    t = get_ticket(tid)
    assert DEFAULT_STATUS == "Pending" and t["status"] == "Pending"
    assert t["ticket_type"] in TYPES and t["predicted_priority"] in PRIORITIES
    assert t["confidence"] is not None          # shown to agents / managers

def test_validation_and_duplicates():
    for subject, desc in (("abc", BODY), ("Valid subject", "too short")):
        try: submit_customer_ticket(CUSTOMER["user_id"], subject, desc, "Web"); assert False
        except ValueError: pass
    try: submit_customer_ticket(CUSTOMER["user_id"], "Payment deducted twice", BODY, "Web"); assert False
    except DuplicateTicketError as e: assert "#" not in str(e)

def test_agent_review_and_status_history():
    tid = submit_customer_ticket(CUSTOMER["user_id"], "Cannot log in to my account", BODY, "Email")
    agents.review_ai(AGENT["user_id"], tid, "Incident", "High", "Negative")
    t = get_ticket(tid)
    assert (t["ticket_type"], t["predicted_priority"], t["sentiment"]) == ("Incident", "High", "Negative")
    agents.update_status(AGENT["user_id"], tid, "In Progress", "looking into it")
    agents.update_status(AGENT["user_id"], tid, "Resolved", "fixed")
    assert get_ticket(tid)["status"] == "Resolved"
    assert [h["new_status"] for h in get_ticket_history(tid) if h["new_status"]][-2:] == ["In Progress", "Resolved"]

def test_roles_are_enforced():
    for fn in (lambda: agents.list_agent_tickets(CUSTOMER["user_id"]), lambda: agents.update_status(MANAGER["user_id"], 1, "Closed")):
        try: fn(); assert False
        except agents.AgentServiceError: pass
    try: agents.update_status(AGENT["user_id"], 1, "Bogus"); assert False
    except agents.AgentServiceError: pass

def test_sql_injection_is_inert():
    ticket = submit_customer_ticket(CUSTOMER["user_id"], "x'); DROP TABLE users;--", BODY + " again", "Web")
    assert get_ticket(ticket) and get_connection().execute("SELECT COUNT(*) FROM users").fetchone()[0] >= 3
    assert login_user("' OR 1=1 --", "x") is None


# ---------------------------------------------------------------- code health
def test_every_python_file_compiles():
    for f in ROOT.rglob("*.py"):
        if ".venv" not in f.parts: py_compile.compile(str(f), doraise=True)

def test_ui_escapes_user_content():
    src = (ROOT / "app" / "ui.py").read_text(encoding="utf-8")
    assert "html.escape" in src and src.count("esc(") > 10


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    failed = 0
    for n, f in tests:
        try: f(); print("PASS", n)
        except Exception as e: failed += 1; print("FAIL", n, "->", repr(e))
    print(f"\n{len(tests) - failed}/{len(tests)} passed"); sys.exit(1 if failed else 0)
