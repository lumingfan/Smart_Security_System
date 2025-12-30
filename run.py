from app import create_app

app = create_app()

if __name__ == '__main__':
    # 在 Mac 上开发开启 debug=True，方便调试
    app.run(host='0.0.0.0', port=15001, debug=True)
