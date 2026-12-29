from flask import Flask, request, session, redirect, render_template_string
import sqlite3
from datetime import datetime
from urllib.parse import urlencode
import io
import base64
import qrcode

app = Flask(__name__)
app.secret_key = "smart_atm_secret_key_2026"

DB_FILE = "smart_atm_web.db"
UPI_ID = "7387915058@ybl"
PAYEE_NAME = "Vaishnavi"

INITIAL_ACCOUNTS = [
    ("1001", "Rajukar Sir", "1234", 10000.0),
    ("1002", "Vaishanvi Mam", "2345", 15000.0),
    ("1003", "Ranjana", "3456", 20000.0),
    ("1004", "Vinita", "4567", 25000.0),
    ("1005", "Rajeshree", "5678", 30000.0),
]

# ==================================================
# DATABASE SETUP
# ==================================================
def get_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS accounts (
            account_no TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            pin TEXT NOT NULL,
            balance REAL NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            account_no TEXT NOT NULL,
            type TEXT NOT NULL,
            amount REAL NOT NULL,
            date TEXT NOT NULL
        )
    """)
    conn.executemany("""
        INSERT OR IGNORE INTO accounts (account_no, name, pin, balance)
        VALUES (?, ?, ?, ?)
    """, INITIAL_ACCOUNTS)
    conn.commit()
    conn.close()

init_db()

# ==================================================
# LANGUAGE TEXT
# ==================================================
TEXT = {
    "English": {
        "welcome": "Welcome to Smart ATM",
        "login_btn": "LOGIN TO ATM",
        "login_nav": "ATM Login",
        "account": "Account Number",
        "pin": "4-Digit PIN",
        "dashboard": "Dashboard",
        "avail_bal": "AVAILABLE BALANCE",
        "deposit": "Deposit Money",
        "withdraw": "Withdraw Money",
        "statement": "Mini Statement",
        "qr": "UPI QR Pay",
        "change_pin": "Change PIN",
        "logout": "Eject Card",
        "recent": "Recent Transactions",
        "no_tx": "No transactions yet.",
        "services": "Banking Services",
    },
    "Hindi": {
        "welcome": "Smart ATM mein aapka swagat hai",
        "login_btn": "LOGIN KAREIN",
        "login_nav": "ATM Login",
        "account": "Account Number",
        "pin": "4-Digit PIN",
        "dashboard": "Dashboard",
        "avail_bal": "UPLABDH BALANCE",
        "deposit": "Paise Jama Karein",
        "withdraw": "Paise Nikaalein",
        "statement": "Mini Statement",
        "qr": "UPI QR Pay",
        "change_pin": "PIN Badlein",
        "logout": "Card Nikaalein",
        "recent": "Haal ke Transactions",
        "no_tx": "Abhi koi transaction nahi hai.",
        "services": "Banking Sewayein",
    },
    "Marathi": {
        "welcome": "Smart ATM madhye aaple swagat aahe",
        "login_btn": "LOGIN KARA",
        "login_nav": "ATM Login",
        "account": "Account Number",
        "pin": "4-Digit PIN",
        "dashboard": "Dashboard",
        "avail_bal": "UPLABDH SHILLAK",
        "deposit": "Paise Jama Kara",
        "withdraw": "Paise Kadha",
        "statement": "Mini Statement",
        "qr": "UPI QR Pay",
        "change_pin": "PIN Badla",
        "logout": "Card Kadha",
        "recent": "Nukteche Transactions",
        "no_tx": "Ajun transaction nahi.",
        "services": "Banking Seva",
    }
}

def get_lang():
    return session.get("lang", "English")

def get_t():
    return TEXT[get_lang()]

# ==================================================
# SHARED HTML TEMPLATE (DARK PURPLE + ALWAYS-ON SIDEBAR)
# ==================================================
BASE_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Smart ATM Bank</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', sans-serif; }
        body {
            background: linear-gradient(135deg, #0d061c 0%, #1c0f38 100%);
            color: #ffffff;
            min-height: 100vh;
            display: flex;
            flex-direction: column;
        }
        .layout {
            display: flex;
            flex: 1;
            min-height: 100vh;
        }
        /* LEFT SIDEBAR (ALWAYS VISIBLE) */
        .sidebar {
            width: 255px;
            background: #160c2b;
            border-right: 2px solid #4c1d95;
            display: flex;
            flex-direction: column;
            padding: 22px 14px;
            flex-shrink: 0;
        }
        .sidebar-brand {
            font-size: 20px;
            font-weight: 800;
            letter-spacing: 1px;
            color: #fff;
            text-decoration: none;
            padding: 6px 12px 20px;
            border-bottom: 1px solid #2b1850;
            margin-bottom: 18px;
        }
        .sidebar-brand span { color: #a78bfa; }
        .user-pill {
            background: #1e1138;
            border: 1px solid #4c1d95;
            border-radius: 12px;
            padding: 12px;
            margin-bottom: 18px;
        }
        .user-pill .name { font-weight: 700; font-size: 14px; color: #fff; }
        .user-pill .acc { font-size: 12px; color: #c4b5fd; margin-top: 2px; }
        .nav-label {
            font-size: 11px;
            font-weight: 700;
            color: #8b5cf6;
            text-transform: uppercase;
            letter-spacing: 1px;
            padding: 4px 12px 8px;
        }
        .nav-link {
            display: flex;
            align-items: center;
            gap: 10px;
            color: #ddd6fe;
            text-decoration: none;
            padding: 11px 14px;
            border-radius: 10px;
            font-size: 14px;
            font-weight: 600;
            margin-bottom: 6px;
            transition: 0.2s;
        }
        .nav-link:hover {
            background: #2b1850;
            color: #fff;
        }
        .nav-link.active {
            background: #7c3aed;
            color: #fff;
            box-shadow: 0 4px 12px rgba(124, 58, 237, 0.35);
        }
        .sidebar-footer {
            margin-top: auto;
            padding-top: 16px;
            border-top: 1px solid #2b1850;
        }
        /* MAIN CONTENT AREA */
        .main-area {
            flex: 1;
            display: flex;
            flex-direction: column;
            min-width: 0;
        }
        .navbar {
            background: #1a0f33;
            border-bottom: 2px solid #7c3aed;
            padding: 14px 28px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .brand { font-size: 19px; font-weight: 700; letter-spacing: 1px; color: #fff; text-decoration: none; }
        .container {
            width: 100%;
            max-width: 900px;
            margin: 28px auto;
            padding: 0 24px;
            flex: 1;
        }
        .card {
            background: #1e1138;
            border: 1px solid #4c1d95;
            border-radius: 16px;
            padding: 26px;
            box-shadow: 0 12px 30px rgba(0, 0, 0, 0.4);
            margin-bottom: 20px;
        }
        .btn {
            background: #7c3aed;
            color: #fff;
            border: none;
            padding: 12px 22px;
            border-radius: 10px;
            font-weight: 600;
            font-size: 14px;
            cursor: pointer;
            text-decoration: none;
            display: inline-block;
            transition: 0.2s;
        }
        .btn:hover { background: #6d28d9; transform: translateY(-1px); }
        .btn-danger { background: #ef4444; }
        .btn-danger:hover { background: #dc2626; }
        .btn-success { background: #10b981; }
        .btn-success:hover { background: #059669; }
        .btn-outline { background: #2b1850; border: 1px solid #7c3aed; }
        .btn-outline:hover { background: #7c3aed; }
        input {
            width: 100%;
            padding: 12px 14px;
            border-radius: 10px;
            border: 1px solid #5b21b6;
            background: #ffffff;
            color: #120924;
            font-size: 16px;
            font-weight: 600;
            margin-top: 6px;
            margin-bottom: 16px;
            outline: none;
        }
        label { font-size: 13px; color: #c4b5fd; font-weight: 600; }
        .alert {
            padding: 12px 16px;
            border-radius: 10px;
            margin-bottom: 18px;
            font-weight: 600;
            font-size: 14px;
        }
        .alert-error { background: rgba(239, 68, 68, 0.2); border: 1px solid #ef4444; color: #fca5a5; }
        .alert-success { background: rgba(16, 185, 129, 0.2); border: 1px solid #10b981; color: #6ee7b7; }
        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 14px;
            margin-top: 14px;
        }
        .action-box {
            background: #2b1850;
            border: 1px solid #6d28d9;
            padding: 20px 14px;
            border-radius: 12px;
            text-align: center;
            color: #fff;
            text-decoration: none;
            font-weight: 600;
            transition: 0.2s;
        }
        .action-box:hover { background: #7c3aed; transform: translateY(-2px); }
        .bal-amount { font-size: 38px; font-weight: 800; color: #fff; margin: 6px 0; }
        .muted { color: #c4b5fd; font-size: 13px; }
        .tx-row {
            display: flex;
            justify-content: space-between;
            padding: 12px 0;
            border-bottom: 1px solid #2b1850;
            align-items: center;
        }
        .tx-dep { color: #34d399; font-weight: 700; }
        .tx-wit { color: #f87171; font-weight: 700; }
        .lang-bar { display: flex; gap: 8px; }
        .lang-pill {
            padding: 6px 12px;
            border-radius: 20px;
            background: #2b1850;
            color: #c4b5fd;
            text-decoration: none;
            font-size: 12px;
            font-weight: 600;
        }
        .lang-pill.active { background: #7c3aed; color: #fff; }
        .atm-card-ui {
            background: linear-gradient(135deg, #4c1d95, #1e1138);
            border: 2px solid #a78bfa;
            border-radius: 16px;
            padding: 22px;
            max-width: 380px;
            margin: 0 auto 24px;
        }
        .chip { width: 44px; height: 32px; background: #fbbf24; border-radius: 6px; margin: 16px 0; }
        footer { text-align: center; padding: 14px; color: #8b5cf6; font-size: 12px; }
    </style>
</head>
<body>
    <div class="layout">
        <aside class="sidebar">
            <a href="/" class="sidebar-brand">◆ SMART <span>ATM</span></a>

            {% if session.get('account_no') %}
                <div class="user-pill">
                    <div class="name">{{ session.get('name') }}</div>
                    <div class="acc">A/C: {{ session.get('account_no') }}</div>
                </div>
                <div class="nav-label">{{ t.services }}</div>
                <a href="/dashboard" class="nav-link {{ 'active' if active_page=='dashboard' else '' }}">🏠 {{ t.dashboard }}</a>
                <a href="/deposit" class="nav-link {{ 'active' if active_page=='deposit' else '' }}">➕ {{ t.deposit }}</a>
                <a href="/withdraw" class="nav-link {{ 'active' if active_page=='withdraw' else '' }}">➖ {{ t.withdraw }}</a>
                <a href="/statement" class="nav-link {{ 'active' if active_page=='statement' else '' }}">🧾 {{ t.statement }}</a>
                <a href="/qr" class="nav-link {{ 'active' if active_page=='qr' else '' }}">📱 {{ t.qr }}</a>
                <a href="/change-pin" class="nav-link {{ 'active' if active_page=='change_pin' else '' }}">🔐 {{ t.change_pin }}</a>
                <div class="sidebar-footer">
                    <a href="/logout" class="btn btn-danger" style="width:100%; text-align:center;">⏏ {{ t.logout }}</a>
                </div>
            {% else %}
                <div class="user-pill">
                    <div class="name">Guest Mode</div>
                    <div class="acc">Please login to continue</div>
                </div>
                <div class="nav-label">Menu</div>
                <a href="/" class="nav-link active">🔑 {{ t.login_nav }}</a>
                <a href="/dashboard" class="nav-link">🏠 {{ t.dashboard }}</a>
                <a href="/deposit" class="nav-link">➕ {{ t.deposit }}</a>
                <a href="/withdraw" class="nav-link">➖ {{ t.withdraw }}</a>
                <a href="/statement" class="nav-link">🧾 {{ t.statement }}</a>
                <a href="/qr" class="nav-link">📱 {{ t.qr }}</a>
                <a href="/change-pin" class="nav-link">🔐 {{ t.change_pin }}</a>
                <div class="sidebar-footer">
                    <div class="muted" style="font-size:11px; text-align:center;">
                        24×7 Smart ATM<br>Secure 3-Attempt Lock
                    </div>
                </div>
            {% endif %}
        </aside>

        <div class="main-area">
            <div class="navbar">
                <span class="brand">{{ page_title }}</span>
                <div class="lang-bar">
                    <a class="lang-pill {{ 'active' if lang=='English' else '' }}" href="/set-lang/English">EN</a>
                    <a class="lang-pill {{ 'active' if lang=='Hindi' else '' }}" href="/set-lang/Hindi">HI</a>
                    <a class="lang-pill {{ 'active' if lang=='Marathi' else '' }}" href="/set-lang/Marathi">MR</a>
                </div>
            </div>
            <div class="container">
                {{ content | safe }}
            </div>
            <footer>Smart Accessible ATM Web Portal • Secure 3-Attempt Lock • English / Hindi / Marathi</footer>
        </div>
    </div>
</body>
</html>
"""

