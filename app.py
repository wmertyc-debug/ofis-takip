from flask import Flask, render_template_string, request, redirect, session, flash
import sqlite3
import os
from datetime import datetime, timedelta
from functools import wraps
from hashlib import sha256

app = Flask(__name__)
app.secret_key = 'ofis-yonetim-2024'
app.config['TEMPLATES_AUTO_RELOAD'] = True
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0
DB = os.path.join(os.path.dirname(__file__), 'ofis.db')

EKIPLER = ['A EKİBİ', 'B EKİBİ', 'C EKİBİ', 'D EKİBİ']
KULLANICILAR = {
    'ekip_a': {'sifre': sha256('ekipa123'.encode()).hexdigest(), 'rol': 'lider', 'ekip': 'A EKİBİ', 'ad': 'A Ekibi Lideri'},
    'ekip_b': {'sifre': sha256('ekipb123'.encode()).hexdigest(), 'rol': 'lider', 'ekip': 'B EKİBİ', 'ad': 'B Ekibi Lideri'},
    'ekip_c': {'sifre': sha256('ekipc123'.encode()).hexdigest(), 'rol': 'lider', 'ekip': 'C EKİBİ', 'ad': 'C Ekibi Lideri'},
    'ekip_d': {'sifre': sha256('ekipd123'.encode()).hexdigest(), 'rol': 'lider', 'ekip': 'D EKİBİ', 'ad': 'D Ekibi Lideri'},
    'sef':    {'sifre': sha256('sef123'.encode()).hexdigest(), 'rol': 'sef', 'ekip': None, 'ad': 'Sef'},
}


@app.after_request
def no_cache(r):
    r.headers['Cache-Control'] = 'no-store'
    return r


def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c


def init():
    c = db()
    c.executescript('''
        CREATE TABLE IF NOT EXISTS personel(id INTEGER PRIMARY KEY AUTOINCREMENT, ad TEXT, ekip TEXT, aktif INT DEFAULT 1);
        CREATE TABLE IF NOT EXISTS kayit(id INTEGER PRIMARY KEY AUTOINCREMENT, pid INT, tarih DATE, tur TEXT, saat TEXT, bitis TEXT, hedef TEXT, not_ TEXT, FOREIGN KEY(pid) REFERENCES personel(id));
    ''')
    c.commit()
    c.close()
    # 3 ay temizlik
    c = db()
    c.execute('DELETE FROM kayit WHERE tarih < ?', ((datetime.now() - timedelta(days=90)).strftime('%Y-%m-%d'),))
    c.commit()
    c.close()


def auth(f):
    @wraps(f)
    def w(*a, **k):
        if 'user' not in session:
            return redirect('/')
        return f(*a, **k)
    return w


