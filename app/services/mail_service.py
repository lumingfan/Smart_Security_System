import smtplib
import threading
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from flask import current_app
import logging
logger = logging.getLogger(__name__)

def send_email_thread(app, snapshot_path, timestamp):
    """真实发送邮件逻辑 (运行在子线程)"""
    with app.app_context():
        # 获取配置
        conf = current_app.config
        if not conf['MAIL_USERNAME'] or not conf['MAIL_PASSWORD']:
            logger.info("[Mail] ⚠️ 未配置邮件账户，跳过发送。")
            return

        msg = MIMEMultipart()
        msg['Subject'] = f"🚨 [IESMS] 入侵报警 - {timestamp.strftime('%H:%M:%S')}"
        msg['From'] = conf['MAIL_DEFAULT_SENDER']
        msg['To'] = conf['MAIL_RECIPIENT']

        # 正文
        body = f"""
        <h3>智能安防系统检测到异常</h3>
        <p>时间: {timestamp}</p>
        <p>置信度: 高</p>
        <p>请查看附件抓拍图片。</p>
        """
        msg.attach(MIMEText(body, 'html'))

        # 附件 (图片)
        try:
            with open(snapshot_path, 'rb') as f:
                img_data = f.read()
                image = MIMEImage(img_data, name="snapshot.jpg")
                msg.attach(image)
        except Exception as e:
            logger.info(f"[Mail] 读取附件失败: {e}")

        # 发送动作
        try:
            if conf['MAIL_USE_SSL']:
                server = smtplib.SMTP_SSL(conf['MAIL_SERVER'], conf['MAIL_PORT'])
            else:
                server = smtplib.SMTP(conf['MAIL_SERVER'], conf['MAIL_PORT'])
                if conf['MAIL_USE_TLS']:
                    server.starttls()
            
            server.login(conf['MAIL_USERNAME'], conf['MAIL_PASSWORD'])
            server.send_message(msg)
            server.quit()
            logger.info(f"[Mail] ✅ 邮件已发送至 {conf['MAIL_RECIPIENT']}")
            
            # TODO: 这里可以回调更新数据库 event.is_emailed = True
            
        except Exception as e:
            logger.info(f"[Mail] ❌ 发送失败: {e}")

def send_alert_email(app, snapshot_path, timestamp):
    """外部调用入口"""
    # 传入 app 实例以获取 context
    t = threading.Thread(
        target=send_email_thread, 
        args=(app, snapshot_path, timestamp)
    )
    t.start()