def render_page(content_html, active_page="", page_title="Smart ATM"):
    return render_template_string(
        BASE_HTML,
        content=content_html,
        lang=get_lang(),
        t=get_t(),
        active_page=active_page,
        page_title=page_title
    )

# ==================================================
# ROUTES
# ==================================================
@app.route("/set-lang/<lang>")
def set_lang(lang):
    if lang in TEXT:
        session["lang"] = lang
    return redirect(request.referrer or "/")

@app.route("/", methods=["GET", "POST"])
def login():
    if session.get("account_no"):
        return redirect("/dashboard")

    t = get_t()
    error = ""
    attempts = session.get("attempts", 0)

    if request.method == "POST":
        if attempts >= 3:
            error = "Card blocked after 3 wrong attempts! Please wait or restart."
        else:
            acc = request.form.get("account_no", "").strip()
            pin = request.form.get("pin", "").strip()
            conn = get_db()
            user = conn.execute(
                "SELECT * FROM accounts WHERE account_no = ? AND pin = ?", (acc, pin)
            ).fetchone()
            conn.close()

            if user:
                session["account_no"] = user["account_no"]
                session["name"] = user["name"]
                session["attempts"] = 0
                return redirect("/dashboard")
            else:
                attempts += 1
                session["attempts"] = attempts
                error = f"Invalid Account Number or PIN. Attempts left: {max(0, 3 - attempts)}"

    alert = f'<div class="alert alert-error">{error}</div>' if error else ""
    html = f"""
    <div style="max-width:440px; margin: 10px auto;">
        <div class="atm-card-ui">
            <div style="display:flex; justify-content:space-between; font-weight:700;">
                <span>SMART ATM</span><span style="color:#a78bfa;">24×7</span>
            </div>
            <div class="chip"></div>
            <div style="font-family:monospace; font-size:18px; letter-spacing:3px;">•••• •••• •••• 2026</div>
            <div style="font-size:11px; color:#c4b5fd; margin-top:10px;">SECURE ACCESS • UPI READY</div>
        </div>
        <div class="card">
            <h2 style="margin-bottom:6px;">{t['welcome']}</h2>
            <p class="muted" style="margin-bottom:18px;">Enter your Account Number & 4-Digit PIN</p>
            {alert}
            <form method="POST">
                <label>{t['account']}</label>
                <input type="text" name="account_no" placeholder="e.g. 1001" required>
                <label>{t['pin']}</label>
                <input type="password" name="pin" maxlength="4" placeholder="••••" required>
                <button type="submit" class="btn" style="width:100%; padding:14px;">{t['login_btn']}</button>
            </form>
            <p class="muted" style="margin-top:14px; text-align:center;">Demo: 1001 / 1234 • 1002 / 2345</p>
        </div>
    </div>
    """
    return render_page(html, active_page="login", page_title=t["login_nav"])