HTML = '''
<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Ofis Takip</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:#f0f2f5;color:#1a1a2e}
/* NAV */
nav{background:#1a1a2e;color:#fff;padding:12px 24px;display:flex;justify-content:space-between;align-items:center;position:sticky;top:0;z-index:99}
nav a{color:#a0a0c0;text-decoration:none;margin-right:16px;font-size:14px}
nav a:hover{color:#fff}
nav .brand{color:#fff;font-weight:700;font-size:18px;margin-right:24px}
nav .right{display:flex;align-items:center;gap:12px;font-size:14px}
nav .right span{color:#a0a0c0}
.logout{background:#e63946;color:#fff;border:none;padding:4px 12px;border-radius:4px;cursor:pointer;font-size:13px}
/* CONTAINER */
.wrap{max-width:1100px;margin:20px auto;padding:0 20px;display:flex;gap:20px}
/* SOL PANEL */
.left{width:280px;flex-shrink:0}
.left h3{font-size:16px;margin-bottom:12px;color:#333}
.add-form{display:flex;gap:6px;margin-bottom:16px}
.add-form input{flex:1;padding:6px 10px;border:1px solid #ccc;border-radius:6px;font-size:13px}
.add-form button{background:#4361ee;color:#fff;border:none;padding:6px 12px;border-radius:6px;cursor:pointer;font-size:13px;white-space:nowrap}
.plist{list-style:none}
.plist li{display:flex;align-items:center;padding:10px 12px;margin-bottom:4px;border-radius:8px;cursor:pointer;transition:all .15s;border:1px solid transparent;font-size:14px}
.plist li:hover{background:#e8eaf6}
.plist li.active{background:#4361ee;color:#fff;border-color:#3451de}
.plist li .arrow{margin-right:10px;font-size:10px;transition:transform .2s;color:#999}
.plist li.active .arrow{color:#fff;transform:rotate(90deg)}
.plist li .name{flex:1;font-weight:500}
.plist li .cnt{font-size:11px;background:rgba(67,97,238,.15);color:#4361ee;padding:2px 7px;border-radius:8px;font-weight:600}
.plist li.active .cnt{background:rgba(255,255,255,.25);color:#fff}
.plist li .del{background:none;border:none;color:#e63946;cursor:pointer;font-size:14px;padding:0 4px;display:none}
.plist li:hover .del{display:block}
.plist li.active .del{display:block;color:#ffb3b3}
/* SAG PANEL */
.right-panel{flex:1;min-width:0}
.card{background:#fff;border-radius:12px;padding:24px;box-shadow:0 1px 4px rgba(0,0,0,.06)}
.card h3{font-size:18px;margin-bottom:16px;color:#1a1a2e}
.no-select{color:#999;text-align:center;padding:60px 0;font-size:15px}
/* FORM */
.kform{display:flex;gap:10px;flex-wrap:wrap;align-items:flex-end;margin-bottom:20px;padding-bottom:16px;border-bottom:1px solid #eee}
.kform .fg{display:flex;flex-direction:column;gap:4px}
.kform label{font-size:12px;font-weight:600;color:#666}
.kform select,.kform input[type=time],.kform input[type=text]{padding:6px 10px;border:1px solid #ccc;border-radius:6px;font-size:13px}
.kform button{background:#2ec4b6;color:#fff;border:none;padding:8px 16px;border-radius:6px;cursor:pointer;font-size:13px;font-weight:600;align-self:flex-end}
/* TABLE */
table{width:100%;border-collapse:collapse;font-size:13px}
th{text-align:left;padding:8px 10px;background:#f8f9fa;font-size:11px;text-transform:uppercase;color:#666;border-bottom:2px solid #e9ecef}
td{padding:8px 10px;border-bottom:1px solid #f0f2f5}
tr:hover{background:#fafbfc}
.tag{display:inline-block;padding:2px 8px;border-radius:10px;font-size:11px;font-weight:600}
.tag-mola{background:#dbeafe;color:#1e40af}
.tag-yemek{background:#d1fae5;color:#065f46}
.tag-yer{background:#ffedd5;color:#9a3412}
.sdel{background:#e63946;color:#fff;border:none;padding:2px 8px;border-radius:4px;cursor:pointer;font-size:11px}
/* DATE */
.date-bar{display:flex;align-items:center;gap:10px;margin-bottom:16px}
.date-bar input{padding:6px 10px;border:1px solid #ccc;border-radius:6px;font-size:14px}
.date-bar a{font-size:13px;color:#4361ee;text-decoration:none}
/* ALERT */
.alert{padding:10px 16px;border-radius:6px;margin-bottom:12px;font-size:13px}
.alert-s{background:#d4edda;color:#155724}
.alert-e{background:#f8d7da;color:#721c24}
/* LOGIN */
.login-wrap{display:flex;justify-content:center;align-items:center;min-height:100vh;background:linear-gradient(135deg,#1a1a2e,#16213e)}
.login-box{background:#fff;padding:40px;border-radius:16px;width:400px;box-shadow:0 20px 60px rgba(0,0,0,.3)}
.login-box h1{text-align:center;margin-bottom:24px;font-size:22px}
.login-box .fg{margin-bottom:14px}
.login-box label{display:block;font-weight:600;font-size:13px;margin-bottom:4px;color:#444}
.login-box input{width:100%;padding:8px 12px;border:1px solid #ddd;border-radius:6px;font-size:14px}
.login-box button{width:100%;padding:10px;background:#4361ee;color:#fff;border:none;border-radius:6px;font-size:15px;font-weight:600;cursor:pointer}
.login-box .help{margin-top:20px;border-top:1px solid #eee;padding-top:14px;font-size:12px;color:#888}
.login-box .help table{width:100%;margin-top:6px}
.login-box .help td{padding:3px 6px}
/* EKIP TABS */
.etabs{display:flex;gap:8px;margin-bottom:16px}
.etabs a{padding:6px 14px;border-radius:6px;font-size:13px;text-decoration:none;color:#666;background:#f0f2f5;font-weight:500}
.etabs a.act{background:#4361ee;color:#fff}
/* RESPONSIVE */
@media(max-width:768px){.wrap{flex-direction:column}.left{width:100%}}
</style>
</head>
<body>
{% if session.get('user') %}
<nav>
  <div><span class="brand">Ofis Takip</span><a href="/panel">Panel</a><a href="/rapor">Rapor</a></div>
  <div class="right"><span>{{ session.ad }}{% if session.ekip %} - {{ session.ekip }}{% endif %}</span><a href="/cikis"><button class="logout">Cikis</button></a></div>
</nav>
{% endif %}
{% block content %}{% endblock %}
</body>
</html>
'''

