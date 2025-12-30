import cv2
import time
from app.camera_core import CameraSystem

def main():
    print("--- Starting Milestone 2 Test ---")
    
    # 1. 实例化单例
    cam_sys = CameraSystem()
    
    # 2. 初始化 (启动后台线程)
    cam_sys.initialize()
    
    # 给摄像头一点预热时间
    time.sleep(2)
    
    print("--- Press 'q' to exit ---")

    prev_time = time.time()
    
    while True:
        # 3. 获取最新帧
        frame = cam_sys.get_frame()
        
        if frame is not None:
            # 计算并显示 FPS (Web端看到的实际帧率)
            curr_time = time.time()
            fps = 1 / (curr_time - prev_time)
            prev_time = curr_time
            
            cv2.putText(frame, f"FPS: {fps:.1f}", (10, 30), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

            # 4. 显示画面
            cv2.imshow("M2 Core Vision Test", frame)
        
        # 按 q 退出
        if cv2.waitKey(1) == ord('q'):
            break
            
    # 5. 清理
    cam_sys.stop()
    cv2.destroyAllWindows()
    print("--- Test Finished ---")

if __name__ == "__main__":
    main()
