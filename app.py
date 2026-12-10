import os, sqlite3, json, secrets, csv, io, re, smtplib
from datetime import datetime
from email.message import EmailMessage
from flask import Flask, request, session, redirect, url_for, render_template_string, abort, flash, Response
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
app=Flask(__name__)
app.secret_key=os.environ.get('SECRET_KEY') or secrets.token_hex(32)
app.config.update(MAX_CONTENT_LENGTH=8*1024*1024, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax')
ROOT=os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(ROOT,'static','uploads'),exist_ok=True)
def db():
 c=sqlite3.connect(os.environ.get('DATABASE',os.path.join(ROOT,'eventhub.db')),timeout=15); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); return c
with db() as c:
 c.executescript('''CREATE TABLE IF NOT EXISTS org(id INTEGER PRIMARY KEY,name TEXT,email TEXT UNIQUE,phone TEXT,password TEXT,logo TEXT,description TEXT); CREATE TABLE IF NOT EXISTS event(id INTEGER PRIMARY KEY,org_id INTEGER REFERENCES org(id),slug TEXT UNIQUE,name TEXT,details TEXT,config TEXT,published INTEGER DEFAULT 0,closed INTEGER DEFAULT 0); CREATE TABLE IF NOT EXISTS registration(id TEXT PRIMARY KEY,event_id INTEGER REFERENCES event(id) ON DELETE CASCADE,ticket TEXT,answers TEXT,created TEXT);''')
@app.before_request
def csrf():
 if 'csrf' not in session: session['csrf']=secrets.token_hex(24)
 if request.method=='POST' and not secrets.compare_digest(session['csrf'],request.form.get('csrf','')): abort(400,'Invalid form token')
def upload(key):
 f=request.files.get(key)
 if not f or not f.filename:return ''
 ext=secure_filename(f.filename).rsplit('.',1)[-1].lower()
 if ext not in ('png','jpg','jpeg','webp','gif'):abort(400,'Unsupported image')
 name=secrets.token_hex(12)+'.'+ext; f.save(os.path.join(ROOT,'static','uploads',name));return '/static/uploads/'+name
BASE='''<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"><title>EventHub</title><link rel="stylesheet" href="/static/style.css"></head><body class="{% if request.path in ['/login','/signup'] %}auth{% elif session.get('org') and not request.path.startswith('/event/') and not request.path.startswith('/preview/') %}workspace{% endif %}"><nav><a href="/">✳ eventhub.</a><span>{% if session.get('org') %}<a href="/">Overview</a><a class="button" href="/new">+ Create event</a><form action="/logout" method="post" class="inline"><input type="hidden" name="csrf" value="{{session.csrf}}"><button>Logout</button></form>{% else %}<a href="/login">Sign in</a><a class="button" href="/signup">Get started</a>{% endif %}</span></nav>{% if session.get('org') and not request.path.startswith('/event/') and not request.path.startswith('/preview/') %}<aside><small>WORKSPACE</small><a href="/">▦ Overview</a><a href="/new">＋ Create event</a></aside>{% endif %}<main>{% for m in get_flashed_messages() %}<p class="notice">{{m}}</p>{% endfor %}BODY</main><footer>EventHub · Make every gathering count.</footer></body></html>'''
def page(body,**kw):return render_template_string(BASE.replace('BODY',body),**kw)
TOKEN='<input type="hidden" name="csrf" value="{{session.csrf}}">'
def owner(i):
 with db() as c:r=c.execute('SELECT * FROM event WHERE id=? AND org_id=?',(i,session.get('org'))).fetchone()
 if not r:abort(404)
 return r
def require():
 if not session.get('org'):abort(403)
def decode(r):return json.loads(r['details']),json.loads(r['config'])
@app.route('/signup',methods=['GET','POST'])
def signup():
 if request.method=='POST':
  f=request.form
  if not f.get('name','').strip() or not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',f.get('email','')) or len(f.get('password',''))<8 or not re.fullmatch(r'[+\d ()-]{7,20}',f.get('phone','')):abort(400,'Invalid account details')
  try:
   with db() as c: i=c.execute('INSERT INTO org(name,email,phone,password,logo,description) VALUES(?,?,?,?,?,?)',(f['name'],f['email'].lower(),f['phone'],generate_password_hash(f['password']),upload('logo'),f.get('description',''))).lastrowid
  except sqlite3.IntegrityError:flash('Email already registered');return redirect('/signup')
  session.clear();session['org']=i;return redirect('/')
 return page('<small>START YOUR WORKSPACE</small><h1>Create your account.</h1><p>Set up your organization to get started.</p><form method="post" enctype="multipart/form-data">'+TOKEN+'''<label>Organization name<input name="name" required></label><label>Email<input type="email" name="email" required></label><label>Phone<input name="phone" required></label><label>Password<input type="password" minlength="8" name="password" required></label><label>Logo<input type="file" name="logo" accept="image/*"></label><label>Description<textarea name="description"></textarea></label><button>Create account</button></form><p>Already registered? <a href="/login">Sign in</a></p>''')
