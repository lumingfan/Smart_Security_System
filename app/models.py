from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from app import db, login_manager # 这里的 import 会在下一步解决循环引用问题

# --- 用户表 ---
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), index=True, unique=True)
    password_hash = db.Column(db.String(128))

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

# --- 报警事件表 ---
class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, index=True, default=datetime.now)
    snapshot_url = db.Column(db.String(256)) # 图片的相对路径
    confidence = db.Column(db.Float)         # AI置信度
    is_emailed = db.Column(db.Boolean, default=False)

    def to_dict(self):
        """序列化为 JSON"""
        return {
            'id': self.id,
            'timestamp': self.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            'snapshot_url': self.snapshot_url,
            'confidence': self.confidence,
            'is_emailed': self.is_emailed
        }

# --- Flask-Login 用户加载回调 ---
@login_manager.user_loader
def load_user(id):
    return db.session.get(User, int(id))
