import unittest
import json
from app import create_app, db
from app.models import User, Event
from config import Config

class TestConfig(Config):
    """测试专用配置，使用内存数据库，不污染生产环境"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False # 如果后续有表单，禁用CSRF方便测试

class M3BackendTestCase(unittest.TestCase):
    def setUp(self):
        """每个测试用例执行前的初始化"""
        self.app = create_app(TestConfig)
        self.client = self.app.test_client()
        self.app_context = self.app.app_context()
        self.app_context.push()
        
        # 创建表结构
        db.create_all()
        
        # 创建测试用的管理员账号
        self.test_user = User(username='test_admin')
        self.test_user.set_password('test_pass')
        db.session.add(self.test_user)
        db.session.commit()

    def tearDown(self):
        """每个测试用例执行后的清理"""
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    # --- 辅助函数：模拟登录 ---
    def login(self, username, password):
        return self.client.post('/api/auth/login', json={
            'username': username,
            'password': password
        })

    # --- 测试用例 1: 用户认证 ---
    def test_auth_process(self):
        print("\n>>> Testing Auth (Login/Logout)...")
        
        # 1. 测试错误密码
        response = self.login('test_admin', 'wrong_pass')
        self.assertEqual(response.status_code, 401)
        self.assertIn('Invalid', response.get_json()['msg'])
        
        # 2. 测试正确密码
        response = self.login('test_admin', 'test_pass')
        self.assertEqual(response.status_code, 200)
        self.assertIn('success', response.get_json()['msg'])
        
        # 3. 测试注销
        response = self.client.get('/logout')
        self.assertEqual(response.status_code, 200)

    # --- 测试用例 2: 接口权限保护 ---
    def test_protection(self):
        print(">>> Testing API Protection...")
        
        # 未登录访问受保护接口
        # 注意：Flask-Login 默认未登录是跳转(302)到登录页，或者返回 401，取决于你的配置
        # 这里我们检查它是否拒绝了 200 OK
        response = self.client.get('/api/system/status')
        self.assertNotEqual(response.status_code, 200)

    # --- 测试用例 3: 系统状态接口 ---
    def test_system_status(self):
        print(">>> Testing System Status API...")
        self.login('test_admin', 'test_pass')
        
        response = self.client.get('/api/system/status')
        self.assertEqual(response.status_code, 200)
        data = response.get_json()['data']
        
        # 验证返回的数据结构
        self.assertIn('cpu_temp', data)
        self.assertIn('platform', data)
        # 验证是否检测到了测试环境 (根据 routes.py 里的逻辑)
        # 如果是 Mac 运行测试，应该包含 "MacBook"
        # self.assertIn('MacBook', data['platform']) 

    # --- 测试用例 4: 历史事件查询 ---
    def test_event_history(self):
        print(">>> Testing Event Database API...")
        
        # 1. 手动插入一条假报警记录到数据库
        fake_event = Event(
            snapshot_url='captures/test.jpg',
            confidence=0.99,
            is_emailed=False
        )
        db.session.add(fake_event)
        db.session.commit()
        
        # 2. 登录并查询
        self.login('test_admin', 'test_pass')
        response = self.client.get('/api/events')
        
        self.assertEqual(response.status_code, 200)
        data = response.get_json()['data']
        
        # 3. 验证是否查到了刚才插入的数据
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['confidence'], 0.99)
        self.assertEqual(data[0]['snapshot_url'], 'captures/test.jpg')

    # --- 测试用例 5: 视频流接口响应 ---
    def test_video_feed_connection(self):
        print(">>> Testing Video Stream Headers...")
        self.login('test_admin', 'test_pass')
        
        # 我们只请求视频流的 Header，不读取整个流（防止测试卡死）
        # 使用 verify=False 是一种快捷方式，或者直接用 get
        # 这里我们简单测试 endpoint 是否存在且不报错
        
        # 注意：为了防止测试脚本在这里死循环读取生成器，我们不读取 content
        # 只要状态码是 200 且类型是 multipart 即可
        response = self.client.get('/api/stream/video')
        
        self.assertEqual(response.status_code, 200)
        self.assertIn('multipart/x-mixed-replace', response.headers['Content-Type'])

if __name__ == '__main__':
    unittest.main()