LOGIN_HTML = '''
{% extends "base" %}
{% block content %}
<div class="login-wrap">
  <div class="login-box">
    <h1>Ofis Takip Sistemi</h1>
    {% for c,m in get_flashed_messages(with_categories=true) %}<div class="alert alert-e">{{m}}</div>{% endfor %}
    <form method="POST">
      <div class="fg"><label>Kullanici Adi</label><input name="user" required placeholder="ornek: ekip_a"></div>
      <div class="fg"><label>Sifre</label><input name="pw" type="password" required></div>
      <button type="submit">Giris Yap</button>
    </form>
    <div class="help">
      <b>Giris bilgileri:</b>
      <table>
        <tr><td>ekip_a / ekipa123</td><td>A Ekibi</td></tr>
        <tr><td>ekip_b / ekipb123</td><td>B Ekibi</td></tr>
        <tr><td>ekip_c / ekipc123</td><td>C Ekibi</td></tr>
        <tr><td>ekip_d / ekipd123</td><td>D Ekibi</td></tr>
        <tr><td>sef / sef123</td><td>Tum Ekipler</td></tr>
      </table>
    </div>
  </div>
</div>
{% endblock %}
'''

PANEL_HTML = '''
{% extends "base" %}
{% block content %}
<div style="padding:16px 24px">
  {% for c,m in get_flashed_messages(with_categories=true) %}<div class="alert alert-{{c}}">{{m}}</div>{% endfor %}
  <div class="date-bar">
    <strong style="font-size:18px">Gunluk Takip</strong>
    <form method="GET" style="display:flex;gap:8px;align-items:center;margin-left:auto">
      <input type="date" name="tarih" value="{{tarih}}" onchange="this.form.submit()">
      {% if tarih != bugun %}<a href="/panel">Bugune Don</a>{% endif %}
    </form>
  </div>

  {% if session.rol == 'sef' %}
  <div class="etabs">
    {% for e in ekipler %}
    <a href="/panel?tarih={{tarih}}&ekip={{e}}" class="{% if aktif_ekip==e %}act{% endif %}">{{e}}</a>
    {% endfor %}
  </div>
  {% endif %}

  <div class="wrap">
    <!-- SOL: PERSONEL LISTESI -->
    <div class="left">
      <h3>{{aktif_ekip}} Personelleri</h3>
      <form method="POST" action="/personel-ekle" class="add-form">
        <input type="hidden" name="ekip" value="{{aktif_ekip}}">
        <input name="ad" placeholder="Yeni personel adi" required>
        <button type="submit">Ekle</button>
      </form>
      <ul class="plist">
        {% for p in personeller %}
        <li class="{% if secili == p.id %}active{% endif %}" onclick="window.location='/panel?tarih={{tarih}}&ekip={{aktif_ekip}}&pid={{p.id}}'">
          <span class="arrow">&#9654;</span>
          <span class="name">{{p.ad}}</span>
          {% if kayit_sayilari.get(p.id, 0) > 0 %}<span class="cnt">{{kayit_sayilari[p.id]}}</span>{% endif %}
          <form method="POST" action="/personel-sil/{{p.id}}" onclick="event.stopPropagation()" onsubmit="return confirm('{{p.ad}} silinsin mi?')" style="display:inline">
            <button type="submit" class="del">&times;</button>
          </form>
        </li>
        {% endfor %}
        {% if not personeller %}<li style="color:#999;cursor:default">Henuz personel yok</li>{% endif %}
      </ul>
    </div>

    <!-- SAG: DETAY -->
    <div class="right-panel">
      {% if secili and secili_ad %}
      <div class="card">
        <h3>{{secili_ad}}</h3>

        <form method="POST" action="/kayit-ekle" class="kform">
          <input type="hidden" name="tarih" value="{{tarih}}">
          <input type="hidden" name="personel_id" value="{{secili}}">
          <input type="hidden" name="ekip" value="{{aktif_ekip}}">
          <div class="fg">
            <label>Tur</label>
            <select name="tur" id="turSec" onchange="document.getElementById('hedefDiv').style.display=this.value==='yer_degisikligi'?'flex':'none'" required>
              <option value="">Secin</option>
              <option value="mola">Mola</option>
              <option value="yemek">Yemek Molasi</option>
              <option value="yer_degisikligi">Yer Degisikligi</option>
            </select>
          </div>
          <div class="fg"><label>Baslangic</label><input type="time" name="saat" required></div>
          <div class="fg"><label>Bitis</label><input type="time" name="bitis_saat"></div>
          <div class="fg" id="hedefDiv" style="display:none"><label>Hedef Birim</label><input type="text" name="hedef_birim" placeholder="Hangi birim?"></div>
          <div class="fg"><label>Not</label><input type="text" name="notlar" placeholder="Ek not"></div>
          <button type="submit">Kaydet</button>
        </form>

        {% if kayitlar %}
        <table>
          <thead><tr><th>Tur</th><th>Baslangic</th><th>Bitis</th><th>Hedef</th><th>Not</th><th></th></tr></thead>
          <tbody>
          {% for k in kayitlar %}
          <tr>
            <td>{% if k.tur=='mola' %}<span class="tag tag-mola">Mola</span>{% elif k.tur=='yemek' %}<span class="tag tag-yemek">Yemek</span>{% elif k.tur=='yer_degisikligi' %}<span class="tag tag-yer">Yer Deg.</span>{% endif %}</td>
            <td>{{k.saat}}</td><td>{{k.bitis or '-'}}</td><td>{{k.hedef or '-'}}</td><td>{{k.not_ or '-'}}</td>
            <td><form method="POST" action="/kayit-sil/{{k.id}}" style="display:inline" onsubmit="return confirm('Silinsin mi?')"><input type="hidden" name="tarih" value="{{tarih}}"><input type="hidden" name="ekip" value="{{aktif_ekip}}"><input type="hidden" name="pid" value="{{secili}}"><button class="sdel">Sil</button></form></td>
          </tr>
          {% endfor %}
          </tbody>
        </table>
        {% else %}
        <p style="color:#999;font-size:13px;margin-top:8px">Bu tarihte kayit yok.</p>
        {% endif %}
      </div>
      {% else %}
      <div class="card">
        <div class="no-select">Detay gormek icin soldan bir personel secin</div>
      </div>
      {% endif %}
    </div>
  </div>
</div>
{% endblock %}
'''