@app.route("/dashboard")
def dashboard():
    acc = session.get("account_no")
    if not acc:
        return redirect("/")

    t = get_t()
    conn = get_db()
    user = conn.execute("SELECT * FROM accounts WHERE account_no = ?", (acc,)).fetchone()
    txs = conn.execute(
        "SELECT * FROM transactions WHERE account_no = ? ORDER BY id DESC LIMIT 4", (acc,)
    ).fetchall()
    conn.close()

    tx_html = ""
    if not txs:
        tx_html = f'<p class="muted" style="padding:14px 0;">{t["no_tx"]}</p>'
    else:
        for row in txs:
            is_dep = row["type"].lower() == "deposit"
            cls = "tx-dep" if is_dep else "tx-wit"
            sign = "+" if is_dep else "-"
            tx_html += f"""
            <div class="tx-row">
                <div>
                    <div style="font-weight:600;">{row['type']}</div>
                    <div class="muted" style="font-size:11px;">{row['date']}</div>
                </div>
                <div class="{cls}">{sign} ₹{row['amount']:,.2f}</div>
            </div>
            """

    html = f"""
    <div style="margin-bottom:18px;">
        <h2>Welcome, {user['name']}</h2>
        <p class="muted">Account No: {user['account_no']} • {datetime.now().strftime('%d %b %Y')}</p>
    </div>

    <div class="card" style="background: linear-gradient(135deg, #2e1065, #1e1138); border: 2px solid #7c3aed;">
        <div class="muted" style="letter-spacing:1px; font-weight:700;">{t['avail_bal']}</div>
        <div class="bal-amount">₹ {user['balance']:,.2f}</div>
    </div>

    <h3 style="color:#a78bfa; font-size:14px; text-transform:uppercase; letter-spacing:1px; margin-top:20px;">{t['services']}</h3>
    <div class="grid">
        <a href="/deposit" class="action-box">➕<br><br>{t['deposit']}</a>
        <a href="/withdraw" class="action-box">➖<br><br>{t['withdraw']}</a>
        <a href="/statement" class="action-box">🧾<br><br>{t['statement']}</a>
        <a href="/qr" class="action-box">📱<br><br>{t['qr']}</a>
        <a href="/change-pin" class="action-box">🔐<br><br>{t['change_pin']}</a>
    </div>

    <div class="card" style="margin-top:24px;">
        <h3 style="margin-bottom:10px; color:#c4b5fd;">{t['recent']}</h3>
        {tx_html}
    </div>
    """
    return render_page(html, active_page="dashboard", page_title=t["dashboard"])

