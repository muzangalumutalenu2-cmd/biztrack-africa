
# BizTrack AFRICA v6.1 - FINAL
# Boss + Worker + Stock + Daily Reports + Requests + Challenges + Comments
import sqlite3, os
from flask import Flask, request, redirect, session, render_template_string
from datetime import date

app = Flask(__name__)
app.secret_key = "biztrack-africa-2026"
DB = "biztrack.db"

def db():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row; return c

def init():
    c = db()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS shops(id INTEGER PRIMARY KEY, name TEXT, location TEXT, owner TEXT);
    CREATE TABLE IF NOT EXISTS workers(id INTEGER PRIMARY KEY, name TEXT, pf TEXT UNIQUE, phone TEXT, dob TEXT, nrc TEXT, shop_id INTEGER);
    CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY, shop_id INTEGER, name TEXT, category TEXT, order_price REAL, selling_price REAL, stock_qty REAL);
    CREATE TABLE IF NOT EXISTS goods_received(id INTEGER PRIMARY KEY, shop_id INTEGER, worker_pf TEXT, name TEXT, qty REAL, order_price REAL, selling_price REAL, date TEXT);
    CREATE TABLE IF NOT EXISTS daily_reports(id INTEGER PRIMARY KEY, shop_id INTEGER, worker_pf TEXT, date TEXT,
        ginger_received REAL, ginger_sold REAL, ginger_remaining REAL, ginger_cash REAL,
        alcohol_empty REAL, alcohol_full REAL, alcohol_sold REAL, alcohol_cash REAL,
        grocery_cash REAL, expenses REAL, expenses_note TEXT,
        damages REAL, damages_note TEXT, total_sales REAL, total_cash REAL);
    CREATE TABLE IF NOT EXISTS requests(id INTEGER PRIMARY KEY, shop_id INTEGER, worker_pf TEXT, item TEXT, qty REAL, reason TEXT, date TEXT, status TEXT DEFAULT 'Pending');
    CREATE TABLE IF NOT EXISTS challenges(id INTEGER PRIMARY KEY, shop_id INTEGER, worker_pf TEXT, title TEXT, details TEXT, date TEXT, status TEXT DEFAULT 'Open');
    CREATE TABLE IF NOT EXISTS comments(id INTEGER PRIMARY KEY, shop_id INTEGER, worker_pf TEXT, from_who TEXT, message TEXT, date TEXT);
    CREATE TABLE IF NOT EXISTS stock_taking(id INTEGER PRIMARY KEY, shop_id INTEGER, month TEXT, opening_value REAL, remaining_value REAL, reduced_value REAL, date TEXT);
    """)
    if c.execute("SELECT count(*) FROM shops").fetchone()[0]==0:
        for i in range(1,6):
            c.execute("INSERT INTO shops(name,location,owner) VALUES(?,?,?)", (f"Shop {i}", "Kitwe, Zambia", "NimShop"))
    c.commit(); c.close()
init()

def shop_value(sid):
    c=db(); r=c.execute("SELECT SUM(stock_qty*selling_price) as v FROM products WHERE shop_id=?", (sid,)).fetchone(); c.close(); return r['v'] or 0
def today(): return date.today().isoformat()

BASE = """
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"><style>
*{box-sizing:border-box;font-family:Arial} body{margin:0;background:#fdf6ec}
.top{background:#1a7a2e;color:#fff;padding:16px 20px;display:flex;justify-content:space-between} .top b{font-size:18px}
.card{background:#fff;border-radius:14px;padding:16px;margin:12px;box-shadow:0 2px 10px rgba(0,0,0,.07)}
input,select,textarea{width:100%;padding:11px;margin:6px 0;border:1px solid #ddd;border-radius:8px;font-size:15px}
button{background:#1a7a2e;color:#fff;border:0;padding:12px;border-radius:8px;width:100%;font-size:16px;font-weight:bold;cursor:pointer}
.btn2{background:#fff;color:#1a7a2e;border:2px solid #1a7a2e}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:10px} .grid3{display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px}
.big{font-size:26px;font-weight:bold} .small{color:#666;font-size:13px}
table{width:100%;border-collapse:collapse;font-size:14px} th,td{padding:8px;border-bottom:1px solid #eee;text-align:left}
a{color:#1a7a2e;text-decoration:none;font-weight:bold}
@media(max-width:600px){.grid,.grid3{grid-template-columns:1fr}}
</style></head><body><div class="top"><b>🌍 BizTrack Africa</b><span>{{top}}</span></div>{{content|safe}}</body></html>
"""
def render(content, top=""):
    return render_template_string(BASE, content=content, top=top)

@app.route("/")
def home():
    return render("""<div class="card"><h2>🌍 BizTrack Africa v6.1</h2><p>For African Business Owners - Shops, Bars, Grocery, Ginger Uva, Alcohol</p>
    <p><b>Owner:</b> Daily Reports, Cash, Expenses, Damages, Monthly Reports, Stock, Challenges, Requests</p>
    <p><b>Worker:</b> See Prices, Enter Daily Cash, Expenses, Damages, Goods Received</p>
    <a href="/boss"><button>👑 OWNER LOGIN</button></a><br><br><a href="/worker-login"><button class="btn2">👷 WORKER LOGIN</button></a>
    <p class="small">Owner: boss / boss123 | Worker can ONLY login if Owner added them.</p></div>""")

@app.route("/boss", methods=["GET","POST"])
def boss_login():
    if request.method=="POST":
        if request.form.get("user")=="boss" and request.form.get("pass")=="boss123":
            session["boss"]=True; return redirect("/boss-dashboard")
        return render("<div class='card'>Wrong password <a href='/boss'>Try again</a></div>")
    return render("""<div class="card"><h2>👑 Owner Login</h2><form method="post"><input name="user" placeholder="boss"><input name="pass" type="password" placeholder="Password"><button>Login</button></form></div>""")

@app.route("/worker-login", methods=["GET","POST"])
def worker_login():
    if request.method=="POST":
        c=db(); w=c.execute("SELECT * FROM workers WHERE pf=? AND phone=? AND dob=? AND nrc=?", (request.form.get("pf"), request.form.get("phone"), request.form.get("dob"), request.form.get("nrc"))).fetchone(); c.close()
        if w: session["worker"]=dict(w); return redirect("/worker-dashboard")
        return render("<div class='card'>❌ You are NOT added by Owner. Ask Owner to add you first. <a href='/worker-login'>Try again</a></div>")
    return render("""<div class="card"><h2>👷 Worker Login</h2><p class="small">Owner must add you FIRST.</p><form method="post">
    <input name="pf" placeholder="PF Number" required><input name="phone" placeholder="Phone" required>
    <label>Date of Birth</label><input name="dob" type="date" required><input name="nrc" placeholder="NRC" required><button>Login</button></form></div>""")

@app.route("/boss-dashboard")
def boss_dash():
    if not session.get("boss"): return redirect("/boss")
    c=db(); shops=c.execute("SELECT * FROM shops").fetchall()
    reports=c.execute("SELECT * FROM daily_reports ORDER BY date DESC LIMIT 15").fetchall()
    reqs=c.execute("SELECT * FROM requests WHERE status='Pending'").fetchall()
    chals=c.execute("SELECT * FROM challenges WHERE status='Open'").fetchall()
    month=date.today().strftime("%Y-%m")
    monthly=c.execute("SELECT shop_id, SUM(total_sales) ms, SUM(total_cash) mc, SUM(expenses) ex, SUM(damages) dmg FROM daily_reports WHERE date LIKE ? GROUP BY shop_id", (f"{month}%",)).fetchall()
    mmap={r['shop_id']:r for r in monthly}; c.close()
    cards=""
    for s in shops:
        m=mmap.get(s['id']); ms=m['ms'] if m else 0; mc=m['mc'] if m else 0; ex=m['ex'] if m else 0; dmg=m['dmg'] if m else 0
        cards+=f"""<div class="card"><b>{s['name']}</b> - {s['location']}<div class="grid3">
        <div><div class="small">Stock Value</div><div class="big">K{shop_value(s['id']):,.2f}</div></div>
        <div><div class="small">Month Sales</div><div class="big">K{ms:,.2f}</div></div>
        <div><div class="small">Month Cash</div><div class="big">K{mc:,.2f}</div></div></div>
        <p class="small">Expenses: K{ex:,.2f} | Damages: K{dmg:,.2f}</p><a href="/shop/{s['id']}">View Shop →</a> | <a href="/comment/{s['id']}">💬 Send Comment</a></div>"""
    req_h="".join([f"<tr><td>{r['date']}</td><td>Shop {r['shop_id']}</td><td>{r['item']} x {r['qty']}</td><td>{r['reason']}</td><td><a href='/req-done/{r['id']}'>Done</a></td></tr>" for r in reqs]) or "<tr><td colspan=5>No low-stock requests</td></tr>"
    chal_h="".join([f"<tr><td>{r['date']}</td><td>Shop {r['shop_id']} - {r['worker_pf']}</td><td><b>{r['title']}</b><br>{r['details']}</td><td><a href='/chal-done/{r['id']}'>Solve</a></td></tr>" for r in chals]) or "<tr><td colspan=4>No challenges</td></tr>"
    rep_h="".join([f"<tr><td>{r['date']}</td><td>Shop {r['shop_id']}</td><td>K{r['total_sales']:,.2f}</td><td>K{r['expenses']:,.2f}</td><td>K{r['damages']:,.2f}</td><td><b>K{r['total_cash']:,.2f}</b></td></tr>" for r in reports]) or "<tr><td colspan=6>No reports yet</td></tr>"
    return render(f"""
    <div class="card"><h2>Good Morning, Boss 👋</h2><p>Here's your business at a glance</p>
    <div class="grid"><a href="/add-worker"><button>+ Add Worker (Only Owner Can)</button></a><a href="/add-stock"><button class="btn2">+ Add Existing Stock - Just Prices</button></a>
    <a href="/stock-taking"><button class="btn2">📦 Monthly Stock Taking</button></a><a href="/adjust-stock"><button class="btn2">➕➖ Add / Reduce Stock</button></a></div></div>
    {cards}
    <div class="card"><h3>📩 Requests - Stock Low / Needed</h3><table><tr><th>Date</th><th>Shop</th><th>Item</th><th>Reason</th><th></th></tr>{req_h}</table></div>
    <div class="card"><h3>⚠️ Challenges From Workers</h3><table><tr><th>Date</th><th>Who</th><th>Challenge</th><th></th></tr>{chal_h}</table></div>
    <div class="card"><h3>📊 Daily Cash Report - Latest</h3><table><tr><th>Date</th><th>Shop</th><th>Total Sales</th><th>Expenses</th><th>Damages</th><th>Cash</th></tr>{rep_h}</table></div>
    <div class="card"><a href="/">Logout</a></div>""", top="OWNER")

@app.route("/add-worker", methods=["GET","POST"])
def add_worker():
    if not session.get("boss"): return redirect("/boss")
    c=db(); shops=c.execute("SELECT * FROM shops").fetchall(); c.close()
    opts="".join([f"<option value='{s['id']}'>{s['name']}</option>" for s in shops])
    if request.method=="POST":
        c=db(); c.execute("INSERT INTO workers(name,pf,phone,dob,nrc,shop_id) VALUES(?,?,?,?,?,?)", (request.form.get("name"), request.form.get("pf"), request.form.get("phone"), request.form.get("dob"), request.form.get("nrc"), request.form.get("shop_id"))); c.commit(); c.close(); return redirect("/boss-dashboard")
    return render(f"""<div class="card"><h2>Add Worker - Owner Only</h2><form method="post">
    <input name="name" placeholder="Full Name" required><input name="pf" placeholder="PF Number" required><input name="phone" placeholder="Phone" required>
    <label>DOB</label><input name="dob" type="date" required><input name="nrc" placeholder="NRC" required><select name="shop_id">{opts}</select><button>Save Worker - Now They Can Login</button></form></div>""")

@app.route("/add-stock", methods=["GET","POST"])
def add_stock():
    if not session.get("boss"): return redirect("/boss")
    c=db(); shops=c.execute("SELECT * FROM shops").fetchall(); c.close()
    opts="".join([f"<option value='{s['id']}'>{s['name']}</option>" for s in shops])
    if request.method=="POST":
        c=db(); c.execute("INSERT INTO products(shop_id,name,category,order_price,selling_price,stock_qty) VALUES(?,?,?,?,?,?)", (int(request.form.get("shop_id")), request.form.get("name"), request.form.get("category"), float(request.form.get("order_price") or 0), float(request.form.get("selling_price") or 0), float(request.form.get("qty") or 0))); c.commit(); c.close(); return redirect("/boss-dashboard")
    return render(f"""<div class="card"><h2>Add Existing Stock - Just Add Prices</h2><form method="post">
    <select name="shop_id">{opts}</select><input name="name" placeholder="Product Name - e.g. Ginger Uva" required>
    <select name="category"><option>Ginger Uva</option><option>Alcohol</option><option>Grocery</option><option>Other</option></select>
    <input name="qty" type="number" step="0.01" placeholder="Qty You Already Have" required>
    <input name="order_price" type="number" step="0.01" placeholder="Order Price" required>
    <input name="selling_price" type="number" step="0.01" placeholder="Selling Price" required><button>Save Stock</button></form></div>""")

@app.route("/shop/<int:sid>")
def shop_view(sid):
    if not session.get("boss"): return redirect("/boss")
    c=db(); shop=c.execute("SELECT * FROM shops WHERE id=?", (sid,)).fetchone(); prods=c.execute("SELECT * FROM products WHERE shop_id=?", (sid,)).fetchall(); reps=c.execute("SELECT * FROM daily_reports WHERE shop_id=? ORDER BY date DESC", (sid,)).fetchall(); comms=c.execute("SELECT * FROM comments WHERE shop_id=? ORDER BY id DESC LIMIT 10", (sid,)).fetchall(); c.close()
    p_h="".join([f"<tr><td>{p['name']}</td><td>{p['category']}</td><td>{p['stock_qty']}</td><td>K{p['order_price']}</td><td>K{p['selling_price']}</td><td>K{p['stock_qty']*p['selling_price']:,.2f}</td></tr>" for p in prods]) or "<tr><td colspan=6>No stock</td></tr>"
    r_h="".join([f"<tr><td>{r['date']}</td><td>K{r['total_sales']:,.2f}</td><td>K{r['expenses']:,.2f}</td><td>K{r['damages']:,.2f} - {r['damages_note']}</td><td>K{r['total_cash']:,.2f}</td></tr>" for r in reps]) or "<tr><td colspan=5>No reports</td></tr>"
    cm_h="".join([f"<tr><td>{r['date']}</td><td>{r['from_who']}</td><td>{r['message']}</td></tr>" for r in comms]) or "<tr><td colspan=3>No comments yet</td></tr>"
    month=date.today().strftime("%Y-%m")
    c=db(); m=c.execute("SELECT SUM(total_sales) s, SUM(total_cash) cash, SUM(expenses) e, SUM(damages) d FROM daily_reports WHERE shop_id=? AND date LIKE ?", (sid, f"{month}%")).fetchone(); c.close()
    return render(f"""<div class="card"><h2>{shop['name']} - Monthly Report</h2><p>Month: {month} | Sales: <b>K{m['s'] or 0:,.2f}</b> | Cash: <b>K{m['cash'] or 0:,.2f}</b> | Expenses: K{m['e'] or 0:,.2f} | Damages: K{m['d'] or 0:,.2f}</p><p>Total Stock Value: <b>K{shop_value(sid):,.2f}</b></p></div>
    <div class="card"><h3>Existing Stock</h3><table><tr><th>Name</th><th>Category</th><th>Qty</th><th>Order Price</th><th>Selling Price</th><th>Value</th></tr>{p_h}</table></div>
    <div class="card"><h3>Daily Reports</h3><table><tr><th>Date</th><th>Sales</th><th>Expenses</th><th>Damages</th><th>Cash</th></tr>{r_h}</table></div>
    <div class="card"><h3>💬 Comments</h3><table><tr><th>Date</th><th>From</th><th>Message</th></tr>{cm_h}</table></div>
    <div class="card"><a href="/boss-dashboard">← Back</a></div>""")

@app.route("/comment/<int:sid>", methods=["GET","POST"])
def comment(sid):
    if not session.get("boss"): return redirect("/boss")
    if request.method=="POST":
        c=db(); c.execute("INSERT INTO comments(shop_id,worker_pf,from_who,message,date) VALUES(?,?,?,?,?)", (sid, "ALL", "OWNER", request.form.get("message"), today())); c.commit(); c.close(); return redirect("/boss-dashboard")
    return render(f"""<div class="card"><h2>💬 Send Comment to Workers - Shop {sid}</h2><form method="post"><textarea name="message" placeholder="e.g. Good work today!" required></textarea><button>Send Comment</button></form></div>""")

@app.route("/adjust-stock", methods=["GET","POST"])
def adjust_stock():
    if not session.get("boss"): return redirect("/boss")
    c=db(); shops=c.execute("SELECT * FROM shops").fetchall(); c.close(); opts="".join([f"<option value='{s['id']}'>{s['name']}</option>" for s in shops])
    if request.method=="POST":
        c=db(); p=c.execute("SELECT * FROM products WHERE shop_id=? AND name=?", (int(request.form.get("shop_id")), request.form.get("name"))).fetchone()
        if p: c.execute("UPDATE products SET stock_qty=stock_qty+? WHERE id=?", (float(request.form.get("qty") or 0), p['id']))
        c.commit(); c.close(); return redirect("/boss-dashboard")
    return render(f"""<div class="card"><h2>Add / Reduce Stock</h2><p class="small">+10 to add, -5 to reduce</p><form method="post"><select name="shop_id">{opts}</select><input name="name" placeholder="Product Name - must match" required><input name="qty" type="number" step="0.01" placeholder="Qty Change" required><button>Apply</button></form></div>""")

@app.route("/stock-taking", methods=["GET","POST"])
def stock_taking():
    if not session.get("boss"): return redirect("/boss")
    c=db(); shops=c.execute("SELECT * FROM shops").fetchall(); c.close(); opts="".join([f"<option value='{s['id']}'>{s['name']}</option>" for s in shops])
    if request.method=="POST":
        opening=float(request.form.get("opening") or 0); remaining=float(request.form.get("remaining") or 0); reduced=opening-remaining
        c=db(); c.execute("INSERT INTO stock_taking(shop_id,month,opening_value,remaining_value,reduced_value,date) VALUES(?,?,?,?,?,?)", (int(request.form.get("shop_id")), date.today().strftime("%Y-%m"), opening, remaining, reduced, today())); c.commit(); c.close()
        return render(f"<div class='card'><h2>Saved</h2><p>Opening K{opening:,.2f} | Remaining K{remaining:,.2f} | <b>Reduced K{reduced:,.2f}</b></p><a href='/boss-dashboard'>Back</a></div>")
    return render(f"""<div class="card"><h2>📦 Monthly Stock Taking</h2><form method="post"><select name="shop_id">{opts}</select>
    <input name="opening" type="number" step="0.01" placeholder="Opening Stock Value K" required><input name="remaining" type="number" step="0.01" placeholder="Remaining Stock After Count K" required><button>Save</button></form></div>""")

@app.route("/req-done/<int:rid>")
def req_done(rid):
    c=db(); c.execute("UPDATE requests SET status='Done' WHERE id=?", (rid,)); c.commit(); c.close(); return redirect("/boss-dashboard")
@app.route("/chal-done/<int:rid>")
def chal_done(rid):
    c=db(); c.execute("UPDATE challenges SET status='Solved' WHERE id=?", (rid,)); c.commit(); c.close(); return redirect("/boss-dashboard")

@app.route("/worker-dashboard")
def worker_dash():
    w=session.get("worker")
    if not w: return redirect("/worker-login")
    c=db(); shop=c.execute("SELECT * FROM shops WHERE id=?", (w['shop_id'],)).fetchone(); prods=c.execute("SELECT * FROM products WHERE shop_id=?", (w['shop_id'],)).fetchall(); comms=c.execute("SELECT * FROM comments WHERE shop_id=? ORDER BY id DESC LIMIT 5", (w['shop_id'],)).fetchall(); c.close()
    p_h="".join([f"<tr><td>{p['name']}</td><td>{p['category']}</td><td>{p['stock_qty']}</td><td>K{p['order_price']}</td><td><b>K{p['selling_price']}</b></td></tr>" for p in prods]) or "<tr><td colspan=5>No stock yet</td></tr>"
    cm_h="".join([f"<p>💬 <b>{r['from_who']}:</b> {r['message']} - {r['date']}</p>" for r in comms]) or "<p>No comments from Owner yet</p>"
    return render(f"""<div class="card"><h2>Hello, {w['name']} 👋</h2><p>Shop: <b>{shop['name']}</b> | PF: {w['pf']}</p>
    <div class="grid"><a href="/daily-report"><button>📊 Daily Report</button></a><a href="/goods-received"><button class="btn2">📦 Goods Received Today</button></a>
    <a href="/request-goods"><button class="btn2">📩 Request - Stock Low</button></a><a href="/challenge"><button class="btn2">⚠️ Report Challenge</button></a></div></div>
    <div class="card"><h3>💬 Comments From Owner</h3>{cm_h}</div>
    <div class="card"><h3>📦 My Shop Stock - Order & Selling Price</h3><table><tr><th>Name</th><th>Category</th><th>Qty</th><th>Order Price</th><th>Selling Price</th></tr>{p_h}</table></div>
    <div class="card"><a href="/">Logout</a></div>""", top=f"SHOP: {shop['name']}")

@app.route("/daily-report", methods=["GET","POST"])
def daily_report():
    w=session.get("worker")
    if not w: return redirect("/worker-login")
    if request.method=="POST":
        f=request.form
        def n(k):
            try: return float(f.get(k) or 0)
            except: return 0
        total_sales=n("ginger_cash")+n("alcohol_cash")+n("grocery_cash")
        total_cash=total_sales-n("expenses")-n("damages")
        c=db(); c.execute("INSERT INTO daily_reports(shop_id,worker_pf,date,ginger_received,ginger_sold,ginger_remaining,ginger_cash,alcohol_empty,alcohol_full,alcohol_sold,alcohol_cash,grocery_cash,expenses,expenses_note,damages,damages_note,total_sales,total_cash) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (w['shop_id'], w['pf'], today(), n("ginger_received"), n("ginger_sold"), n("ginger_remaining"), n("ginger_cash"), n("alcohol_empty"), n("alcohol_full"), n("alcohol_sold"), n("alcohol_cash"), n("grocery_cash"), n("expenses"), f.get("expenses_note",""), n("damages"), f.get("damages_note",""), total_sales, total_cash))
        p=c.execute("SELECT * FROM products WHERE shop_id=? AND category='Ginger Uva'", (w['shop_id'],)).fetchone()
        if p: c.execute("UPDATE products SET stock_qty=? WHERE id=?", (n("ginger_remaining"), p['id']))
        p=c.execute("SELECT * FROM products WHERE shop_id=? AND category='Alcohol'", (w['shop_id'],)).fetchone()
        if p: c.execute("UPDATE products SET stock_qty=? WHERE id=?", (n("alcohol_full"), p['id']))
        c.commit(); c.close()
        return render(f"<div class='card'><h2>✅ Saved!</h2><p>Total Sales: <b>K{total_sales:,.2f}</b><br>Expenses: K{n('expenses'):,.2f}<br>Damages: K{n('damages'):,.2f}<br><b>Cash to Hand: K{total_cash:,.2f}</b></p><a href='/worker-dashboard'>Back</a></div>")
    return render("""<div class="card"><h2>📊 Daily Report</h2><form method="post">
    <h3>🥤 Ginger Uva</h3><input name="ginger_received" type="number" step="0.01" placeholder="Boxes Received Today" required>
    <input name="ginger_sold" type="number" step="0.01" placeholder="Boxes Sold" required><input name="ginger_remaining" type="number" step="0.01" placeholder="Remaining Stock - Boxes Left" required><input name="ginger_cash" type="number" step="0.01" placeholder="Ginger Cash K" required>
    <h3>🍺 Alcohol - Separate</h3><input name="alcohol_empty" type="number" step="0.01" placeholder="Empty Crates in Stock" required><input name="alcohol_full" type="number" step="0.01" placeholder="Crates Remaining With Alcohol" required><input name="alcohol_sold" type="number" step="0.01" placeholder="Crates Sold" required><input name="alcohol_cash" type="number" step="0.01" placeholder="Alcohol Cash K" required>
    <h3>🛒 Grocery</h3><input name="grocery_cash" type="number" step="0.01" placeholder="Grocery Cash K" required>
    <h3>💸 Expenses</h3><input name="expenses" type="number" step="0.01" placeholder="Expenses K" required><input name="expenses_note" placeholder="What did you spend on?">
    <h3>💔 Damages</h3><input name="damages" type="number" step="0.01" placeholder="Damages Value K"><input name="damages_note" placeholder="What was damaged?">
    <button>Submit Daily Report</button></form></div>""")

@app.route("/goods-received", methods=["GET","POST"])
def goods_received():
    w=session.get("worker")
    if not w: return redirect("/worker-login")
    if request.method=="POST":
        f=request.form; qty=float(f.get("qty") or 0); op=float(f.get("order_price") or 0); sp=float(f.get("selling_price") or 0)
        c=db(); c.execute("INSERT INTO goods_received(shop_id,worker_pf,name,qty,order_price,selling_price,date) VALUES(?,?,?,?,?,?,?)", (w['shop_id'], w['pf'], f.get("name"), qty, op, sp, today()))
        p=c.execute("SELECT * FROM products WHERE shop_id=? AND name=?", (w['shop_id'], f.get("name"))).fetchone()
        if p: c.execute("UPDATE products SET stock_qty=stock_qty+?, order_price=?, selling_price=? WHERE id=?", (qty, op, sp, p['id']))
        else: c.execute("INSERT INTO products(shop_id,name,category,order_price,selling_price,stock_qty) VALUES(?,?,?,?,?,?)", (w['shop_id'], f.get("name"), f.get("category"), op, sp, qty))
        c.commit(); c.close(); return render(f"<div class='card'><h2>✅ Goods Added to Stock</h2><p>{f.get('name')} - {qty} added</p><a href='/worker-dashboard'>Back</a></div>")
    return render("""<div class="card"><h2>📦 Goods Received Today</h2><form method="post"><input name="name" placeholder="Product Name" required>
    <select name="category"><option>Ginger Uva</option><option>Alcohol</option><option>Grocery</option><option>Other</option></select>
    <input name="qty" type="number" step="0.01" placeholder="Qty Received" required><input name="order_price" type="number" step="0.01" placeholder="Order Price" required><input name="selling_price" type="number" step="0.01" placeholder="Selling Price" required><button>Add to Stock</button></form></div>""")

@app.route("/request-goods", methods=["GET","POST"])
def request_goods():
    w=session.get("worker")
    if not w: return redirect("/worker-login")
    if request.method=="POST":
        c=db(); c.execute("INSERT INTO requests(shop_id,worker_pf,item,qty,reason,date) VALUES(?,?,?,?,?,?)", (w['shop_id'], w['pf'], request.form.get("item"), float(request.form.get("qty") or 0), request.form.get("reason"), today())); c.commit(); c.close(); return render("<div class='card'><h2>✅ Request Sent to Owner</h2><a href='/worker-dashboard'>Back</a></div>")
    return render("""<div class="card"><h2>📩 Request - Stock Low / Needed</h2><form method="post"><input name="item" placeholder="Item Needed" required><input name="qty" type="number" step="0.01" placeholder="Qty Needed" required><input name="reason" placeholder="Reason - Running low / Finished"><button>Send to Owner</button></form></div>""")

@app.route("/challenge", methods=["GET","POST"])
def challenge():
    w=session.get("worker")
    if not w: return redirect("/worker-login")
    if request.method=="POST":
        c=db(); c.execute("INSERT INTO challenges(shop_id,worker_pf,title,details,date) VALUES(?,?,?,?,?)", (w['shop_id'], w['pf'], request.form.get("title"), request.form.get("details"), today())); c.commit(); c.close(); return render("<div class='card'><h2>✅ Challenge Sent to Owner</h2><a href='/worker-dashboard'>Back</a></div>")
    return render("""<div class="card"><h2>⚠️ Report Challenge</h2><form method="post"><input name="title" placeholder="Challenge Title - e.g. Fridge not working" required><textarea name="details" placeholder="Explain what happened..."></textarea><button>Send Challenge to Owner</button></form></div>""")

if __name__=="__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=False, host="0.0.0.0", port=port)