@app.route('/login',methods=['GET','POST'])
def login():
 if request.method=='POST':
  with db() as c:r=c.execute('SELECT * FROM org WHERE email=?',(request.form.get('email','').lower(),)).fetchone()
  if r and check_password_hash(r['password'],request.form.get('password','')):session.clear();session['org']=r['id'];return redirect('/')
  flash('Incorrect email or password. Create an account first if you are new.')
 return page('<small>ORGANIZER PORTAL</small><h1>Welcome back.</h1><p>Sign in to manage your events.</p><form method="post">'+TOKEN+'<label>Email<input type="email" name="email" required></label><label>Password<input type="password" name="password" required></label><button>Login</button></form><p><a href="/signup">Create an organization</a></p>')
@app.post('/logout')
def logout():session.clear();return redirect('/login')
@app.get('/')
def home():
 if not session.get('org'):return page('<section class="marketing"><div><small>THE EVENT WORKSPACE</small><h1>Great events.<br><em>Effortlessly organized.</em></h1><p>Build beautiful event pages, collect free registrations and manage every guest in one place.</p><a class="button" href="/signup">Create your first event →</a> <a href="/login">Sign in</a></div><div class="mock"><small>EXAMPLE EVENT OVERVIEW</small><h2>Design Summit</h2><span class="pill">Published</span><div class="grid"><article>Registrations<h2>128</h2></article><article>Seats left<h2>72</h2></article></div><div class="progress"></div><p>64% capacity filled</p><p>✓ Landing page ready</p><p>✓ Registration form ready</p></div></section><small>EVERYTHING YOU NEED</small><div class="grid"><article><small>01 / BUILD</small><h2>Make it yours.</h2><p>Customize your landing page.</p></article><article><small>02 / PUBLISH</small><h2>Share your event.</h2><p>Collect free registrations.</p></article><article><small>03 / MANAGE</small><h2>Stay in control.</h2><p>Track capacity and export participants.</p></article></div>')
 with db() as c:
  rows=c.execute('SELECT e.*, (SELECT count(*) FROM registration r WHERE r.event_id=e.id) n FROM event e WHERE org_id=? ORDER BY id DESC',(session['org'],)).fetchall(); recent=c.execute('SELECT r.*,e.name FROM registration r JOIN event e ON e.id=r.event_id WHERE e.org_id=? ORDER BY created DESC LIMIT 5',(session['org'],)).fetchall()
 return page('''<small>WORKSPACE / OVERVIEW</small><h1>Overview</h1><p>Manage your events and registrations.</p><a class="button" href="/new">+ New event</a><div class="grid"><article>Total events<h2>{{rows|length}}</h2></article><article>Published & open<h2>{{active}}</h2></article><article>Registrations<h2>{{total}}</h2></article></div><h2>Your events</h2>{% for group in ['Upcoming','Past'] %}<h3>{{group}}</h3>{% for e in rows if (e.date>=today)==(group=='Upcoming') %}<article><a href="/manage/{{e.id}}">{{e.name}}</a> · {{e.date}} · {{e.n}} registrations · {{'Published' if e.published else 'Draft'}}</article>{% else %}<p>No events.</p>{% endfor %}{% endfor %}<h2>Recent registrations</h2>{% for r in recent %}<p>{{r.id}} · {{r.name}} · {{r.created}}</p>{% else %}<p>No registrations yet.</p>{% endfor %}''',rows=[dict(r,date=json.loads(r['details']).get('date','')) for r in rows],today=datetime.now().date().isoformat(),active=sum(bool(r['published'] and not r['closed']) for r in rows),total=sum(r['n'] for r in rows),recent=recent)