@app.route("/deposit", methods=["GET", "POST"])
def deposit():
    acc = session.get("account_no")
    if not acc:
        return redirect("/")
    t = get_t()
    msg_html = ""
    if request.method == "POST":
        try:
            amt = float(request.form.get("amount", 0))
            if amt <= 0:
                raise ValueError
            conn = get_db()
            conn.execute("UPDATE accounts SET balance = balance + ? WHERE account_no = ?", (amt, acc))
            conn.execute(
                "INSERT INTO transactions (account_no, type, amount, date) VALUES (?, ?, ?, ?)",
                (acc, "Deposit", amt, datetime.now().strftime("%d-%m-%Y %H:%M"))
            )
            conn.commit()
            conn.close()
            msg_html = f'<div class="alert alert-success">✅ Successfully deposited ₹{amt:,.2f}!</div>'
        except ValueError:
            msg_html = '<div class="alert alert-error">Enter a valid amount!</div>'

    html = f"""
    <div class="card" style="max-width:460px; margin:20px auto;">
        <h2 style="margin-bottom:16px;">➕ {t['deposit']}</h2>
        {msg_html}
        <form method="POST">
            <label>Enter Amount (₹)</label>
            <input type="number" step="0.01" name="amount" placeholder="e.g. 2000" required>
            <button type="submit" class="btn btn-success" style="width:100%;">CONFIRM DEPOSIT</button>
        </form>
    </div>
    """
    return render_page(html, active_page="deposit", page_title=t["deposit"])

