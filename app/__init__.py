from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config import Config
import os
import logging
from logging.handlers import RotatingFileHandler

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

     # --- 新增：日志配置 ---
    if not os.path.exists('logs'):
        os.mkdir('logs')
        
    file_handler = RotatingFileHandler(
        'logs/iesms.log', 
        maxBytes=10240,     # 10KB 就轮转 (生产环境建议 1MB: 1024*1024)
        backupCount=10      # 保留 10 个备份文件
    )
    
    # 日志格式: [时间] [级别] [文件名:行号] 信息
    file_handler.setFormatter(logging.Formatter(
        '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
    ))
    
    file_handler.setLevel(logging.INFO)
    app.logger.addHandler(file_handler)

    app.logger.setLevel(logging.INFO)
    app.logger.info('IESMS Startup')

    return app