DETAILS=['name','description','category','date','start_time','end_time','venue','mode','organizer','contact']
DEFAULT={'heading':'','highlights':'','color':'#5146c8','font':'system-ui','sections':[{'title':x,'body':''} for x in ['About the Event','Event Schedule','Speakers / Guests','Sponsors','Venue Details','FAQs','Contact Information']], 'fields':[{'id':'name','label':'Full name','type':'short text','required':True,'options':[]},{'id':'email','label':'Email','type':'email','required':True,'options':[]}],'tickets':[{'name':'General','quantity':100}],'limit':100,'start':'','end':''}
@app.route('/new',methods=['GET','POST'])
@app.route('/edit/<int:i>',methods=['GET','POST'])
def edit(i=None):
 require();r=owner(i) if i else None;d,cfg=decode(r) if r else ({},DEFAULT)
 if request.method=='POST':
  d.update({k:request.form.get(k,'').strip() for k in DETAILS})
  if not all(d[k] for k in DETAILS) or d['start_time']>=d['end_time']:abort(400,'Complete details and check event times')
  for k in ['banner','logo']:d[k]=upload(k) or d.get(k,'')
  with db() as c:
   if i:c.execute('UPDATE event SET name=?,details=? WHERE id=?',(d['name'],json.dumps(d),i))
   else:i=c.execute('INSERT INTO event(org_id,slug,name,details,config) VALUES(?,?,?,?,?)',(session['org'],re.sub(r'[^a-z0-9]+','-',d['name'].lower()).strip('-')+'-'+secrets.token_hex(3),d['name'],json.dumps(d),json.dumps(cfg))).lastrowid
  return redirect(f'/builder/{i}')
 return page('<h1>1 · Event details</h1><form method="post" enctype="multipart/form-data">'+TOKEN+'''{% for k in keys %}<label>{{k.replace('_',' ').title()}}{% if k=='mode' %}<select name="mode"><option>Offline</option><option {% if d.get(k)=='Online' %}selected{% endif %}>Online</option></select>{% else %}<input name="{{k}}" type="{{'date' if k=='date' else 'time' if k.endswith('time') else 'text'}}" value="{{d.get(k,'')}}" required>{% endif %}</label>{% endfor %}<label>Banner<input type="file" name="banner"></label><label>Logo<input type="file" name="logo"></label><button>Save and continue</button></form>''',keys=DETAILS,d=d)
@app.route('/builder/<int:i>',methods=['GET','POST'])
def builder(i):
 r=owner(i);d,cfg=decode(r)
 if request.method=='POST':
  try:
   x=json.loads(request.form['config']);assert re.fullmatch('#[0-9a-fA-F]{6}',x['color']);assert x['font'] in ['system-ui','Georgia','Arial'];assert int(x['limit'])>0;assert x['tickets'];assert len({t['name'] for t in x['tickets']})==len(x['tickets']);assert all(t['name'] and int(t['quantity'])>0 for t in x['tickets']);assert len({f['id'] for f in x['fields']})==len(x['fields']);assert all(f['label'] and f['type'] in TYPES for f in x['fields']);assert not(x['start'] and x['end'] and x['start']>x['end'])
  except (ValueError,KeyError,TypeError,AssertionError):abort(400,'Invalid builder configuration')
  with db() as c:c.execute('UPDATE event SET config=? WHERE id=?',(json.dumps(x),i))
  return redirect(f'/manage/{i}')
 return page('<h1>2 · Build your event page</h1><form method="post" id="builder">'+TOKEN+'''<input type="hidden" name="config" id="config"><div id="editor"></div><button>Save configuration</button></form><script>const initial={{cfg|tojson}};</script><script src="/static/builder.js"></script>''',cfg=cfg)