@app.route("/withdraw", methods=["GET", "POST"])
def withdraw():
    acc = session.get("account_no")
    if not acc:
        return redirect("/")
    t = get_t()
    msg_html = ""
    if request.method == "POST":
        try:
            amt = float(request.form.get("amount", 0))
            conn = get_db()
            bal = conn.execute("SELECT balance FROM accounts WHERE account_no = ?", (acc,)).fetchone()["balance"]
            if amt <= 0:
                msg_html = '<div class="alert alert-error">Enter a valid amount!</div>'
            elif amt > 5000:
                msg_html = '<div class="alert alert-error">Maximum withdrawal limit is ₹5,000!</div>'
            elif amt > bal:
                msg_html = '<div class="alert alert-error">Insufficient balance!</div>'
            else:
                conn.execute("UPDATE accounts SET balance = balance - ? WHERE account_no = ?", (amt, acc))
                conn.execute(
                    "INSERT INTO transactions (account_no, type, amount, date) VALUES (?, ?, ?, ?)",
                    (acc, "Withdrawal", amt, datetime.now().strftime("%d-%m-%Y %H:%M"))
                )
                conn.commit()
                msg_html = f'<div class="alert alert-success">✅ Withdrawn ₹{amt:,.2f} successfully!</div>'
            conn.close()
        except ValueError:
            msg_html = '<div class="alert alert-error">Enter a valid amount!</div>'

    html = f"""
    <div class="card" style="max-width:460px; margin:20px auto;">
        <h2 style="margin-bottom:16px;">➖ {t['withdraw']}</h2>
        {msg_html}
        <form method="POST">
            <label>Enter Amount (₹) — Max ₹5,000</label>
            <input type="number" step="0.01" name="amount" placeholder="e.g. 1000" required>
            <button type="submit" class="btn" style="width:100%;">CONFIRM WITHDRAW</button>
        </form>
    </div>
    """
    return render_page(html, active_page="withdraw", page_title=t["withdraw"])

