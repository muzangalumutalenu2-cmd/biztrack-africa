# BizTrack Africa - V6.1 SLICK - Separators + WhatsApp & Email Messaging
from flask import Flask, request, redirect, session, render_template_string, Response
import json, os, csv, io, urllib.parse
from datetime import date, timedelta
from collections import defaultdict

app = Flask(__name__)
app.secret_key = "biztrack-africa-2040"
FILE = "biztrack_data.json"

def load():
    if os.path.exists(FILE):
        with open(FILE) as f:
            d=json.load(f)
            for k in ["workers","stock","reports","requests","comments","journals","purchases"]:
                if k not in d: d[k]=[]
            return d
    return {"workers": [], "stock": [], "reports": [], "requests": [], "comments": [], "journals": [], "purchases": []}

def save(d):
    with open(FILE, "w") as f: json.dump(d, f, indent=2)

def find_stock(d, item_name, shop=None):
    for s in d["stock"]:
        if s["item"].lower() == item_name.lower():
            if shop is None or s.get("shop","All")==shop or s.get("shop","All")=="All":
                return s
    return None

# Helper: K with commas -> K 79,456
def K(v):
    try: return f"K {float(v):,.0f}"
    except: return "K 0"

STYLE = """
<style>
*{box-sizing:border-box}
body{font-family:'Inter',-apple-system,Segoe UI,Arial,sans-serif;background:#0B0B1A;margin:0;color:#fff;padding-bottom:90px}
.wrap{max-width:480px;margin:auto;padding:16px}
.top{display:flex;justify-content:space-between;align-items:center;padding:10px 4px}
.top small{color:#9A9AB0;font-size:12px}
.top b{font-size:16px}
.bell{width:38px;height:38px;background:#1E1E33;border-radius:50%;display:flex;align-items:center;justify-content:center;position:relative}
.bell span{position:absolute;top:-2px;right:-2px;background:#7C5CFF;color:white;font-size:10px;width:18px;height:18px;border-radius:50%;display:flex;align-items:center;justify-content:center}
.balance{margin:18px 4px}
.balance small{color:#9A9AB0;font-size:13px}
.balance h1{font-size:38px;margin:4px 0;letter-spacing:-1px}
.balance h1 span{color:#7C5CFF}
.pill{display:inline-block;background:#1E1E33;padding:6px 12px;border-radius:20px;font-size:12px;color:#B8B8CC}
.card{background:#16162A;border-radius:22px;padding:18px;margin-top:16px;border:1px solid #262640}
.card h3{margin:0 0 12px 0;font-size:15px;font-weight:700}
.card h3 span{float:right;color:#7C5CFF;font-size:12px;font-weight:500}
input,select,textarea{background:#1E1E33;border:1px solid #2E2E4A;color:white;padding:13px;margin:6px 0;border-radius:14px;width:100%;font-size:14px;outline:none}
input:focus,textarea:focus{border-color:#7C5CFF}
label{font-size:11px;color:#9A9AB0;text-transform:uppercase;letter-spacing:0.5px}
button{background:#7C5CFF;color:white;font-weight:700;border:none;border-radius:14px;padding:14px;cursor:pointer;width:100%;margin-top:8px;font-size:14px}
button.gold{background:#FFC107;color:#000}
button.green{background:#25D366;color:#000}
button.blue{background:#2196F3;color:white}
button.red{background:#FF4D4D}
button.dark{background:#1E1E33}
.small{display:inline-block;width:auto;padding:7px 12px;font-size:12px;margin:2px;border-radius:10px}
table{width:100%;border-collapse:collapse;font-size:13px}
th{color:#9A9AB0;font-weight:500;padding:10px 6px;text-align:left;font-size:11px;text-transform:uppercase}
td{padding:11px 6px;border-bottom:1px solid #262640}
.wallet{display:flex;gap:12px;overflow-x:auto;padding-bottom:4px}
.wallet-card{min-width:220px;background:linear-gradient(135deg,#2A2A4A,#7C5CFF);border-radius:20px;padding:16px}
.wallet-card:nth-child(2){background:linear-gradient(135deg,#1E1E33,#3A3A6A)}
.wallet-card small{color:#C9C9E0}
.wallet-card b{font-size:18px;display:block;margin:4px 0}
.wallet-card p{font-size:11px;color:#B8B8CC;margin:0}
.kpi2{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.kpi2 div{background:#1E1E33;border-radius:18px;padding:14px}
.kpi2 small{color:#9A9AB0;font-size:11px}
.kpi2 b{font-size:20px;display:block;margin-top:4px}
.kpi2 .purple{color:#B8A6FF}.kpi2 .green{color:#00C48C}.kpi2 .red{color:#FF7A7A}
.chart{display:flex;align-items:flex-end;gap:10px;height:140px;margin-top:10px}
.bar-wrap{flex:1;text-align:center}
.bar-wrap div{border-radius:10px 10px 0 0;margin:auto}
.bar-wrap small{color:#9A9AB0;font-size:10px}
.txn{display:flex;align-items:center;gap:12px;padding:12px 0;border-bottom:1px solid #262640}
.avatar{width:42px;height:42px;border-radius:50%;background:#2A2A4A;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:16px;flex-shrink:0}
.txn b{font-size:14px;display:block}
.txn small{color:#9A9AB0;font-size:11px}
.amt{margin-left:auto;text-align:right}
.amt b{font-size:14px}
.amt small{font-size:11px}
.pos{color:#00C48C}.neg{color:#FF7A7A}
.total-box{background:#1E1E33;border-radius:18px;padding:14px;display:grid;grid-template-columns:repeat(3,1fr);gap:10px;text-align:center;margin:10px 0}
.total-box small{color:#9A9AB0;font-size:10px}
.total-box b{font-size:15px;display:block}
.calc-box{background:#1E1E33;border-radius:16px;padding:12px;display:grid;grid-template-columns:repeat(3,1fr);gap:8px;text-align:center;margin:10px 0}
.calc-box small{color:#9A9AB0;font-size:10px}
.calc-box b{font-size:15px}
.nav{position:fixed;bottom:0;left:0;right:0;background:#131324;border-top:1px solid #262640;display:flex;justify-content:space-around;padding:12px 0 18px;z-index:99}
.nav a{color:#9A9AB0;text-decoration:none;text-align:center;font-size:11px}
.nav a.active{color:#7C5CFF}
.nav div{font-size:20px}
.tabs{display:flex;background:#1E1E33;border-radius:20px;padding:4px;margin:12px 0}
.tabs a{flex:1;text-align:center;padding:10px;border-radius:16px;color:#9A9AB0;text-decoration:none;font-size:13px;font-weight:600}
.tabs a.on{background:#7C5CFF;color:white}
.badge{background:#7C5CFF;padding:3px 8px;border-radius:20px;font-size:10px;font-weight:700}
.badge-green{background:#00C48C;padding:3px 8px;border-radius:20px;font-size:10px;color:#000;font-weight:700}
.badge-red{background:#FF4D4D;padding:3px 8px;border-radius:20px;font-size:10px;font-weight:700}
.two-col{display:grid;grid-template-columns:1fr 1fr;gap:10px}
a{color:#B8A6FF;text-decoration:none}
.msg-btns{display:grid;grid-template-columns:1fr 1fr;gap:10px}
</style>
"""

