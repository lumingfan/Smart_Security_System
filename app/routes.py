import time
import platform
import random
from flask import Blueprint, render_template, Response, request, jsonify, url_for
from flask_login import current_user, login_user, logout_user, login_required
from flask import current_app
from flask import redirect
from app import db
from app.models import User, Event
from app.camera_core import CameraSystem


# 创建蓝图
main = Blueprint('main', __name__)

# --- 视频流生成器 ---
def generate_frames(app):
    # 获取单例
    camera = CameraSystem()
    if not camera.initialized:
        camera.initialize(app)

    while True:
        frame = camera.get_frame()
        if frame is None:
            time.sleep(0.1)
            continue
        
        # 将 OpenCV 图像编码为 JPEG
        ret, buffer = cv2.imencode('.jpg', frame)
        if not ret:
            continue
            
        frame_bytes = buffer.tobytes()
        
        # MJPEG 标准格式
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
# 注意：这里需要导入 cv2
import cv2 

# --- 路由定义 ---

# 0.1 修改主页逻辑
@main.route('/')
def index():
    # 如果已登录，显示仪表盘
    if current_user.is_authenticated:
        return render_template('dashboard.html')
    # 未登录，跳转到登录页
    return redirect(url_for('main.login_page'))

# 0.2 新增登录页路由 (GET)
@main.route('/login')
def login_page():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    return render_template('login.html')

# 0.3 新增历史记录页路由
@main.route('/events')
@login_required
def events_page():
    return render_template('events.html')

# 1. 登录接口
@main.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    user = User.query.filter_by(username=username).first()
    if user is None or not user.check_password(password):
        return jsonify({"code": 401, "msg": "Invalid username or password"}), 401
    
    login_user(user)
    return jsonify({"code": 200, "msg": "Login successful"})

# 2. 注销接口
@main.route('/logout')
def logout():
    logout_user()
    return "Logged out successfully."

# 3. 视频流接口 (核心)
@main.route('/api/stream/video')
@login_required
def video_feed():
    app = current_app._get_current_object()
    return Response(generate_frames(app), mimetype='multipart/x-mixed-replace; boundary=frame')

# 4. 获取历史报警 (数据库查询)
@main.route('/api/events', methods=['GET'])
@login_required
def get_events():
    # 简单的按时间倒序查询前 10 条
    events = Event.query.order_by(Event.timestamp.desc()).limit(10).all()
    return jsonify({
        "code": 200, 
        "data": [e.to_dict() for e in events]
    })

# 5. 获取系统状态 (Mac 适配)
@main.route('/api/system/status')
@login_required
def system_status():
    status = {}
    if platform.system() == "Darwin":
        # Mac 模拟数据
        status['cpu_temp'] = 45.0 + random.random() * 5
        status['ram_usage'] = 30.5
        status['platform'] = "MacBook Pro (Simulation)"
    else:
        # 树莓派真实数据 (后续 M6 完善)
        try:
            with open("/sys/class/thermal/thermal_zone0/temp", "r") as f:
                status['cpu_temp'] = int(f.read()) / 1000.0
        except:
            status['cpu_temp'] = 0.0
        status['platform'] = "Raspberry Pi"
        
    return jsonify({"code": 200, "data": status})