TYPES=['short text','long text','email','phone','number','dropdown','radio','checkbox','date']
PUBLIC='''<section class="hero" style="background:{{cfg.color}};font-family:{{cfg.font}}">{% if d.logo %}<img width="70" src="{{d.logo}}">{% endif %}<h1>{{cfg.heading or d.name}}</h1><p>{{d.description}}</p><p>{{d.date}} · {{d.start_time}} – {{d.end_time}} · {{d.venue}}</p><p>{{cfg.highlights}}</p></section>{% if d.banner %}<img class="banner" src="{{d.banner}}">{% endif %}{% for s in cfg.sections %}<article><h2>{{s.title}}</h2><p class="preserve">{{s.body}}</p></article>{% endfor %}<h2>Register for free</h2><p>{{remaining}} seats remaining overall</p>{% if available or preview %}<form method="post" {% if preview %}onsubmit="return false"{% endif %}>'''+TOKEN+'''<label>Ticket<select name="ticket" required>{% for t in cfg.tickets %}<option value="{{t.name}}" {% if seats[t.name]<=0 %}disabled{% endif %}>{{t.name}} ({{seats[t.name]}} left)</option>{% endfor %}</select></label>{% for f in cfg.fields %}<label>{{f.label}}{% if f.required %} *{% endif %}</label>{% if f.type=='long text' %}<textarea name="{{f.id}}" {% if f.required %}required{% endif %}></textarea>{% elif f.type=='dropdown' %}<select name="{{f.id}}" {% if f.required %}required{% endif %}><option value="">Choose</option>{% for o in f.options %}<option>{{o}}</option>{% endfor %}</select>{% elif f.type in ['radio','checkbox'] %}{% for o in f.options %}<label class="choice"><input type="{{f.type}}" name="{{f.id}}" value="{{o}}" {% if f.required and f.type=='radio' %}required{% endif %}>{{o}}</label>{% endfor %}{% else %}<input name="{{f.id}}" type="{{{'email':'email','phone':'tel','number':'number','date':'date'}.get(f.type,'text')}}" {% if f.required %}required{% endif %}>{% endif %}{% endfor %}<button {% if preview %}disabled{% endif %}>Complete registration</button></form>{% else %}<p>{{'Preview mode — registration disabled' if preview else 'Registration is closed or full.'}}</p>{% endif %}'''
def capacity(c,r,cfg):
 counts={x['ticket']:x['n'] for x in c.execute('SELECT ticket,count(*) n FROM registration WHERE event_id=? GROUP BY ticket',(r['id'],))};remaining=max(0,int(cfg['limit'])-sum(counts.values()));seats={t['name']:max(0,min(remaining,int(t['quantity'])-counts.get(t['name'],0))) for t in cfg['tickets']};now=datetime.now().isoformat(timespec='minutes');available=not r['closed'] and remaining>0 and any(seats.values()) and (not cfg['start'] or now>=cfg['start']) and (not cfg['end'] or now<=cfg['end']);return remaining,seats,available
@app.get('/preview/<int:i>')
def preview(i):
 r=owner(i);d,cfg=decode(r)
 with db() as c:remaining,seats,available=capacity(c,r,cfg)
 return page(PUBLIC,d=d,cfg=cfg,remaining=remaining,seats=seats,available=available,preview=True)
@app.route('/event/<slug>',methods=['GET','POST'])
def public(slug):
 with db() as c:
  if request.method=='POST':c.execute('BEGIN IMMEDIATE')
  r=c.execute('SELECT * FROM event WHERE slug=? AND published=1',(slug,)).fetchone()
  if not r:abort(404)
  d,cfg=decode(r);remaining,seats,available=capacity(c,r,cfg)
  if request.method=='POST':
   ticket=request.form.get('ticket');answers={};email=None
   if not available or seats.get(ticket,0)<=0:abort(409,'No seats available')
   for f in cfg['fields']:
    v=request.form.getlist(f['id']) if f['type']=='checkbox' else request.form.get(f['id'],'').strip()
    if f['required'] and not v:abort(400,f['label']+' is required')
    if v:
     if f['type']=='email':
      if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',v):abort(400,'Invalid email')
      email=email or v
     if f['type']=='phone' and not re.fullmatch(r'[+\d ()-]{7,20}',v):abort(400,'Invalid phone')
     if f['type'] in ['dropdown','radio','checkbox'] and not all(a in f['options'] for a in (v if isinstance(v,list) else [v])):abort(400,'Invalid option')
     try:
      if f['type']=='number':float(v)
      if f['type']=='date':datetime.strptime(v,'%Y-%m-%d')
     except ValueError:abort(400,'Invalid value')
    answers[f['label']]=v
   rid='EH-'+secrets.token_hex(8).upper();c.execute('INSERT INTO registration VALUES(?,?,?,?,?)',(rid,r['id'],ticket,json.dumps(answers),datetime.now().isoformat(timespec='seconds')))
  else:return page(PUBLIC,d=d,cfg=cfg,remaining=remaining,seats=seats,available=available,preview=False)
 status='Email not configured or no email supplied.'
 if email and os.environ.get('SMTP_HOST'):
  try:
   msg=EmailMessage();msg['Subject']='Registration confirmed';msg['From']=os.environ['SMTP_FROM'];msg['To']=email;msg.set_content(f'{d["name"]}: {rid} ({ticket})')
   with smtplib.SMTP(os.environ['SMTP_HOST'],int(os.environ.get('SMTP_PORT','587')),timeout=10) as s:
    s.starttls();s.login(os.environ['SMTP_USER'],os.environ['SMTP_PASSWORD']);s.send_message(msg)
   status='Confirmation email sent.'
  except Exception:status='Registration saved; email delivery failed.'
 return page('<h1>Registration confirmed!</h1><article><h2>{{rid}}</h2><p>{{ticket}}</p><p>{{status}}</p></article>',rid=rid,ticket=ticket,status=status)