def NAV(active="home"):
    return f"""<div class="nav">
    <a href="/owner" class="{'active' if active=='home' else ''}"><div>⌂</div>Home</a>
    <a href="/owner#journal"><div>⇄</div>Journal</a>
    <a href="/owner#stock"><div>▦</div>Stock</a>
    <a href="/" ><div>↩</div>Logout</a></div>"""

LOGIN = STYLE + """
<div class="wrap"><div style="text-align:center;margin-top:60px"><h1 style="font-size:32px">BIZTRACK <span style="color:#7C5CFF">AFRICA</span></h1><p style="color:#9A9AB0">Vision 2040 • V6.1 Slick</p></div>
<div class="card"><h3>Welcome Back</h3><form method="post">
<label>Username</label><input name="username" placeholder="boss">
<label>Password</label><input name="password" type="password" placeholder="••••">
<button>Login →</button></form><p style="text-align:center;font-size:12px;color:#9A9AB0">Owner: boss / 1234</p></div></div>
"""

@app.route("/", methods=["GET","POST"])
def login():
    if request.method=="POST":
        u=request.form["username"]; p=request.form["password"]
        if u=="boss" and p=="1234":
            session["role"]="owner"; session["user"]="Boss"; return redirect("/owner")
        d=load()
        for w in d["workers"]:
            if w["username"]==u and w["password"]==p:
                session["role"]="worker"; session["user"]=w["name"]; session["w_username"]=u; session["w_shop"]=w["shop"]
                return redirect("/worker")
        return "Wrong login! <a href='/'>Try again</a>"
    return render_template_string(LOGIN)

@app.route("/download")
def download():
    if session.get("role")!="owner": return redirect("/")
    d=load(); out=io.StringIO(); w=csv.writer(out)
    w.writerow(["Type","Date","Worker/Supplier","Description","Total","Debit","Credit"])
    for r in d["reports"]:
        w.writerow(["Report",r["date"],r["worker"],r.get("received",""),r["sales"],r["expenses"],r["damages"]])
    for j in d["journals"]: w.writerow(["Journal",j["date"],j["account"],j["desc"],j["debit"],j["credit"],""])
    for p in d["purchases"]: w.writerow(["Purchase",p["date"],p["supplier"],p["item"],p["total"],p["status"],""])
    return Response(out.getvalue(), mimetype="text/csv", headers={"Content-Disposition":"attachment;filename=biztrack_reports.csv"})