RAPOR_HTML = '''
{% extends "base" %}
{% block content %}
<div style="padding:20px 24px;max-width:1100px;margin:0 auto">
  {% for c,m in get_flashed_messages(with_categories=true) %}<div class="alert alert-{{c}}">{{m}}</div>{% endfor %}
  <h2 style="font-size:20px;margin-bottom:16px">Rapor</h2>
  <div class="card" style="margin-bottom:20px;padding:16px">
    <form method="GET" style="display:flex;gap:12px;align-items:center;flex-wrap:wrap">
      <label style="font-size:13px;font-weight:600">Baslangic:</label><input type="date" name="bas" value="{{bas}}" style="padding:6px 10px;border:1px solid #ccc;border-radius:6px">
      <label style="font-size:13px;font-weight:600">Bitis:</label><input type="date" name="bit" value="{{bit}}" style="padding:6px 10px;border:1px solid #ccc;border-radius:6px">
      {% if session.rol == 'sef' %}
      <label style="font-size:13px;font-weight:600">Ekip:</label>
      <select name="ekip" style="padding:6px 10px;border:1px solid #ccc;border-radius:6px"><option value="">Tumu</option>{% for e in ekipler %}<option value="{{e}}" {%if ef==e%}selected{%endif%}>{{e}}</option>{% endfor %}</select>
      {% endif %}
      <button type="submit" style="background:#4361ee;color:#fff;border:none;padding:8px 16px;border-radius:6px;cursor:pointer;font-size:13px">Filtrele</button>
    </form>
  </div>
  {% if ozet %}
  <div style="display:flex;gap:14px;margin-bottom:20px;flex-wrap:wrap">
    {% for t,s in ozet.items() %}
    <div class="card" style="text-align:center;flex:1;min-width:120px;padding:16px">
      <div style="font-size:28px;font-weight:700;color:#4361ee">{{s}}</div>
      <div style="font-size:12px;color:#666">{% if t=='mola' %}Mola{% elif t=='yemek' %}Yemek{% elif t=='yer_degisikligi' %}Yer Deg.{% else %}{{t}}{% endif %}</div>
    </div>
    {% endfor %}
    <div class="card" style="text-align:center;flex:1;min-width:120px;padding:16px">
      <div style="font-size:28px;font-weight:700;color:#4361ee">{{toplam}}</div>
      <div style="font-size:12px;color:#666">Toplam</div>
    </div>
  </div>
  {% endif %}
  <div class="card">
  {% if rows %}
  <table>
    <thead><tr><th>Tarih</th><th>Ekip</th><th>Personel</th><th>Tur</th><th>Baslangic</th><th>Bitis</th><th>Hedef</th><th>Not</th></tr></thead>
    <tbody>
    {% for r in rows %}
    <tr>
      <td>{{r.tarih}}</td><td>{{r.ekip}}</td><td><b>{{r.ad}}</b></td>
      <td>{% if r.tur=='mola' %}<span class="tag tag-mola">Mola</span>{% elif r.tur=='yemek' %}<span class="tag tag-yemek">Yemek</span>{% elif r.tur=='yer_degisikligi' %}<span class="tag tag-yer">Yer Deg.</span>{% endif %}</td>
      <td>{{r.saat}}</td><td>{{r.bitis or '-'}}</td><td>{{r.hedef or '-'}}</td><td>{{r.not_ or '-'}}</td>
    </tr>
    {% endfor %}
    </tbody>
  </table>
  {% else %}<p style="color:#999;text-align:center;padding:24px">Kayit bulunamadi.</p>{% endif %}
  </div>
</div>
{% endblock %}
'''


