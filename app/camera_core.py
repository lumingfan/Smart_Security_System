import cv2
import threading
import time
import os
import platform
import uuid
from datetime import datetime
from app import db # 导入 db 对象
# 注意：不能在这里直接导入 Event，因为可能会导致循环引用。我们在函数内部导入。
import logging
logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# 修正路径：回退一级到项目根目录，再找 static
PROJECT_ROOT = os.path.dirname(BASE_DIR) 
WEIGHTS_DIR = os.path.join(BASE_DIR, 'weights')
CAPTURE_DIR = os.path.join(PROJECT_ROOT, 'static', 'captures')
KNOWN_FACES_DIR = os.path.join(PROJECT_ROOT, 'known_faces')

# 模型路径
DETECTOR_PATH = os.path.join(WEIGHTS_DIR, 'face_detection_yunet_2023mar.onnx')
RECOGNIZER_PATH = os.path.join(WEIGHTS_DIR, 'face_recognition_sface_2021dec.onnx')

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
        
        # 1. 初始化检测模型 (YuNet)
        self.detector = cv2.FaceDetectorYN.create(
            model=DETECTOR_PATH, config="", input_size=(320, 320),
            score_threshold=0.6, nms_threshold=0.3, top_k=5000
        )
        
        # 2. 初始化识别模型 (SFace)
        self.recognizer = cv2.FaceRecognizerSF.create(
            model=RECOGNIZER_PATH, config=""
        )
        # 3. 加载白名单
        self.known_embeddings = {} # 格式: {'name': embedding_array}
        self._load_known_faces()

        # 确保图片存储目录存在
        if not os.path.exists(CAPTURE_DIR):
            os.makedirs(CAPTURE_DIR)

        threading.Thread(target=self._update, daemon=True).start()
        self.initialized = True
        logger.info(f"[Core] Camera System initialized with App Context: {app.name}")
    
    def _load_known_faces(self):
        """读取 known_faces 文件夹下的图片并预先提取特征"""
        if not os.path.exists(KNOWN_FACES_DIR):
            os.makedirs(KNOWN_FACES_DIR)
            return

        logger.info("[Core] Loading known faces...")
        for filename in os.listdir(KNOWN_FACES_DIR):
            if filename.lower().endswith(('.jpg', '.jpeg', '.png')):
                name = os.path.splitext(filename)[0]
                path = os.path.join(KNOWN_FACES_DIR, filename)
                
                # 读取图片
                img = cv2.imread(path)
                if img is None: continue
                
                # 检测人脸
                h, w, _ = img.shape
                self.detector.setInputSize((w, h))
                _, faces = self.detector.detect(img)
                
                if faces is not None and len(faces) > 0:
                    # 提取第一张脸的特征
                    face_feature = self.recognizer.feature(self.recognizer.alignCrop(img, faces[0]))
                    self.known_embeddings[name] = face_feature
                    logger.info(f"  -> Loaded: {name}")
                else:
                    logger.warning(f"  -> Warning: No face detected in {filename}")

    def _match_face(self, face_feature):
        """
        对比特征向量
        SFace 推荐阈值: Cosine Similarity > 0.363 (这里我们可以严一点设为 0.4)
        返回: (name, score) 如果是陌生人 name='Unknown'
        """
        max_score = 0.0
        best_match = "Unknown"
        
        for name, known_feat in self.known_embeddings.items():
            # 计算余弦相似度 (Cosine Similarity)
            score = self.recognizer.match(face_feature, known_feat, cv2.FaceRecognizerSF_FR_COSINE)
            if score > max_score:
                max_score = score
                best_match = name
        
        # 阈值判定
        if max_score > 0.4: # 阈值可调，越高越严
            return best_match, max_score
        else:
            return "Unknown", max_score

    def _trigger_alarm(self, frame, confidence,face_name):
        """触发报警：存图 + 写库 + 发邮件"""
        current_time = time.time()

           # --- 核心修改：如果是熟人，直接返回，不报警 ---
        if face_name != "Unknown":
            # print(f"[Core] 识别到熟人: {face_name} (跳过报警)")
            return

        if current_time - self.last_alarm_time < self.cooldown_seconds:
            return
        


        logger.info(f"[Core] !!! 检测到入侵 (conf={confidence:.2f}) !!!")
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
                # --- 新增逻辑：检查上次发送邮件的时间 ---
                should_send_email = True
                
                # 查询最近一条已发送邮件的记录
                last_emailed_event = Event.query.filter_by(is_emailed=True)\
                                                .order_by(Event.timestamp.desc())\
                                                .first()
                
                if last_emailed_event:
                    # 计算时间差
                    # 注意：确保 Event.timestamp 和 datetime.now() 时区一致，通常都是存的 naive datetime 或 UTC
                    time_diff = datetime.now() - last_emailed_event.timestamp
                    
                    # 如果时间差小于 1 小时 (3600秒)
                    if time_diff.total_seconds() < 3600:
                        should_send_email = False
                        logger.info(f"[Core] 距离上次邮件发送仅 {int(time_diff.total_seconds() // 60)} 分钟，本次不发送邮件。")

                # --- 记录本次事件 ---
                new_event = Event(
                    snapshot_url=rel_path,
                    confidence=float(confidence),
                    is_emailed=should_send_email  # 根据判断结果记录状态
                )
                db.session.add(new_event)
                db.session.commit()
                logger.info(f"[Core] 数据库记录已添加: ID {new_event.id} (发送邮件: {should_send_email})")
                
                # 5. 发送邮件 (仅当 should_send_email 为 True 时)
                if should_send_email:
                    send_alert_email(self.app, full_path, new_event.timestamp)
                    logger.info("[Core] 邮件发送任务已提交")
                
        except Exception as e:
            logger.info(f"[Error] Database/Mail logic error: {e}")
            # 即使数据库出错，建议不要让程序崩溃，可以将异常记录日志

    def _update(self):
        if platform.system() == "Darwin":
            cap = cv2.VideoCapture(0)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        else:
            cap = cv2.VideoCapture(0)

        if not cap.isOpened(): return

        frame_count = 0
        while not self.stopped:
            ret, raw_frame = cap.read()
            if not ret: continue
            
            h, w, _ = raw_frame.shape
            
            # --- AI 处理 ---
            if frame_count % 3 == 0:
                self.detector.setInputSize((w, h))
                _, self.detections = self.detector.detect(raw_frame)
                
                current_face_name = "Unknown"
                
                if self.detections is not None:
                    for face in self.detections:
                        # 1. 裁剪并对齐人脸
                        aligned_face = self.recognizer.alignCrop(raw_frame, face)
                        # 2. 提取特征
                        face_feat = self.recognizer.feature(aligned_face)
                        # 3. 身份对比
                        name, score = self._match_face(face_feat)
                        
                        current_face_name = name
                        
                        # 把名字附加到 detection 数组最后，方便绘图逻辑（可选）
                        # 这里我们只取第一个人脸做报警判断
                        conf = face[-1]
                        self._trigger_alarm(raw_frame, conf, name)
                        break # 简化：只处理检测到的第一个人

            frame_count += 1

            # --- 绘图 ---
            annotated_frame = raw_frame.copy()
            if self.detections is not None:
                for face in self.detections:
                    box = list(map(int, face[:4]))
                    # 重新提取一次用于显示名字 (性能损耗很小)
                    # 实际项目中应该缓存识别结果
                    
                    color = (0, 0, 255) # 默认红色 (陌生人)
                    label = "Unknown"
                    
                    # 简单的重绘逻辑：如果刚才识别是熟人，这几帧都显示熟人
                    # 这里为了简化代码，我们假设 detections 里存的数据不够多
                    # 生产环境建议把 name 存到 self.detections 结构里
                    
                    if 'current_face_name' in locals() and current_face_name != "Unknown":
                         color = (0, 255, 0) # 绿色 (熟人)
                         label = current_face_name

                    cv2.rectangle(annotated_frame, (box[0], box[1]), (box[0]+box[2], box[1]+box[3]), color, 2)
                    cv2.putText(annotated_frame, f"{label}", (box[0], box[1]-10), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                    
            with self.frame_lock:
                self.frame = annotated_frame.copy()

        cap.release()
    
    def get_frame(self):
        with self.frame_lock:
            return self.frame.copy() if self.frame is not None else None
            
    def stop(self):
        self.stopped = True