@app.route("/receipt/<int:idx>")
def receipt(idx):
    if session.get("role")!="owner": return redirect("/")
    d=load()
    if idx>=len(d["reports"]): return "Not found"
    r=d["reports"][idx]; profit=float(r["sales"])-float(r["expenses"])-float(r["damages"])
    return f"""{STYLE}<div class="wrap"><div class="card"><h2 style="text-align:center">RECEIPT</h2><p style="text-align:center;color:#9A9AB0">{r['date']} | {r['worker']} | {r.get('shop','')}</p>
    <table><tr><td>Cash</td><td style="text-align:right">{K(r['cash'])}</td></tr><tr><td>Sales</td><td style="text-align:right">{K(r['sales'])}</td></tr><tr><td>Expenses</td><td style="text-align:right">{K(r['expenses'])}</td></tr><tr><td>Damages</td><td style="text-align:right">{K(r['damages'])}</td></tr><tr><td><b>PROFIT</b></td><td style="text-align:right"><b>{K(profit)}</b></td></tr></table>
    <button onclick="window.print()">PRINT</button><br><a href="/owner">← Back</a></div></div>"""

@app.route("/owner")
def owner():
    if session.get("role")!="owner": return redirect("/")
    d=load(); q=request.args.get("q","").lower()
    today=str(date.today()); month=today[:7]
    todays=[r for r in d["reports"] if r["date"]==today]
    cash=sum(float(r["cash"]) for r in todays); exp=sum(float(r["expenses"]) for r in todays)
    sales=sum(float(r["sales"]) for r in todays); dmg=sum(float(r["damages"]) for r in todays)
    profit_today=sales - exp - dmg
    balance = cash + profit_today
    m_reports=[r for r in d["reports"] if r["date"].startswith(month)]
    m_sales=sum(float(r["sales"]) for r in m_reports); m_exp=sum(float(r["expenses"]) for r in m_reports)
    m_dmg=sum(float(r["damages"]) for r in m_reports); m_cash=sum(float(r["cash"]) for r in m_reports); m_profit=m_sales - m_exp - m_dmg

    monthly=defaultdict(lambda: {"cash":0,"sales":0,"exp":0,"dmg":0,"count":0})
    for r in d["reports"]:
        m=r["date"][:7]
        monthly[m]["cash"]+=float(r["cash"]); monthly[m]["sales"]+=float(r["sales"])
        monthly[m]["exp"]+=float(r["expenses"]); monthly[m]["dmg"]+=float(r["damages"]); monthly[m]["count"]+=1
    monthly_html=""
    for m in sorted(monthly.keys(), reverse=True):
        v=monthly[m]; p=v["sales"]-v["exp"]-v["dmg"]
        monthly_html+=f"<tr><td><b>{m}</b> {'<span class=badge>CURRENT</span>' if m==month else ''}</td><td>{v['count']}</td><td>{K(v['cash'])}</td><td>{K(v['sales'])}</td><td>{K(v['exp'])}</td><td>{K(v['dmg'])}</td><td><b>{K(p)}</b></td></tr>"
    monthly_html=monthly_html or "<tr><td colspan=7>No data yet</td></tr>"

    total_debit=sum(float(j["debit"]) for j in d["journals"]); total_credit=sum(float(j["credit"]) for j in d["journals"])
    journal_rows=""
    for i,j in enumerate(reversed(d["journals"])):
        real_idx=len(d["journals"])-1-i
        journal_rows+=f"<div class='txn'><div class='avatar'>J</div><div><b>{j['account']}</b><small>{j['desc']} • {j['date']}</small></div><div class='amt'><b class='pos'>+{K(j['credit'])}</b><small class='neg'>-{K(j['debit'])}</small></div></div>"
    journal_rows=journal_rows or "<p style='color:#9A9AB0'>No journal entries yet</p>"

    total_purchases=sum(float(p["total"]) for p in d["purchases"])
    total_owing=sum(float(p["total"]) for p in d["purchases"] if p["status"]=="OWING")
    total_paid=sum(float(p["total"]) for p in d["purchases"] if p["status"]=="PAID")
    purchase_rows=""
    for i,p in enumerate(reversed(d["purchases"])):
        real_idx=len(d["purchases"])-1-i
        badge='<span class="badge-green">PAID</span>' if p["status"]=="PAID" else '<span class="badge-red">OWING</span>'
        btn=f"<a href='/pay_purchase/{real_idx}'><button class='small green'>Mark Paid</button></a>" if p["status"]=="OWING" else ""
        purchase_rows+=f"<tr><td>{p['date']}<br><small>{p['supplier']}</small></td><td>{p['item']}</td><td>{p['qty']}</td><td><b>{K(p['total'])}</b></td><td>{badge}</td><td>{btn}<a href='/delete_purchase/{real_idx}'><button class='small red'>Del</button></a></td></tr>"
    purchase_rows=purchase_rows or "<tr><td colspan=6>No purchases yet</td></tr>"

    total_cost_val=sum(int(s["qty"])*float(s.get("cost",0)) for s in d["stock"])
    total_sell_val=sum(int(s["qty"])*float(s["price"]) for s in d["stock"])
    total_expected_profit=total_sell_val - total_cost_val
    low=[s for s in d["stock"] if int(s["qty"])<=5]
    filtered_stock=d["stock"]
    if q: filtered_stock=[s for s in d["stock"] if q in s["item"].lower() or q in s.get("shop","").lower()]

    per_worker=defaultdict(lambda: {"sales":0,"profit":0,"count":0})
    for r in d["reports"]:
        p=float(r["sales"])-float(r["expenses"])-float(r["damages"])
        per_worker[r["worker"]]["sales"]+=float(r["sales"]); per_worker[r["worker"]]["profit"]+=p; per_worker[r["worker"]]["count"]+=1
    per_worker_html="".join([f"<div class='txn'><div class='avatar'>{k[0].upper()}</div><div><b>{k}</b><small>{v['count']} reports</small></div><div class='amt'><b>{K(v['sales'])} sales</b><small class='pos'>Profit {K(v['profit'])}</small></div></div>" for k,v in per_worker.items()]) or "<p style='color:#9A9AB0'>No data</p>"

    chart_html=""; max_c=1; months_list=sorted(monthly.keys())[-6:]
    for m in months_list:
        v=monthly[m]; max_c=max(max_c, v["sales"])
    for m in months_list:
        v=monthly[m]; h=int(v["sales"]/max_c*120) if max_c else 0
        is_cur="background:#7C5CFF" if m==month else "background:#2E2E4A"
        chart_html+=f"<div class='bar-wrap'><div style='height:{h}px;width:28px;{is_cur}'></div><small>{m[5:]}</small></div>"
    if not months_list: chart_html="<p style='color:#9A9AB0'>No sales yet - chart will appear here</p>"

    workers_rows="".join([f"<tr><td>{w['name']}<br><small>{w['shop']}</small></td><td>{w.get('phone','')}<br><small>{w.get('email','No email')}</small></td><td>{w['username']} / {w['password']}</td><td><a href='/delete_worker/{w['username']}'><button class='small red'>Delete</button></a></td></tr>" for w in d["workers"]]) or "<tr><td colspan=4>No workers</td></tr>"
    stock_rows=""
    for s in filtered_stock:
        qty=int(s["qty"]); cost=float(s.get("cost",0)); price=float(s["price"])
        t_cost=qty*cost; t_sell=qty*price; t_profit=t_sell-t_cost
        stock_rows+=f"<tr><td>{s['item']}<br><small>{s.get('shop','All')}</small></td><td>{qty:,}</td><td>{K(cost)}</td><td>{K(t_cost)}</td><td>{K(price)}</td><td>{K(t_sell)}</td><td><b>{K(t_profit)}</b></td><td><a href='/delete_stock/{s['item']}'><button class='small red'>Del</button></a></td></tr>"
    stock_rows=stock_rows or "<tr><td colspan=8>No stock</td></tr>"

    txn_html=""
    for i,r in enumerate(reversed(d["reports"][:6])):
        profit=float(r["sales"]) - float(r["expenses"]) - float(r["damages"])
        txn_html+=f"<div class='txn'><div class='avatar'>{r['worker'][0].upper()}</div><div><b>{r['worker']}</b><small>{r['date']} • {r.get('shop','')}</small></div><div class='amt'><b class='pos'>+{K(float(r['sales']))}</b><small>Profit {K(profit)}</small></div></div>"
    txn_html=txn_html or "<p style='color:#9A9AB0'>No transactions yet</p>"

    shops=list(set([w["shop"] for w in d["workers"]] + [s.get("shop","All") for s in d["stock"]])) or ["Kitwe Main"]
    wallet_html=""
    for sh in shops:
        sh_stock=sum(int(s["qty"])*float(s["price"]) for s in d["stock"] if s.get("shop")==sh)
        sh_sales=sum(float(r["sales"]) for r in d["reports"] if r.get("shop")==sh)
        wallet_html+=f"<div class='wallet-card'><small>{sh}</small><b>{K(sh_stock)} Stock</b><p>Sales: {K(sh_sales)} • Stock Value</p></div>"

    req_html="".join([f"<div class='txn'><div class='avatar'>!</div><div><b>{r['worker']}</b><small>{r['text']}</small></div><div class='amt'><small>{r['date']}</small></div></div>" for r in d["requests"]]) or "<p style='color:#9A9AB0'>No requests</p>"

    # --- MESSAGE WORKER OPTIONS ---
    msg_options="".join([f"<option value='{w['name']}' data-phone='{w.get('phone','')}' data-email='{w.get('email','')}'>{w['name']} - {w['shop']} - {w.get('phone','')} - {w.get('email','')}</option>" for w in d["workers"]]) or "<option value=''>No workers yet - add worker first</option>"

    return f"""{STYLE}<div class="wrap">
    <div class="top"><div><small>Good evening</small><br><b>Boss • BizTrack Africa</b></div><div class="bell">🔔<span>{len(low)}</span></div></div>
    <div class="balance"><small>Your Balance</small><h1>{K(balance)}<span> .00</span></h1><span class="pill">Today Profit: {K(profit_today)} • Cash {K(cash)}</span></div>
    <div style="display:flex;justify-content:space-between;align-items:center"><b>My Wallet</b><a href="#stock" style="font-size:12px">+ New Stock</a></div>
    <div class="wallet" style="margin-top:10px">{wallet_html}</div>
    <div class="kpi2"><div><small>Total Earnings This Month</small><b class="purple">{K(m_sales)}</b><small>Cash {K(m_cash)}</small></div><div><small>Profit This Month</small><b class="green">{K(m_profit)}</b><small>Exp {K(m_exp)} • Dmg {K(m_dmg)}</small></div></div>
    <div class="card"><h3>Total Earnings <span>See more</span></h3><h1 style="font-size:28px;margin:0">{K(m_sales)}</h1>
    <div class="tabs"><a href="#">D</a><a href="#">W</a><a class="on" href="#">M</a><a href="#">Y</a></div>
    <div class="chart">{chart_html}</div>
    <div style="display:flex;justify-content:space-between;color:#9A9AB0;font-size:11px"><span>Monthly Sales</span><span>Purple = Current Month</span></div></div>
    <div class="card"><h3>Transaction History <span>See more</span></h3>{txn_html}
    <form action="/owner" method="get"><div style="display:flex;gap:8px"><input name="q" value="{request.args.get('q','')}" placeholder="Search worker, item, shop..."><button style="width:100px">Search</button></div></form>
    <a href="/download"><button class="gold">Download Excel (CSV)</button></a></div>
    <div class="card"><h3>Profit Per Worker</h3>{per_worker_html}</div>

    <div class="card"><h3>📩 Message Worker - WhatsApp & Email</h3>
    <p style="color:#9A9AB0;font-size:12px">Pick worker, type message, tap WhatsApp or Email. It opens with message ready to send.</p>
    <label>Select Worker</label><select id="msgWorker" onchange="updateContact()">{msg_options}</select>
    <p id="contactInfo" style="font-size:12px;color:#B8A6FF"></p>
    <label>Quick Message Templates</label><select id="msgTemplate" onchange="useTemplate()"><option value="">-- Type your own or pick template --</option><option value="Hello, please send today's report. Thank you.">Hello, please send today's report.</option><option value="Stock is low, please check and let me know.">Stock is low, please check.</option><option value="Good work today! Thank you for your hard work.">Good work today! Thank you.</option><option value="Please come to the shop tomorrow at 8am.">Please come tomorrow at 8am.</option><option value="Your salary has been sent. Please confirm.">Salary has been sent. Please confirm.</option></select>
    <label>Message</label><textarea id="msgText" rows="3" placeholder="Type message to worker... e.g. Ntembu, please send today's cash..."></textarea>
    <div class="msg-btns"><button type="button" class="green" onclick="sendWhatsApp()">💬 WhatsApp</button><button type="button" class="blue" onclick="sendEmail()">✉️ Email</button></div>
    <button type="button" class="dark" onclick="saveInApp()">Also Save As In-App Comment</button>
    <form id="commentForm" action="/add_comment" method="post" style="display:none"><input name="to" id="commentTo"><input name="text" id="commentText"></form>
    <script>
    function updateContact(){{ let s=document.getElementById('msgWorker'); let o=s.options[s.selectedIndex]; document.getElementById('contactInfo').innerText='WhatsApp: '+o.dataset.phone+' | Email: '+o.dataset.email; }}
    function useTemplate(){{ let t=document.getElementById('msgTemplate').value; if(t) document.getElementById('msgText').value=t; }}
    function cleanPhone(p){{ return p.replace(/[^0-9]/g,''); }}
    function sendWhatsApp(){{ let s=document.getElementById('msgWorker'); let o=s.options[s.selectedIndex]; let phone=cleanPhone(o.dataset.phone); let msg=document.getElementById('msgText').value; if(!phone){{ alert('This worker has no phone number. Add it in Workers section.'); return; }} if(phone.startsWith('0')) phone='260'+phone.substring(1); if(!msg){{ alert('Type a message first'); return; }} window.open('https://wa.me/'+phone+'?text='+encodeURIComponent(msg),'_blank'); }}
    function sendEmail(){{ let s=document.getElementById('msgWorker'); let o=s.options[s.selectedIndex]; let email=o.dataset.email; let msg=document.getElementById('msgText').value; let name=o.value; if(!email){{ alert('This worker has no email. Add it in Workers section.'); return; }} window.open('mailto:'+email+'?subject='+encodeURIComponent('Message from BizTrack Africa - Boss')+'&body='+encodeURIComponent('Hi '+name+',\\n\\n'+msg+'\\n\\n- Boss, BizTrack Africa'),' _blank'); }}
    function saveInApp(){{ let s=document.getElementById('msgWorker'); document.getElementById('commentTo').value=s.value; document.getElementById('commentText').value=document.getElementById('msgText').value; document.getElementById('commentForm').submit(); }}
    updateContact();
    </script></div>

    <div class="card" id="journal"><h3>General Journal</h3>
    <div class="total-box"><div><small>DEBIT</small><b>{K(total_debit)}</b></div><div><small>CREDIT</small><b>{K(total_credit)}</b></div><div><small>BALANCE</small><b>{K(total_debit-total_credit)}</b></div></div>
    {journal_rows}
    <form action="/add_journal" method="post"><label>Account</label><select name="account"><option>Cash</option><option>Bank</option><option>Rent</option><option>Salaries</option><option>Transport</option><option>Stock / Purchases</option><option>Sales Revenue</option><option>Owner Drawings</option><option>Loan</option><option>Other Expenses</option></select><label>Date</label><input name="date" type="date" value="{today}" required><label>Description</label><input name="desc" placeholder="e.g. Paid shop rent" required><div class="two-col"><div><label>Debit</label><input name="debit" type="number" step="0.01" value="0" required></div><div><label>Credit</label><input name="credit" type="number" step="0.01" value="0" required></div></div><button>Add Journal Entry</button></form></div>

    <div class="card"><h3>Purchases Ledger</h3>
    <div class="total-box"><div><small>TOTAL</small><b>{K(total_purchases)}</b></div><div><small>PAID</small><b>{K(total_paid)}</b></div><div><small>OWING</small><b style="color:#FF7A7A">{K(total_owing)}</b></div></div>
    <table><tr><th>Date / Supplier</th><th>Item</th><th>Qty</th><th>Total</th><th>Status</th><th>Action</th></tr>{purchase_rows}</table>
    <form action="/add_purchase" method="post"><label>Supplier</label><input name="supplier" placeholder="Kamwala Wholesalers" required><label>Date</label><input name="date" type="date" value="{today}" required><label>Item</label><input name="item" placeholder="Sugar" required><div class="two-col"><div><label>Qty</label><input name="qty" id="pur_qty" type="number" required oninput="calcPur()"></div><div><label>Cost Each</label><input name="cost_each" id="pur_cost" type="number" step="0.01" required oninput="calcPur()"></div></div><div class="calc-box"><div><small>Total</small><b id="pur_total">K 0</b></div><div><small>Qty</small><b id="pur_qty_show">0</b></div><div><small>Cost</small><b id="pur_cost_show">K 0</b></div></div><label>Status</label><select name="status"><option>PAID</option><option>OWING</option></select><label>Shop</label><input name="shop" placeholder="Kitwe Main"><button class="gold">Add Purchase + To Stock</button></form><script>function calcPur(){{ let q=parseFloat(document.getElementById('pur_qty').value)||0; let c=parseFloat(document.getElementById('pur_cost').value)||0; document.getElementById('pur_total').innerText='K '+(q*c).toLocaleString('en-US'); document.getElementById('pur_qty_show').innerText=q.toLocaleString('en-US'); document.getElementById('pur_cost_show').innerText='K '+c.toLocaleString('en-US'); }}</script></div>

    <div class="card"><h3>Monthly Archive - Auto</h3><table><tr><th>Month</th><th>Days</th><th>Cash</th><th>Sales</th><th>Exp</th><th>Dmg</th><th>Profit</th></tr>{monthly_html}</table></div>

    <div class="card"><h3>Workers - Add Phone + Email For Messaging</h3><table><tr><th>Name</th><th>Phone / Email</th><th>Login</th><th>Action</th></tr>{workers_rows}</table><form action="/add_worker" method="post"><input name="name" placeholder="Worker Name" required><input name="shop" placeholder="Shop e.g. Kitwe Main" required><input name="phone" placeholder="Phone e.g. 0977 123 456 - for WhatsApp" required><input name="email" placeholder="Email e.g. ntembu@gmail.com - for Email" required><input name="username" placeholder="Username" required><input name="password" placeholder="Password" required><button>Add Worker</button></form><p style="font-size:11px;color:#9A9AB0">IMPORTANT: Phone must be Zambian like 0977... WhatsApp will auto convert to +260. Email must be real Gmail.</p></div>

    <div class="card" id="stock"><h3>Pro Stock Addition - Excel Style</h3><form action="/add_stock" method="post"><label>Item</label><input name="item" placeholder="Sugar" required><label>Shop</label><input name="shop" placeholder="Kitwe Main" required><label>Qty</label><input name="qty" id="p_qty" type="number" required oninput="calcStock()"><label>Order Price Each</label><input name="old_price" id="p_cost" type="number" step="0.01" required oninput="calcStock()"><label>Selling Price Each</label><input name="price" id="p_sell" type="number" step="0.01" required oninput="calcStock()"><div class="calc-box"><div><small>Total Cost</small><b id="t_cost">K 0</b></div><div><small>Total Selling</small><b id="t_sell">K 0</b></div><div><small>Profit</small><b id="t_profit" style="color:#00C48C">K 0</b></div></div><button>Add / Update Stock</button></form><script>function calcStock(){{ let q=parseFloat(document.getElementById('p_qty').value)||0; let c=parseFloat(document.getElementById('p_cost').value)||0; let s=parseFloat(document.getElementById('p_sell').value)||0; document.getElementById('t_cost').innerText='K '+(q*c).toLocaleString('en-US'); document.getElementById('t_sell').innerText='K '+(q*s).toLocaleString('en-US'); document.getElementById('t_profit').innerText='K '+((q*s)-(q*c)).toLocaleString('en-US'); }}</script><hr><h3>Edit Stock</h3><form action="/edit_stock" method="post"><input name="item" placeholder="Item to Edit" required><input name="qty" type="number" placeholder="New Total Qty" required><input name="price" placeholder="New Selling Price" required><input name="cost" placeholder="New Cost Price" required><button class="green">Save Edit</button></form></div>

    <div class="card"><h3>Inventory</h3><table><tr><th>Item</th><th>Qty</th><th>Cost</th><th>Total Cost</th><th>Sell</th><th>Total Sell</th><th>Profit</th><th>Action</th></tr>{stock_rows}</table><p style="color:#FF7A7A;font-size:12px">Low Stock ({len(low)}): {', '.join([f"{s['item']} ({s['qty']})" for s in low]) or 'All OK'}</p></div>
    <div class="card"><h3>Requests</h3>{req_html}</div>
    <div class="card"><h3>Send Comment (In-App)</h3><form action="/add_comment" method="post"><input name="to" placeholder="Worker Name" required><input name="text" placeholder="Message..." required><button>Send</button></form></div>
    </div>{NAV('home')}"""