@app.route('/', methods=['GET', 'POST'])
def giris():
    if request.method == 'POST':
        u = request.form.get('user', '').strip()
        p = sha256(request.form.get('pw', '').encode()).hexdigest()
        k = KULLANICILAR.get(u)
        if k and k['sifre'] == p:
            session['user'] = u
            session['rol'] = k['rol']
            session['ekip'] = k['ekip']
            session['ad'] = k['ad']
            return redirect('/panel')
        flash('Hatali giris!', 'e')
    return render_template_string(LOGIN_HTML, base=HTML)


@app.route('/cikis')
def cikis():
    session.clear()
    return redirect('/')


@app.route('/panel')
@auth
def panel():
    tarih = request.args.get('tarih', datetime.now().strftime('%Y-%m-%d'))
    bugun = datetime.now().strftime('%Y-%m-%d')

    if session['rol'] == 'sef':
        aktif_ekip = request.args.get('ekip', EKIPLER[0])
    else:
        aktif_ekip = session['ekip']

    secili = request.args.get('pid', type=int)
    c = db()
    personeller = c.execute('SELECT * FROM personel WHERE ekip=? AND aktif=1 ORDER BY ad', (aktif_ekip,)).fetchall()

    # kayit sayilari
    kayit_sayilari = {}
    for p in personeller:
        cnt = c.execute('SELECT COUNT(*) as c FROM kayit WHERE pid=? AND tarih=?', (p['id'], tarih)).fetchone()['c']
        if cnt > 0:
            kayit_sayilari[p['id']] = cnt

    # secili personel kayitlari
    kayitlar = []
    secili_ad = None
    if secili:
        sp = c.execute('SELECT * FROM personel WHERE id=?', (secili,)).fetchone()
        if sp:
            secili_ad = sp['ad']
            kayitlar = c.execute('SELECT * FROM kayit WHERE pid=? AND tarih=? ORDER BY saat DESC', (secili, tarih)).fetchall()
    c.close()

    return render_template_string(PANEL_HTML, base=HTML,
        tarih=tarih, bugun=bugun, aktif_ekip=aktif_ekip, ekipler=EKIPLER,
        personeller=personeller, secili=secili, secili_ad=secili_ad,
        kayitlar=kayitlar, kayit_sayilari=kayit_sayilari)


