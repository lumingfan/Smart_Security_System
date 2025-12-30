from app import create_app, db
from app.models import User

app = create_app()

def init_admin():
    with app.app_context():
        # 检查是否已存在
        if User.query.filter_by(username='admin').first():
            print("Admin user already exists.")
            return

        # 创建新用户
        user = User(username='admin')
        user.set_password('admin123') # 默认密码
        db.session.add(user)
        db.session.commit()
        print("Admin user created successfully!")
        print("Username: admin")
        print("Password: admin123")

if __name__ == '__main__':
    init_admin()