@app.route("/add_journal", methods=["POST"])
def add_journal():
    d=load(); d["journals"].append({"date":request.form["date"],"account":request.form["account"],"desc":request.form["desc"],"debit":request.form["debit"],"credit":request.form["credit"]}); save(d); return redirect("/owner")
@app.route("/delete_journal/<int:idx>")
def delete_journal(idx):
    if session.get("role")!="owner": return redirect("/")
    d=load()
    if 0 <= idx < len(d["journals"]): del d["journals"][idx]
    save(d); return redirect("/owner")
@app.route("/add_purchase", methods=["POST"])
def add_purchase():
    d=load(); qty=int(request.form["qty"]); cost=float(request.form["cost_each"]); total=qty*cost; shop=request.form.get("shop","All")
    d["purchases"].append({"date":request.form["date"],"supplier":request.form["supplier"],"item":request.form["item"],"qty":str(qty),"cost_each":str(cost),"total":str(total),"status":request.form["status"],"shop":shop})
    s=find_stock(d, request.form["item"], shop)
    if s: s["qty"]=str(int(s["qty"])+qty); s["cost"]=str(cost)
    else: d["stock"].append({"item":request.form["item"],"qty":str(qty),"price":str(cost),"old_price":str(cost),"cost":str(cost),"shop":shop})
    d["journals"].append({"date":request.form["date"],"account":"Stock / Purchases","desc":f"Purchased {qty}x {request.form['item']} from {request.form['supplier']} - {request.form['status']}","debit":str(total),"credit":"0"})
    save(d); return redirect("/owner")
