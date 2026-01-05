# cleanup.py
import os
import time
from app import create_app, db
from app.models import Event
from datetime import datetime, timedelta

app = create_app()

def cleanup_old_data():
    with app.app_context():
        # 1. 删除 7 天前的数据库记录
        seven_days_ago = datetime.now() - timedelta(days=7)
        deleted_count = Event.query.filter(Event.timestamp < seven_days_ago).delete()
        db.session.commit()
        print(f"Deleted {deleted_count} old records.")
        
        # 2. 删除对应的图片文件 (逻辑略复杂，需遍历文件系统，暂略)

if __name__ == "__main__":
    cleanup_old_data()