@app.route("/statement")
def statement():
    acc = session.get("account_no")
    if not acc:
        return redirect("/")
    t = get_t()
    conn = get_db()
    txs = conn.execute(
        "SELECT * FROM transactions WHERE account_no = ? ORDER BY id DESC LIMIT 15", (acc,)
    ).fetchall()
    conn.close()

    rows = ""
    if not txs:
        rows = f'<p class="muted">{t["no_tx"]}</p>'
    else:
        for r in txs:
            cls = "tx-dep" if r["type"].lower() == "deposit" else "tx-wit"
            sign = "+" if r["type"].lower() == "deposit" else "-"
            rows += f"""
            <div class="tx-row">
                <div><strong>{r['type']}</strong><div class="muted" style="font-size:11px;">{r['date']}</div></div>
                <div class="{cls}">{sign} ₹{r['amount']:,.2f}</div>
            </div>"""

    html = f"""
    <div class="card">
        <h2 style="margin-bottom:16px;">🧾 {t['statement']}</h2>
        {rows}
    </div>
    """
    return render_page(html, active_page="statement", page_title=t["statement"])

@app.route("/qr", methods=["GET", "POST"])
def qr_page():
    if not session.get("account_no"):
        return redirect("/")
    t = get_t()
    amt = request.form.get("amount", "100")
    try:
        amt_val = float(amt)
        if amt_val <= 0:
            amt_val = 100.0
    except ValueError:
        amt_val = 100.0

    link = "upi://pay?" + urlencode({
        "pa": UPI_ID,
        "pn": PAYEE_NAME,
        "am": f"{amt_val:.2f}",
        "cu": "INR",
        "tn": "Smart ATM Web Payment"
    })
    img = qrcode.make(link)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    qr_b64 = base64.b64encode(buf.getvalue()).decode("utf-8")

    html = f"""
    <div class="card" style="max-width:460px; margin:20px auto; text-align:center;">
        <h2 style="margin-bottom:14px;">📱 {t['qr']}</h2>
        <form method="POST" style="text-align:left;">
            <label>Payment Amount (₹)</label>
            <input type="number" step="0.01" name="amount" value="{amt_val:.2f}" required>
            <button type="submit" class="btn" style="width:100%;">Generate QR Code</button>
        </form>
        <div style="background:#fff; padding:12px; display:inline-block; border-radius:12px; margin:20px 0;">
            <img src="data:image/png;base64,{qr_b64}" width="220" height="220" alt="UPI QR">
        </div>
        <div style="font-size:18px; font-weight:700;">Pay ₹{amt_val:,.2f}</div>
        <div class="muted" style="margin-top:6px;">{UPI_ID}</div>
    </div>
    """
    return render_page(html, active_page="qr", page_title=t["qr"])

@app.route("/change-pin", methods=["GET", "POST"])
def change_pin():
    acc = session.get("account_no")
    if not acc:
        return redirect("/")
    t = get_t()
    msg_html = ""
    if request.method == "POST":
        p1 = request.form.get("new_pin", "").strip()
        p2 = request.form.get("confirm_pin", "").strip()
        if not p1.isdigit() or len(p1) != 4:
            msg_html = '<div class="alert alert-error">PIN must be exactly 4 digits!</div>'
        elif p1 != p2:
            msg_html = '<div class="alert alert-error">PINs do not match!</div>'
        else:
            conn = get_db()
            conn.execute("UPDATE accounts SET pin = ? WHERE account_no = ?", (p1, acc))
            conn.commit()
            conn.close()
            msg_html = '<div class="alert alert-success">✅ PIN changed successfully!</div>'

    html = f"""
    <div class="card" style="max-width:460px; margin:20px auto;">
        <h2 style="margin-bottom:16px;">🔐 {t['change_pin']}</h2>
        {msg_html}
        <form method="POST">
            <label>New 4-Digit PIN</label>
            <input type="password" name="new_pin" maxlength="4" placeholder="••••" required>
            <label>Confirm New PIN</label>
            <input type="password" name="confirm_pin" maxlength="4" placeholder="••••" required>
            <button type="submit" class="btn btn-success" style="width:100%;">UPDATE PIN</button>
        </form>
    </div>
    """
    return render_page(html, active_page="change_pin", page_title=t["change_pin"])

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)