@app.route("/pay_purchase/<int:idx>")
def pay_purchase(idx):
    if session.get("role")!="owner": return redirect("/")
    d=load()
    if 0 <= idx < len(d["purchases"]): d["purchases"][idx]["status"]="PAID"
    save(d); return redirect("/owner")
@app.route("/delete_purchase/<int:idx>")
def delete_purchase(idx):
    if session.get("role")!="owner": return redirect("/")
    d=load()
    if 0 <= idx < len(d["purchases"]): del d["purchases"][idx]
    save(d); return redirect("/owner")
@app.route("/add_worker", methods=["POST"])
def add_worker():
    d=load(); d["workers"].append({"name":request.form["name"],"shop":request.form["shop"],"phone":request.form["phone"],"email":request.form.get("email",""),"username":request.form["username"],"password":request.form["password"]}); save(d); return redirect("/owner")
@app.route("/add_stock", methods=["POST"])
def add_stock():
    d=load(); item=request.form["item"]; shop=request.form.get("shop","All"); qty=int(request.form["qty"]); price=request.form["price"]; old=request.form["old_price"]
    s=find_stock(d,item,shop)
    if s: s["qty"]=str(int(s["qty"])+qty); s["price"]=price; s["old_price"]=old; s["cost"]=old; s["shop"]=shop
    else: d["stock"].append({"item":item,"qty":str(qty),"price":price,"old_price":old,"cost":old,"shop":shop})
    save(d); return redirect("/owner")
