import sqlite3,time,os,csv,argparse
from pathlib import Path
from flask import Flask,render_template,request,redirect,url_for,session,flash,abort,send_file
from werkzeug.security import generate_password_hash,check_password_hash
from werkzeug.utils import secure_filename
import secrets
app=Flask(__name__,instance_relative_config=True); app.secret_key=os.getenv('SECRET_KEY') or secrets.token_hex(32); app.config['MAX_CONTENT_LENGTH']=32*1024*1024; Path(app.instance_path).mkdir(exist_ok=True); UP=Path(app.instance_path)/'uploads'; UP.mkdir(exist_ok=True); DB=str(Path(app.instance_path)/'exam.sqlite3'); LOGIN_ATTEMPTS={}
QS=[('Praktiki','Python-da siyahının orta elementini tapan funksiya yazın.'),('Praktiki','SQLite tələbə cədvəli və sorğu nümunəsi göstərin.'),('Praktiki','İkili axtarış alqoritmini izah edin.'),('Praktiki','HTML formasından Flask serverinə məlumat göndərin.'),('Praktiki','Sətirdə sözlərin tezliyini hesablayın.'),('Praktiki','Git branch yaratmaq və birləşdirmək addımlarını yazın.'),('Praktiki','REST endpoint cavabını təsvir edin.'),('Nəzəri','Primary key və foreign key anlayışlarını izah edin.'),('Nəzəri','HTTP GET və POST fərqlərini yazın.'),('Nəzəri','XSS və CSRF-dən qorunma üsullarını sadalayın.')]
def db():
 c=sqlite3.connect(DB,timeout=15); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); c.execute('PRAGMA busy_timeout=15000'); c.execute('PRAGMA journal_mode=WAL'); return c
def init_db():
 c=db(); c.executescript('CREATE TABLE IF NOT EXISTS students(id INTEGER PRIMARY KEY,username TEXT UNIQUE,password TEXT,first_name TEXT,last_name TEXT,code TEXT,faculty TEXT);CREATE TABLE IF NOT EXISTS exams(id INTEGER PRIMARY KEY,title TEXT,duration INTEGER);CREATE TABLE IF NOT EXISTS questions(id INTEGER PRIMARY KEY,exam_id INTEGER,kind TEXT,content TEXT);CREATE TABLE IF NOT EXISTS sessions(id INTEGER PRIMARY KEY,student_id INTEGER,exam_id INTEGER,started REAL,expires REAL,status TEXT DEFAULT "active",rules INTEGER,UNIQUE(student_id,exam_id));CREATE TABLE IF NOT EXISTS answers(id INTEGER PRIMARY KEY,session_id INTEGER,question_id INTEGER,text TEXT,saved_at REAL,UNIQUE(session_id,question_id));CREATE TABLE IF NOT EXISTS bookmarks(session_id INTEGER,question_id INTEGER,PRIMARY KEY(session_id,question_id));CREATE TABLE IF NOT EXISTS attachments(id INTEGER PRIMARY KEY,answer_id INTEGER,filename TEXT,original_name TEXT,mime TEXT);')
 if not c.execute('SELECT 1 FROM exams').fetchone():
  e=c.execute('INSERT INTO exams(title,duration) VALUES(?,?)',('AzTU Təlim imtahanı',7200)).lastrowid; c.executemany('INSERT INTO questions(exam_id,kind,content) VALUES(?,?,?)',[(e,*q) for q in QS])
 else: c.execute('UPDATE exams SET duration=7200')
 c.execute('UPDATE sessions SET expires=started+7200 WHERE expires>started+7200')
 if not c.execute('SELECT 1 FROM students').fetchone(): c.execute('INSERT INTO students(username,password,first_name,last_name,code,faculty) VALUES(?,?,?,?,?,?)',('demo',generate_password_hash('Demo123!'),'Aysel','Məmmədova','DEMO-2026','İnformasiya texnologiyaları'))
 c.commit()