@app.route('/personel-ekle', methods=['POST'])
@auth
def personel_ekle():
    ad = request.form.get('ad', '').strip()
    ekip = request.form.get('ekip', '')
    if ad and ekip in EKIPLER:
        c = db()
        c.execute('INSERT INTO personel(ad,ekip) VALUES(?,?)', (ad, ekip))
        c.commit()
        c.close()
        flash(f'{ad} eklendi.', 's')
    return redirect(f'/panel?ekip={ekip}')


@app.route('/personel-sil/<int:pid>', methods=['POST'])
@auth
def personel_sil(pid):
    c = db()
    p = c.execute('SELECT * FROM personel WHERE id=?', (pid,)).fetchone()
    if p:
        c.execute('UPDATE personel SET aktif=0 WHERE id=?', (pid,))
        c.commit()
        flash(f'{p["ad"]} silindi.', 's')
    c.close()
    return redirect('/panel')


@app.route('/kayit-ekle', methods=['POST'])
@auth
def kayit_ekle():
    pid = request.form.get('personel_id', type=int)
    tarih = request.form.get('tarih')
    tur = request.form.get('tur')
    saat = request.form.get('saat')
    bitis = request.form.get('bitis_saat') or None
    hedef = request.form.get('hedef_birim') or None
    not_ = request.form.get('notlar') or None
    ekip = request.form.get('ekip', '')
    if pid and tur and saat:
        c = db()
        c.execute('INSERT INTO kayit(pid,tarih,tur,saat,bitis,hedef,not_) VALUES(?,?,?,?,?,?,?)',
                  (pid, tarih, tur, saat, bitis, hedef, not_))
        c.commit()
        c.close()
        flash('Kayit eklendi.', 's')
    return redirect(f'/panel?tarih={tarih}&ekip={ekip}&pid={pid}')


@app.route('/kayit-sil/<int:kid>', methods=['POST'])
@auth
def kayit_sil(kid):
    tarih = request.form.get('tarih')
    ekip = request.form.get('ekip', '')
    pid = request.form.get('pid', '')
    c = db()
    c.execute('DELETE FROM kayit WHERE id=?', (kid,))
    c.commit()
    c.close()
    flash('Silindi.', 's')
    return redirect(f'/panel?tarih={tarih}&ekip={ekip}&pid={pid}')


@app.route('/rapor')
@auth
def rapor():
    bas = request.args.get('bas', (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d'))
    bit = request.args.get('bit', datetime.now().strftime('%Y-%m-%d'))
    ef = request.args.get('ekip', '')
    c = db()
    if session['rol'] == 'sef' and ef:
        rows = c.execute('SELECT k.*,p.ad,p.ekip FROM kayit k JOIN personel p ON k.pid=p.id WHERE k.tarih BETWEEN ? AND ? AND p.ekip=? ORDER BY k.tarih DESC,k.saat DESC', (bas, bit, ef)).fetchall()
    elif session['rol'] == 'sef':
        rows = c.execute('SELECT k.*,p.ad,p.ekip FROM kayit k JOIN personel p ON k.pid=p.id WHERE k.tarih BETWEEN ? AND ? ORDER BY k.tarih DESC,k.saat DESC', (bas, bit)).fetchall()
    else:
        rows = c.execute('SELECT k.*,p.ad,p.ekip FROM kayit k JOIN personel p ON k.pid=p.id WHERE k.tarih BETWEEN ? AND ? AND p.ekip=? ORDER BY k.tarih DESC,k.saat DESC', (bas, bit, session['ekip'])).fetchall()
    c.close()
    ozet = {}
    for r in rows:
        ozet[r['tur']] = ozet.get(r['tur'], 0) + 1
    return render_template_string(RAPOR_HTML, base=HTML, bas=bas, bit=bit, ef=ef, ekipler=EKIPLER, rows=rows, ozet=ozet, toplam=len(rows))


# Jinja base template
@app.context_processor
def base_tmpl():
    return {}

app.jinja_env.globals['base'] = HTML

# override get_template to support extends "base"
from jinja2 import BaseLoader, TemplateNotFound
class InlineLoader(BaseLoader):
    def get_source(self, environment, template):
        if template == 'base':
            return HTML, None, lambda: True
        raise TemplateNotFound(template)

app.jinja_loader = InlineLoader()

init()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5050))
    app.run(host='0.0.0.0', port=port)