@app.route("/edit_stock", methods=["POST"])
def edit_stock():
    d=load(); s=find_stock(d, request.form["item"])
    if s: s["qty"]=request.form["qty"]; s["price"]=request.form["price"]; s["cost"]=request.form["cost"]; s["old_price"]=request.form["cost"]
    save(d); return redirect("/owner")
@app.route("/delete_stock/<item>")
def delete_stock(item):
    if session.get("role")!="owner": return redirect("/")
    d=load(); d["stock"]=[s for s in d["stock"] if s["item"].lower()!=item.lower()]; save(d); return redirect("/owner")
@app.route("/delete_worker/<username>")
def delete_worker(username):
    if session.get("role")!="owner": return redirect("/")
    d=load(); d["workers"]=[w for w in d["workers"] if w["username"]!=username]; save(d); return redirect("/owner")
@app.route("/delete_report/<int:idx>")
def delete_report(idx):
    if session.get("role")!="owner": return redirect("/")
    d=load()
    if 0 <= idx < len(d["reports"]): del d["reports"][idx]
    save(d); return redirect("/owner")
@app.route("/add_comment", methods=["POST"])
def add_comment():
    d=load(); d["comments"].append({"to":request.form["to"],"text":request.form["text"],"from":"Boss"}); save(d); return redirect("/owner")