def seed_accounts(count, export=None):
 c=db(); rows=[]
 for i in range(count):
  code=f'DEMO-{int(time.time())%100000:05d}-{i+1:03d}'; password=secrets.token_urlsafe(9)
  c.execute('INSERT INTO students(username,password,first_name,last_name,code,faculty) VALUES(?,?,?,?,?,?)',(code,generate_password_hash(password),'Təlim','Tələbəsi',code,'İnformasiya texnologiyaları')); rows.append((code,password))
 c.commit(); c.close()
 if export:
  p=Path(export); p.parent.mkdir(parents=True,exist_ok=True)
  with p.open('w',newline='',encoding='utf-8') as f: w=csv.writer(f); w.writerow(['student_code','password']); w.writerows(rows)
 print(f'{len(rows)} synthetic account(s) created'+(f': {export}' if export else ''))
def auth(f):
 def w(*a,**k): return f(*a,**k) if session.get('student_id') else redirect(url_for('login'))
 w.__name__=f.__name__; return w
def ss(c): return c.execute('SELECT * FROM sessions WHERE id=? AND student_id=?',(session.get('sid'),session.get('student_id'))).fetchone()
@app.context_processor
def common():
 session.setdefault('csrf',secrets.token_urlsafe(24)); return {'csrf':session['csrf']}
def check_csrf():
 if not secrets.compare_digest(request.form.get('csrf',''),session.get('csrf','')): abort(400)
@app.route('/',methods=['GET','POST'])
def login():
 if request.method=='POST':
  check_csrf()
  key=request.remote_addr or 'local'; now=time.time(); LOGIN_ATTEMPTS.setdefault(key,[]); LOGIN_ATTEMPTS[key]=[x for x in LOGIN_ATTEMPTS[key] if now-x<300]
  if len(LOGIN_ATTEMPTS[key])>=5: flash('Çoxsaylı uğursuz cəhd. 5 dəqiqə sonra yenidən yoxlayın.'); return render_template('login.html'),429
  LOGIN_ATTEMPTS[key].append(now); u=db().execute('SELECT * FROM students WHERE username=?',(request.form.get('username','').strip(),)).fetchone()
  if u and check_password_hash(u['password'],request.form.get('password','')): session['student_id']=u['id']; return redirect(url_for('dashboard'))
  flash('İstifadəçi adı və ya şifrə yanlışdır.')
 return render_template('login.html')
@app.get('/logout')
def logout(): session.clear(); return redirect(url_for('login'))
@app.get('/dashboard')
@auth
def dashboard():
 c=db(); return render_template('dashboard.html',student=c.execute('SELECT * FROM students WHERE id=?',(session['student_id'],)).fetchone(),exam=c.execute('SELECT * FROM exams').fetchone())
@app.post('/start')
@auth
def start():
 check_csrf()
 c=db(); e=c.execute('SELECT * FROM exams').fetchone(); s=c.execute('SELECT * FROM sessions WHERE student_id=? AND exam_id=?',(session['student_id'],e['id'])).fetchone()
 if not s: c.execute('INSERT INTO sessions(student_id,exam_id,started,expires,rules) VALUES(?,?,?,?,1)',(session['student_id'],e['id'],time.time(),time.time()+e['duration']))
 c.commit(); session['sid']=c.execute('SELECT id FROM sessions WHERE student_id=? AND exam_id=?',(session['student_id'],e['id'])).fetchone()['id']; return redirect(url_for('questions'))
def data(c,s):
 q=c.execute('SELECT * FROM questions WHERE exam_id=? ORDER BY id',(s['exam_id'],)).fetchall(); a={x['question_id'] for x in c.execute('SELECT DISTINCT x.question_id FROM answers x LEFT JOIN attachments z ON z.answer_id=x.id WHERE x.session_id=? AND (length(trim(x.text))>0 OR z.id IS NOT NULL)',(s['id'],))}; b={x['question_id'] for x in c.execute('SELECT question_id FROM bookmarks WHERE session_id=?',(s['id'],))}; return q,a,b
@app.get('/questions')
@auth
def questions():
 c=db(); s=ss(c)
 if not s: return redirect(url_for('dashboard'))
 q,a,b=data(c,s); return render_template('questions.html',qs=q,saved=a,marks=b,ss=s)
