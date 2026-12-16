import io, sqlite3
import pytest
import app as module

@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'DB', str(tmp_path/'test.sqlite3'))
    monkeypatch.setattr(module, 'UP', tmp_path/'uploads'); module.UP.mkdir()
    module.LOGIN_ATTEMPTS.clear(); module.init_db()
    return module.app.test_client()

def token(c):
    c.get('/')
    with c.session_transaction() as s: return s['csrf']
def login(c, username='demo', password='Demo123!'):
    return c.post('/', data={'csrf':token(c),'username':username,'password':password})
def start(c):
    login(c); return c.post('/start', data={'csrf':token(c),'rules':'1'})
def png(): return b'\x89PNG\r\n\x1a\n' + b'0'*40

def test_auth_csrf_and_rules(client):
    assert client.get('/').status_code == 200
    assert client.post('/', data={'csrf':'bad','username':'demo','password':'Demo123!'}).status_code == 400
    assert login(client).status_code == 302
    assert client.post('/start', data={'csrf':token(client)}).status_code == 302
    assert client.post('/start', data={'csrf':token(client),'rules':'1'}).status_code == 302

def test_answer_status_and_manual_save(client):
    start(client); assert client.get('/question/1').status_code == 200
    assert client.post('/question/1', data={'csrf':token(client),'answer':'cavab'}).status_code == 302
    con=sqlite3.connect(module.DB); assert con.execute('select count(*) from answers where length(trim(text))>0').fetchone()[0] == 1
    client.post('/question/1', data={'csrf':token(client),'answer':''})
    assert con.execute('select text from answers where question_id=1').fetchone()[0] == ''

def test_six_images_restore_and_delete(client):
    start(client); files=[(io.BytesIO(png()),f'{i}.png') for i in range(6)]
    r=client.post('/question/1',data={'csrf':token(client),'answer':'','images':files},content_type='multipart/form-data'); assert r.status_code == 302
    con=sqlite3.connect(module.DB); aid=con.execute('select id from answers where question_id=1').fetchone()[0]
    assert con.execute('select count(*) from attachments where answer_id=?',(aid,)).fetchone()[0] == 6
    assert b'/attachment/' in client.get('/question/1').data
    client.post('/question/1',data={'csrf':token(client),'answer':''})
    assert con.execute('select count(*) from attachments where answer_id=?',(aid,)).fetchone()[0] == 0

def test_bookmark_and_ownership(client):
    start(client); assert client.post('/bookmark/1',data={'csrf':'bad'}).status_code == 400
    assert client.post('/bookmark/1',data={'csrf':token(client)}).status_code == 302
    con=sqlite3.connect(module.DB); assert con.execute('select count(*) from bookmarks').fetchone()[0] == 1
    assert client.get('/attachment/999').status_code == 404

def test_expired_and_completed_protection(client):
    start(client); con=sqlite3.connect(module.DB); con.execute('update sessions set expires=0'); con.commit()
    assert client.post('/question/1',data={'csrf':token(client),'answer':'x'}).status_code == 302
    con.execute("update sessions set status='completed',expires=9999999999"); con.commit()
    assert client.post('/finish',data={'csrf':token(client)}).status_code == 403

def test_account_seed_and_password_hashing(tmp_path, monkeypatch):
    monkeypatch.setattr(module,'DB',str(tmp_path/'seed.sqlite3')); module.init_db(); module.seed_accounts(3)
    con=sqlite3.connect(module.DB); rows=con.execute("select username,password from students where username like 'DEMO-%'").fetchall()
    assert len(rows)==3 and len({r[0] for r in rows})==3 and all(r[1].startswith('scrypt:') or r[1].startswith('pbkdf2:') for r in rows)
