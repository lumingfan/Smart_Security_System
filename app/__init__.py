from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config import Config

# 初始化扩展 (Extensions)
db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'main.login_page' # 未登录自动跳转的端点

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # 绑定扩展到 App
    db.init_app(app)
    login_manager.init_app(app)

    # 注册路由蓝图 (Blueprint)
    from app.routes import main as main_blueprint
    app.register_blueprint(main_blueprint)

    # 自动创建数据库表 (方便开发，生产环境推荐用 Flask-Migrate)
    with app.app_context():
        # 这一步会创建 instance/monitoring.db
        from app import models 
        db.create_all()

    return app
