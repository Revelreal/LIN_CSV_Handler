import os


class Config:
    # MySQL数据库配置
    MYSQL_HOST = '8.153.88.50'
    MYSQL_PORT = 3306
    MYSQL_USER = 'remote_user'
    MYSQL_PASSWORD = 'StrongPassword123!'
    MYSQL_DB = 'csv_processor_db'

    # Flask配置
    SECRET_KEY = 'your-secret-key-here'
    UPLOAD_FOLDER = os.path.join(os.getcwd(), 'uploads')
    MAX_CONTENT_LENGTH = 150 * 1024 * 1024  # 150MB max file size
    SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://remote_user:StrongPassword123!@8.153.88.50:3306/csv_processor_db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # SQLAlchemy连接池配置
    SQLALCHEMY_POOL_SIZE = 10
    SQLALCHEMY_POOL_RECYCLE = 300
    SQLALCHEMY_POOL_TIMEOUT = 10
    SQLALCHEMY_MAX_OVERFLOW = 5

    @staticmethod
    def init_app(app):
        if not os.path.exists(Config.UPLOAD_FOLDER):
            os.makedirs(Config.UPLOAD_FOLDER)

