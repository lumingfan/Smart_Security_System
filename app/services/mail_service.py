import threading
import time

def send_email_thread(app, snapshot_path, timestamp):
    """
    实际发送邮件的后台逻辑。
    目前仅做控制台打印模拟，避免 SMTP 配置卡住开发进度。
    """
    # 模拟网络延迟
    time.sleep(1) 
    
    print(f"\n[Mail Service] 📧 正在发送报警邮件...")
    print(f" -> 时间: {timestamp}")
    print(f" -> 附件: {snapshot_path}")
    print(f"[Mail Service] ✅ 邮件发送成功 (模拟)\n")

    # TODO: 未来在这里集成 flask-mail 或 smtplib
    # with app.app_context():
    #     msg = Message("Intruder Alert!", recipients=[...])
    #     ...

def send_alert_email(app, snapshot_path, timestamp):
    """外部调用的主入口"""
    # 启动一个新线程发送，防止卡顿
    t = threading.Thread(
        target=send_email_thread, 
        args=(app, snapshot_path, timestamp)
    )
    t.start()
