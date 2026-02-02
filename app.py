from utils.app_setup import app, init_database
from utils.routes import register_routes

# 初始化数据库
init_database()

# 注册路由
register_routes()

if __name__ == '__main__':
    app.run(debug=False, port=5004)