@app.route('/question/<int:qid>',methods=['GET','POST'])
@auth
def question(qid):
 c=db(); s=ss(c)
 if not s: return redirect(url_for('dashboard'))
 q=c.execute('SELECT * FROM questions WHERE id=?',(qid,)).fetchone()
 if request.method=='POST':
  check_csrf()
  if s['status']!='active' or s['expires']<=time.time(): flash('İmtahan artıq aktiv deyil.'); return redirect(url_for('questions'))
  text=request.form.get('answer','').strip(); files=request.files.getlist('images'); valid=[]
  for f in files:
   if not f or not f.filename: continue
   if f.content_length and f.content_length>5*1024*1024: abort(400)
   if f.mimetype not in ('image/png','image/jpeg'): abort(400)
   head=f.stream.read(12); f.stream.seek(0)
   if not (head.startswith(b'\x89PNG') or head.startswith(b'\xff\xd8\xff')): abort(400)
   valid.append(f)
  c.execute('INSERT INTO answers(session_id,question_id,text,saved_at) VALUES(?,?,?,?) ON CONFLICT(session_id,question_id) DO UPDATE SET text=excluded.text,saved_at=excluded.saved_at',(s['id'],qid,text,time.time())); aid=c.execute('SELECT id FROM answers WHERE session_id=? AND question_id=?',(s['id'],qid)).fetchone()['id']
  keep={int(x) for x in request.form.getlist('keep_attachment') if x.isdigit()}
  old=c.execute('SELECT id,filename FROM attachments WHERE answer_id=?',(aid,)).fetchall()
  for item in old:
   if item['id'] not in keep:
    try: (UP/item['filename']).unlink(missing_ok=True)
    except OSError: pass
    c.execute('DELETE FROM attachments WHERE id=?',(item['id'],))
  for f in valid:
   name=secrets.token_hex(16)+('.png' if f.mimetype=='image/png' else '.jpg'); f.save(UP/name); c.execute('INSERT INTO attachments(answer_id,filename,original_name,mime) VALUES(?,?,?,?)',(aid,name,secure_filename(f.filename),f.mimetype))
  c.commit(); return redirect(url_for('question',qid=qid))
 a=c.execute('SELECT * FROM answers WHERE session_id=? AND question_id=?',(s['id'],qid)).fetchone()
 at=[] if a is None else c.execute('SELECT * FROM attachments WHERE answer_id=?',(a['id'],)).fetchall()
 ql,sv,bm=data(c,s); return render_template('question.html',q=q,answer='' if a is None else a['text'],attachments=at,ss=s,qs=ql,saved=sv,marks=bm)
@app.post('/bookmark/<int:qid>')
@auth
def bookmark(qid):
 check_csrf(); c=db(); s=ss(c)
 if not s or s['status']!='active' or s['expires']<=time.time(): abort(403)
 if not c.execute('SELECT 1 FROM questions WHERE id=? AND exam_id=?',(qid,s['exam_id'])).fetchone(): abort(404)
 x=c.execute('SELECT 1 FROM bookmarks WHERE session_id=? AND question_id=?',(s['id'],qid)).fetchone(); c.execute('DELETE FROM bookmarks WHERE session_id=? AND question_id=?',(s['id'],qid)) if x else c.execute('INSERT INTO bookmarks VALUES(?,?)',(s['id'],qid)); c.commit(); return redirect(request.referrer or url_for('questions'))
@app.post('/finish')
@auth
def finish():
 check_csrf(); c=db(); s=ss(c)
 if not s or s['status']!='active': abort(403)
 c.execute('UPDATE sessions SET status="completed" WHERE id=? AND student_id=?',(s['id'],session['student_id'])); c.commit(); return render_template('result.html')
@app.get('/attachment/<int:aid>')
@auth
def attachment(aid):
 c=db(); row=c.execute('SELECT a.filename FROM attachments a JOIN answers x ON x.id=a.answer_id JOIN sessions s ON s.id=x.session_id WHERE a.id=? AND s.student_id=?',(aid,session['student_id'])).fetchone()
 if not row: abort(404)
 return send_file(UP/row['filename'])
if __name__=='__main__':
 parser=argparse.ArgumentParser(); sub=parser.add_subparsers(dest='cmd'); seed=sub.add_parser('seed'); seed.add_argument('--count',type=int,default=5); seed.add_argument('--csv'); args=parser.parse_args(); init_db()
 if args.cmd=='seed': seed_accounts(max(1,min(args.count,500)),args.csv)
 else: app.run(host='127.0.0.1',port=5000)
