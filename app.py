import os, sqlite3, secrets
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import check_password_hash
app=Flask(__name__); app.secret_key=os.environ.get('SECRET_KEY','change-this-secret-before-deploying')
DB=os.environ.get('DATABASE_PATH','shop.db'); ADMIN=os.environ.get('ADMIN_USER','admin'); PASSWORD=os.environ.get('ADMIN_PASSWORD','ChangeMe123!')
PRODUCTS={1:{'name':'Red Bull','price':65,'description':'مشروب طاقة','image':'redbull.svg'},2:{'name':'Chipsy','price':15,'description':'شيبسي بطعم الجبنة','image':'chipsy.svg'},3:{'name':'Pepsi','price':20,'description':'بيبسي ساقع','image':'pepsi.svg'}}
def connect():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def init():
 with connect() as c: c.execute("CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY AUTOINCREMENT,customer TEXT NOT NULL,phone TEXT NOT NULL,address TEXT NOT NULL,items TEXT NOT NULL,total INTEGER NOT NULL,status TEXT NOT NULL DEFAULT 'جديد',created_at TEXT NOT NULL DEFAULT(datetime('now','localtime')))")
def admin_only(fn):
 @wraps(fn)
 def w(*a,**k): return fn(*a,**k) if session.get('admin') else redirect(url_for('login'))
 return w
@app.get('/')
def index(): return render_template('index.html',products=PRODUCTS)
@app.post('/order')
def order():
 d=request.get_json(silent=True) or {}; name=str(d.get('customer','')).strip(); phone=str(d.get('phone','')).strip(); address=str(d.get('address','')).strip(); cart=d.get('cart',{})
 if not name or not phone or not address or not isinstance(cart,dict) or not cart: return jsonify(ok=False,message='من فضلك كمّل بيانات الطلب.'),400
 lines=[]; total=0
 for k,v in cart.items():
  try: pid=int(k); qty=int(v)
  except: continue
  if pid not in PRODUCTS or not 1<=qty<=50: continue
  p=PRODUCTS[pid]; sub=p['price']*qty; total+=sub; lines.append(f"{p['name']} × {qty} = {sub} جنيه")
 if not lines: return jsonify(ok=False,message='السلة فاضية.'),400
 with connect() as c: cur=c.execute('INSERT INTO orders(customer,phone,address,items,total) VALUES(?,?,?,?,?)',(name[:100],phone[:30],address[:300],'\n'.join(lines),total)); oid=cur.lastrowid
 return jsonify(ok=True,message=f'طلبك رقم {oid} اتبعت بنجاح!')
@app.route('/admin/login',methods=['GET','POST'])
def login():
 if request.method=='POST':
  user=request.form.get('username',''); pw=request.form.get('password',''); h=os.environ.get('ADMIN_PASSWORD_HASH')
  valid=user==ADMIN and (check_password_hash(h,pw) if h else secrets.compare_digest(pw,PASSWORD))
  if valid: session.clear(); session['admin']=True; return redirect(url_for('dashboard'))
  flash('اسم المستخدم أو كلمة المرور غير صحيحة.')
 return render_template('login.html')
@app.post('/admin/logout')
def logout(): session.clear(); return redirect(url_for('login'))
@app.get('/admin')
@admin_only
def dashboard():
 with connect() as c: orders=c.execute('SELECT * FROM orders ORDER BY id DESC').fetchall()
 return render_template('admin.html',orders=orders)
@app.post('/admin/order/<int:oid>/status')
@admin_only
def status(oid):
 s=request.form.get('status','')
 if s in ['جديد','قيد التجهيز','تم التسليم','ملغي']:
  with connect() as c: c.execute('UPDATE orders SET status=? WHERE id=?',(s,oid))
  flash('تم تحديث حالة الطلب.')
 else: flash('حالة غير صالحة.')
 return redirect(url_for('dashboard'))
@app.get('/health')
def health(): return {'status':'ok'}
init()
if __name__=='__main__': app.run(host='0.0.0.0',port=int(os.environ.get('PORT',5000)),debug=False)