def participants(i):
 with db() as c:rows=c.execute('SELECT * FROM registration WHERE event_id=? ORDER BY created DESC',(i,)).fetchall()
 q=request.args.get('q','').lower();t=request.args.get('ticket','');date=request.args.get('date','');return [dict(r,values=json.loads(r['answers'])) for r in rows if (not q or q in r['answers'].lower()) and (not t or r['ticket']==t) and (not date or r['created'].startswith(date))]
@app.get('/manage/<int:i>')
def manage(i):
 r=owner(i);d,cfg=decode(r)
 with db() as c:remaining,seats,available=capacity(c,r,cfg);total=c.execute('SELECT count(*) FROM registration WHERE event_id=?',(i,)).fetchone()[0]
 return page('''<h1>{{r.name}}</h1><p><a href="/edit/{{r.id}}">Edit details</a> · <a href="/builder/{{r.id}}">Edit builder</a> · <a href="/preview/{{r.id}}">Preview</a> · <a href="/event/{{r.slug}}">Public page</a></p><div class="grid"><article>Registrations<h2>{{total}}</h2></article><article>Remaining<h2>{{remaining}}</h2></article></div>{% for t in cfg.tickets %}<p>{{t.name}}: {{seats[t.name]}} seats available</p>{% endfor %}<form method="post" action="/action/{{r.id}}">'''+TOKEN+'''<button name="action" value="publish">Publish</button> <button name="action" value="unpublish">Unpublish</button> <button name="action" value="close">Close registration</button> <button name="action" value="open">Reopen</button> <button name="action" value="delete" onclick="return confirm('Delete event and registrations?')">Delete</button></form><h2>Participants</h2><form method="get"><input name="q" placeholder="Search answers" value="{{request.args.get('q','')}}"><select name="ticket"><option value="">All tickets</option>{% for t in cfg.tickets %}<option {% if request.args.get('ticket')==t.name %}selected{% endif %}>{{t.name}}</option>{% endfor %}</select><input type="date" name="date" value="{{request.args.get('date','')}}"><button>Filter</button></form><a href="/export/{{r.id}}?{{request.query_string.decode()}}">Export CSV</a>{% for p in rows %}<article><strong>{{p.id}} · {{p.ticket}}</strong><p>{{p.created}}</p>{% for k,v in p['values'].items() %}<div>{{k}}: {{v}}</div>{% endfor %}</article>{% else %}<p>No participants found.</p>{% endfor %}''',r=r,cfg=cfg,remaining=remaining,seats=seats,total=total,rows=participants(i))
@app.post('/action/<int:i>')
def action(i):
 owner(i);a=request.form.get('action');sql={'publish':'UPDATE event SET published=1 WHERE id=?','unpublish':'UPDATE event SET published=0 WHERE id=?','close':'UPDATE event SET closed=1 WHERE id=?','open':'UPDATE event SET closed=0 WHERE id=?','delete':'DELETE FROM event WHERE id=?'}.get(a)
 if not sql:abort(400)
 with db() as c:c.execute(sql,(i,))
 return redirect('/' if a=='delete' else f'/manage/{i}')
@app.get('/export/<int:i>')
def export(i):
 owner(i);rows=participants(i);keys=list(dict.fromkeys(k for r in rows for k in r['values']));out=io.StringIO();w=csv.writer(out)
 def safe(v):
  v=str(v);return "'"+v if v.startswith(('=','+','-','@','\t','\r')) else v
 w.writerow([safe(k) for k in ['ID','Ticket','Created']+keys]);w.writerows([[safe(v) for v in [r['id'],r['ticket'],r['created']]+[r['values'].get(k,'') for k in keys]] for r in rows]);return Response(out.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=participants.csv'})
if __name__=='__main__':app.run()
