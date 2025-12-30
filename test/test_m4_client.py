import requests
import time

# 配置
BASE_URL = "http://127.0.0.1:15001"
LOGIN_URL = f"{BASE_URL}/api/auth/login"
STREAM_URL = f"{BASE_URL}/api/stream/video"

def test_alarm_trigger():
    # 1. 创建 Session (类似于打开浏览器)
    session = requests.Session()

    # 2. 登录
    print(">>> 正在尝试登录...")
    resp = session.post(LOGIN_URL, json={"username": "admin", "password": "admin123"})
    if resp.status_code == 200:
        print(">>> 登录成功！Cookie已获取。")
    else:
        print(f">>> 登录失败: {resp.text}")
        return

    # 3. 访问视频流 (触发摄像头初始化)
    print(">>> 正在连接视频流 (请在接下来的 10秒 内正对摄像头)...")
    try:
        # stream=True 意味着不立即下载全部内容，保持连接打开
        with session.get(STREAM_URL, stream=True, timeout=15) as r:
            if r.status_code == 200:
                print(">>> 视频流连接成功！系统正在运行...")
                # 保持连接 10 秒，让后台有机会进行 AI 检测
                time.sleep(10)
            else:
                print(f">>> 视频流连接失败: {r.status_code}")
    except Exception as e:
        # 超时或中断是正常的，因为我们只读了一会儿
        pass

    print("\n>>> 测试结束。请检查后台终端日志和 captures 文件夹。")

if __name__ == "__main__":
    test_alarm_trigger()