@app.route("/worker", methods=["GET","POST"])
def worker():
    if session.get("role")!="worker": return redirect("/")
    d=load(); name=session["user"]; my_shop=session.get("w_shop","All")
    my_stock=[s for s in d["stock"] if s.get("shop","All")==my_shop or s.get("shop","All")=="All"]
    if request.method=="POST":
        rec_item=request.form.get("received_item","").strip(); rec_qty=int(request.form.get("received_qty") or 0)
        order_price=float(request.form.get("order_price") or 0); sell_price=request.form.get("selling_price","")
        total_cost=rec_qty*order_price; received_text="None"
        if rec_item and rec_qty>0:
            received_text=f"{rec_qty}x {rec_item} @ K{order_price} = K{total_cost} (Sell @ K{sell_price}) - Shop: {my_shop}"
            s=find_stock(d,rec_item,my_shop)
            if s:
                s["qty"]=str(int(s["qty"])+rec_qty)
                if sell_price: s["price"]=sell_price
                s["cost"]=str(order_price)
            else: d["stock"].append({"item":rec_item,"qty":str(rec_qty),"price":sell_price or str(order_price),"old_price":str(order_price),"cost":str(order_price),"shop":my_shop})
        d["reports"].append({"worker":name,"shop":my_shop,"date":str(date.today()),"cash":request.form["cash"],"sales":request.form["sales"],"expenses":request.form["expenses"],"damages":request.form["damages"],"received":received_text,"received_cost":str(total_cost),"sold":"-","sold_cost":"0"})
        save(d); return redirect("/worker")
    stock_rows="".join([f"<tr><td>{s['item']}</td><td>{int(s['qty']):,}</td><td>{K(s['price'])}</td><td>{K(int(s['qty'])*float(s['price']))}</td></tr>" for s in my_stock]) or "<tr><td colspan=4>No stock</td></tr>"
    my_comments=[c for c in d["comments"] if c["to"].lower()==name.lower()]
    comments_html="".join([f"<div class='txn'><div class='avatar'>B</div><div><b>Boss</b><small>{c['text']}</small></div></div>" for c in my_comments]) or "<p style='color:#9A9AB0'>No comments</p>"
    return f"""{STYLE}<div class="wrap">
    <div class="top"><div><small>Good evening</small><br><b>{name} • {my_shop}</b></div><div class="bell">🔔</div></div>
    <div class="balance"><small>Your Shop</small><h1>{my_shop}</h1><span class="pill">Worker Portal • View Only Stock</span></div>
    <div class="card"><h3>Your Stock - {my_shop}</h3><input id="searchBox" placeholder="Search product..." oninput="filterStock()"><table id="stockTable"><tr><th>Item</th><th>Qty</th><th>Price</th><th>Value</th></tr>{stock_rows}</table><script>function filterStock(){{ let q=document.getElementById('searchBox').value.toLowerCase(); let rows=document.querySelectorAll('#stockTable tr'); rows.forEach((r,i)=>{{ if(i==0) return; r.style.display=r.innerText.toLowerCase().includes(q)?'':'none'; }}); }}</script></div>
    <div class="card"><h3>Messages</h3>{comments_html}</div>
    <div class="card"><h3>Daily Report - Quick</h3><form method="post"><label>Cash (K)</label><input name="cash" required><label>Total Sales (K)</label><input name="sales" required><label>Expenses (K)</label><input name="expenses" required><label>Damages (K)</label><input name="damages" required><hr><h3>Goods Received Today</h3><input name="received_item" placeholder="Item e.g. Sugar"><input name="received_qty" type="number" placeholder="Qty"><input name="order_price" type="number" step="0.01" placeholder="Order Price Each"><input name="selling_price" type="number" step="0.01" placeholder="Selling Price Each"><button class="gold">Submit Report</button></form></div>
    <div class="card"><h3>Send Request</h3><form action="/add_request" method="post"><input name="text" placeholder="e.g. Stock low..." required><button>Send Request</button></form></div></div>{NAV('home')}"""

@app.route("/add_request", methods=["POST"])
def add_request():
    d=load(); d["requests"].append({"worker":session.get("user"),"text":request.form["text"],"date":str(date.today())}); save(d); return redirect("/worker")

if __name__=="__main__":
    app.run(debug=True)
