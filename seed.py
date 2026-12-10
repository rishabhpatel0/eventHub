from app import db
from werkzeug.security import generate_password_hash
with db() as c:
 c.execute('INSERT OR IGNORE INTO org(name,email,phone,password,logo,description) VALUES(?,?,?,?,?,?)',('Demo Organization','demo@example.com','1234567890',generate_password_hash('DemoPass123'),'','Demo account'))
print('Demo account ready')
