import cv2

def test_camera():
    print("正在尝试打开 Mac 摄像头...")
    # 索引 0 通常是 Mac 内置摄像头
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("错误：无法打开摄像头。")
        print("请检查：系统设置 -> 隐私与安全性 -> 摄像头 -> 终端/iTerm 是否已授权。")
        return

    print("摄像头已打开！按 'q' 键退出。")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("无法接收帧 (stream end?). Exiting ...")
            break

        # 显示画面
        cv2.imshow('MacBook Camera Test', frame)

        # 按 q 退出
        if cv2.waitKey(1) == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    test_camera()
