from flask import Flask
from config import Config
from database import db
import os

# 获取项目根目录
base_dir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))

# 创建Flask应用，指定模板文件夹和静态文件文件夹路径
app = Flask(__name__, 
            template_folder=os.path.join(base_dir, 'templates'),
            static_folder=os.path.join(base_dir, 'static'))
app.config.from_object(Config)

# 初始化应用配置，确保uploads目录存在
Config.init_app(app)

ALLOWED_EXTENSIONS = {'csv'}

db.init_app(app)

# 初始化数据库
def init_database():
    with app.app_context():
        db.create_all()

# 检查文件扩展名是否允许
def allowed_file(filename):
    return '.' in filename and \
        filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
