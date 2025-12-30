import cv2
import threading
import time
import os
import platform
import uuid
from datetime import datetime
from app import db # 导入 db 对象
# 注意：不能在这里直接导入 Event，因为可能会导致循环引用。我们在函数内部导入。

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# 修正路径：回退一级到项目根目录，再找 static
PROJECT_ROOT = os.path.dirname(BASE_DIR) 
MODEL_PATH = os.path.join(BASE_DIR, 'weights', 'face_detection_yunet_2023mar.onnx')
CAPTURE_DIR = os.path.join(PROJECT_ROOT, 'static', 'captures')

class CameraSystem:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(CameraSystem, cls).__new__(cls)
                    cls._instance.initialized = False
        return cls._instance

    def initialize(self, app):
        """
        初始化：接收 flask app 实例用于数据库上下文
        """
        if self.initialized:
            return

        self.app = app # 保存 app 实例
        self.stopped = False
        self.frame = None
        self.detections = None
        self.frame_lock = threading.Lock()
        
        # --- 报警相关属性 ---
        self.last_alarm_time = 0
        self.cooldown_seconds = 30 # 30秒冷却时间
        
        # 确保图片存储目录存在
        if not os.path.exists(CAPTURE_DIR):
            os.makedirs(CAPTURE_DIR)

        # 加载模型
        self.face_detector = cv2.FaceDetectorYN.create(
            model=MODEL_PATH,
            config="",
            input_size=(320, 320),
            score_threshold=0.6,
            nms_threshold=0.3,
            top_k=5000
        )

        threading.Thread(target=self._update, daemon=True).start()
        self.initialized = True
        print(f"[Core] Camera System initialized with App Context: {app.name}")

    def _trigger_alarm(self, frame, confidence):
        """触发报警：存图 + 写库 + 发邮件"""
        current_time = time.time()
        
        # 1. 检查冷却时间
        if current_time - self.last_alarm_time < self.cooldown_seconds:
            print(f"[Core] 冷却中，跳过报警 (剩余 {int(self.cooldown_seconds - (current_time - self.last_alarm_time))}s)")
            return

        print(f"[Core] !!! 检测到入侵 (conf={confidence:.2f}) !!!")
        self.last_alarm_time = current_time
        
        # 2. 生成文件名和路径
        # 按日期分文件夹: static/captures/2023-10-27/
        date_str = datetime.now().strftime('%Y-%m-%d')
        save_dir = os.path.join(CAPTURE_DIR, date_str)
        if not os.path.exists(save_dir):
            os.makedirs(save_dir)
            
        filename = f"{datetime.now().strftime('%H-%M-%S')}_{uuid.uuid4().hex[:6]}.jpg"
        full_path = os.path.join(save_dir, filename)
        
        # 3. 保存图片 (IO操作，稍慢，但在独立线程尚可接受)
        cv2.imwrite(full_path, frame)
        
        # 相对路径 (用于存入数据库)
        rel_path = f"captures/{date_str}/{filename}"

        # 4. 写入数据库 (需要应用上下文)
        # 在这里导入 Event 避免循环引用
        from app.models import Event 
        from app.services.mail_service import send_alert_email
        
        try:
            with self.app.app_context():
                new_event = Event(
                    snapshot_url=rel_path,
                    confidence=float(confidence),
                    is_emailed=True # 假设邮件发送成功
                )
                db.session.add(new_event)
                db.session.commit()
                print(f"[Core] 数据库记录已添加: ID {new_event.id}")
                
                # 5. 发送邮件 (异步)
                send_alert_email(self.app, full_path, new_event.timestamp)
                
        except Exception as e:
            print(f"[Error] Database error: {e}")

    def _update(self):
        # ... (这里前面的摄像头打开代码保持不变，为节省篇幅略去) ...
        # 请务必保留 M2 中的 cap = cv2.VideoCapture(0) 等逻辑
        # --------------------------------------------------
        if platform.system() == "Darwin":
            cap = cv2.VideoCapture(0)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        else:
            cap = cv2.VideoCapture(0)

        if not cap.isOpened():
            self.stopped = True
            return

        frame_count = 0
        while not self.stopped:
            ret, raw_frame = cap.read()
            if not ret:
                time.sleep(0.01)
                continue
            
            h, w, _ = raw_frame.shape
            
            # --- AI 推理 ---
            if frame_count % 3 == 0:
                self.face_detector.setInputSize((w, h))
                _, self.detections = self.face_detector.detect(raw_frame)
                
                # --- 新增：报警检查逻辑 ---
                if self.detections is not None and len(self.detections) > 0:
                    # 取第一个人脸的置信度
                    conf = self.detections[0][-1]
                    # 触发报警 (传入未画框的原始帧)
                    self._trigger_alarm(raw_frame, conf)

            frame_count += 1

            # --- 绘图 ---
            annotated_frame = raw_frame.copy()
            if self.detections is not None:
                for face in self.detections:
                    box = list(map(int, face[:4]))
                    cv2.rectangle(annotated_frame, (box[0], box[1]), (box[0]+box[2], box[1]+box[3]), (0, 255, 0), 2)
                    
            with self.frame_lock:
                self.frame = annotated_frame.copy()

        cap.release()
    
    # ... (get_frame, stop 方法保持不变) ...
    def get_frame(self):
        if not self.initialized:
            # 这里如果未初始化，会缺少 app 参数，所以最好由外部显式初始化
            print("[Warning] get_frame called before init!")
            return None
        with self.frame_lock:
            return self.frame.copy() if self.frame is not None else None
    
    def stop(self):
        self.stopped = True
