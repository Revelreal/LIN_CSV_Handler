import pymysql
from config import Config
import ssl


class Database:
    def __init__(self):
        self.host = Config.MYSQL_HOST
        self.port = Config.MYSQL_PORT
        self.user = Config.MYSQL_USER
        self.password = Config.MYSQL_PASSWORD
        self.db = Config.MYSQL_DB
        self.connection = None

    def connect(self, max_retries=2):
        """建立数据库连接，支持重试机制"""
        for retry in range(max_retries):
            try:
                # 方法1: 尝试使用SSL连接
                ssl_context = ssl.create_default_context()
                ssl_context.check_hostname = False
                ssl_context.verify_mode = ssl.CERT_NONE

                self.connection = pymysql.connect(
                    host=self.host,
                    port=self.port,
                    user=self.user,
                    password=self.password,
                    database=self.db,
                    charset='utf8mb4',
                    cursorclass=pymysql.cursors.DictCursor,
                    ssl=ssl_context,  # 启用SSL
                    connect_timeout=10  # 设置连接超时
                )
                print("数据库连接成功!")
                return True

            except pymysql.Error as e:
                print(f"使用SSL连接失败 (尝试 {retry+1}/{max_retries}): {e}")

                # 方法2: 尝试不使用SSL连接
                try:
                    self.connection = pymysql.connect(
                        host=self.host,
                        port=self.port,
                        user=self.user,
                        password=self.password,
                        database=self.db,
                        charset='utf8mb4',
                        cursorclass=pymysql.cursors.DictCursor,
                        ssl=None,  # 禁用SSL
                        connect_timeout=10
                    )
                    print("数据库连接成功(不使用SSL)!")
                    return True

                except pymysql.Error as e2:
                    print(f"不使用SSL连接也失败 (尝试 {retry+1}/{max_retries}): {e2}")
                    if retry < max_retries - 1:
                        print("等待1秒后重试...")
                        import time
                        time.sleep(1)
                    else:
                        return False

    def test_connection(self):
        """测试数据库连接"""
        try:
            if self.connect():
                with self.connection.cursor() as cursor:
                    # 测试基本连接
                    cursor.execute("SELECT 1 as test")
                    result = cursor.fetchone()
                    print("数据库连接测试通过!")

                    # 获取MySQL版本信息
                    cursor.execute("SELECT VERSION() as version")
                    version = cursor.fetchone()
                    print(f"MySQL版本: {version['version']}")

                    return True
        except pymysql.Error as e:
            print(f"数据库测试失败: {e}")
            return False
        finally:
            self.close()

    def execute_query(self, query, params=None):
        """执行查询"""
        try:
            if not self.connection or not self.connection.open:
                if not self.connect():
                    print("数据库连接失败，无法执行查询")
                    return None

            with self.connection.cursor() as cursor:
                cursor.execute(query, params or ())
                result = cursor.fetchall()
                return result
        except pymysql.Error as e:
            print(f"查询执行失败: {e}")
            # 尝试重新连接
            try:
                if not self.connect():
                    return None
                with self.connection.cursor() as cursor:
                    cursor.execute(query, params or ())
                    result = cursor.fetchall()
                    return result
            except pymysql.Error as e2:
                print(f"重试查询失败: {e2}")
                return None

    def execute_command(self, query, params=None):
        """执行命令（插入、更新、删除）"""
        try:
            if not self.connection or not self.connection.open:
                if not self.connect():
                    print("数据库连接失败，无法执行命令")
                    return -1

            with self.connection.cursor() as cursor:
                cursor.execute(query, params or ())
                self.connection.commit()
                return cursor.rowcount
        except pymysql.Error as e:
            print(f"命令执行失败: {e}")
            if self.connection:
                try:
                    self.connection.rollback()
                except:
                    pass
            # 尝试重新连接并执行
            try:
                if not self.connect():
                    return -1
                with self.connection.cursor() as cursor:
                    cursor.execute(query, params or ())
                    self.connection.commit()
                    return cursor.rowcount
            except pymysql.Error as e2:
                print(f"重试命令失败: {e2}")
                if self.connection:
                    try:
                        self.connection.rollback()
                    except:
                        pass
                return -1

    def close(self):
        """关闭数据库连接"""
        if self.connection and self.connection.open:
            self.connection.close()
            print("数据库连接已关闭")

    def check_table_exists(self, table_name):
        """检查表是否存在"""
        try:
            if not self.connection or not self.connection.open:
                self.connect()

            with self.connection.cursor() as cursor:
                cursor.execute(
                    "SHOW TABLES LIKE %s",
                    (table_name,)
                )
                result = cursor.fetchone()
                return result is not None
        except pymysql.Error as e:
            print(f"检查表存在失败: {e}")
            return False

    def create_lin_data_table(self, table_name):
        """创建LIN数据表格"""
        try:
            if not self.connection or not self.connection.open:
                self.connect()

            with self.connection.cursor() as cursor:
                # 创建表的SQL语句
                create_table_sql = f"""
                CREATE TABLE IF NOT EXISTS `{table_name}` (
                    `id` INT PRIMARY KEY AUTO_INCREMENT,
                    `sequence` INT,
                    `pid` VARCHAR(50),
                    `data_hex` VARCHAR(255),
                    `checksum_hex` VARCHAR(50),
                    `checksum_mode` VARCHAR(50),
                    `data_type` VARCHAR(50),
                    `timestamp` VARCHAR(50),
                    `channel` VARCHAR(50),
                    `event` VARCHAR(255),
                    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
                """
                cursor.execute(create_table_sql)
                self.connection.commit()
                print(f"表格 {table_name} 创建成功")
                return True
        except pymysql.Error as e:
            print(f"创建表格失败: {e}")
            if self.connection:
                self.connection.rollback()
            return False

    def insert_lin_data_batch(self, table_name, data_list):
        """批量插入LIN数据"""
        # 验证参数
        if not table_name:
            print("表名无效")
            return 0
        
        if not isinstance(data_list, list):
            print("数据列表格式错误")
            return 0
        
        if not data_list:
            print("数据列表为空")
            return 0
        
        try:
            if not self.connection or not self.connection.open:
                if not self.connect():
                    print("数据库连接失败，无法执行批量插入")
                    return 0

            with self.connection.cursor() as cursor:
                # 批量插入SQL语句
                insert_sql = f"""
                INSERT INTO `{table_name}` (
                    `sequence`, `pid`, `data_hex`, `checksum_hex`, 
                    `checksum_mode`, `data_type`, `timestamp`, `channel`, `event`
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                # 执行批量插入
                cursor.executemany(insert_sql, data_list)
                self.connection.commit()
                print(f"批量插入成功，共插入 {len(data_list)} 条数据")
                return len(data_list)
        except pymysql.Error as e:
            print(f"批量插入失败: {e}")
            if self.connection:
                try:
                    self.connection.rollback()
                except:
                    pass
            # 尝试重新连接并执行
            try:
                if not self.connect():
                    return 0
                with self.connection.cursor() as cursor:
                    insert_sql = f"""
                    INSERT INTO `{table_name}` (
                        `sequence`, `pid`, `data_hex`, `checksum_hex`, 
                        `checksum_mode`, `data_type`, `timestamp`, `channel`, `event`
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """
                    cursor.executemany(insert_sql, data_list)
                    self.connection.commit()
                    print(f"重试批量插入成功，共插入 {len(data_list)} 条数据")
                    return len(data_list)
            except pymysql.Error as e2:
                print(f"重试批量插入失败: {e2}")
                if self.connection:
                    try:
                        self.connection.rollback()
                    except:
                        pass
                return 0

    def delete_all_lin_data_tables(self):
        """删除所有LIN数据表"""
        try:
            if not self.connection or not self.connection.open:
                if not self.connect():
                    print("数据库连接失败，无法删除表")
                    return 0

            with self.connection.cursor() as cursor:
                # 获取所有以lin_data_开头的表
                cursor.execute("SHOW TABLES LIKE 'lin_data_%'")
                tables = cursor.fetchall()
                
                deleted_count = 0
                for table in tables:
                    table_name = list(table.values())[0]
                    try:
                        cursor.execute(f"DROP TABLE IF EXISTS `{table_name}`")
                        deleted_count += 1
                        print(f"删除表 {table_name} 成功")
                    except pymysql.Error as e:
                        print(f"删除表 {table_name} 失败: {e}")
                
                self.connection.commit()
                print(f"共删除 {deleted_count} 个LIN数据表")
                return deleted_count
        except pymysql.Error as e:
            print(f"删除所有表失败: {e}")
            if self.connection:
                self.connection.rollback()
            return 0

    def reset_file_records_auto_increment(self):
        """重置file_records表的auto_increment值为1"""
        try:
            if not self.connection or not self.connection.open:
                if not self.connect():
                    print("数据库连接失败，无法重置auto_increment")
                    return False

            with self.connection.cursor() as cursor:
                # 重置auto_increment值
                cursor.execute("ALTER TABLE file_records AUTO_INCREMENT = 1;")
                self.connection.commit()
                print("成功重置file_records表的auto_increment值为1")
                return True
        except pymysql.Error as e:
            print(f"重置auto_increment失败: {e}")
            if self.connection:
                self.connection.rollback()
            return False

    def get_file_records_count(self):
        """获取file_records表中的记录数"""
        try:
            if not self.connection or not self.connection.open:
                if not self.connect():
                    print("数据库连接失败，无法获取记录数")
                    return 0

            with self.connection.cursor() as cursor:
                cursor.execute("SELECT COUNT(*) as count FROM file_records")
                result = cursor.fetchone()
                return result['count'] if result else 0
        except pymysql.Error as e:
            print(f"获取记录数失败: {e}")
            return 0

    def create_logs_table(self):
        """创建系统日志表"""
        try:
            if not self.connection or not self.connection.open:
                if not self.connect():
                    print("数据库连接失败，无法创建日志表")
                    return False

            with self.connection.cursor() as cursor:
                # 创建日志表
                create_table_sql = """
                CREATE TABLE IF NOT EXISTS `system_logs` (
                    `id` INT PRIMARY KEY AUTO_INCREMENT,
                    `timestamp` DATETIME DEFAULT CURRENT_TIMESTAMP,
                    `level` VARCHAR(20) NOT NULL,
                    `message` VARCHAR(255) NOT NULL,
                    `details` TEXT,
                    `source` VARCHAR(100)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
                """
                cursor.execute(create_table_sql)
                self.connection.commit()
                print("系统日志表创建成功")
                return True
        except pymysql.Error as e:
            print(f"创建日志表失败: {e}")
            if self.connection:
                self.connection.rollback()
            return False

    def add_log(self, level, message, details=None, source=None):
        """添加系统日志"""
        try:
            if not self.connection or not self.connection.open:
                if not self.connect():
                    print("数据库连接失败，无法添加日志")
                    return False

            with self.connection.cursor() as cursor:
                # 插入日志记录
                insert_sql = """
                INSERT INTO `system_logs` (`level`, `message`, `details`, `source`) 
                VALUES (%s, %s, %s, %s)
                """
                cursor.execute(insert_sql, (level, message, details, source))
                self.connection.commit()
                return True
        except pymysql.Error as e:
            print(f"添加日志失败: {e}")
            if self.connection:
                self.connection.rollback()
            return False

    def get_logs(self, limit=50):
        """获取系统日志"""
        try:
            if not self.connection or not self.connection.open:
                if not self.connect():
                    print("数据库连接失败，无法获取日志")
                    return []

            with self.connection.cursor() as cursor:
                # 查询日志记录，按时间倒序
                select_sql = """
                SELECT `id`, `timestamp`, `level`, `message`, `details`, `source` 
                FROM `system_logs` 
                ORDER BY `timestamp` DESC 
                LIMIT %s
                """
                cursor.execute(select_sql, (limit,))
                logs = cursor.fetchall()
                return logs
        except pymysql.Error as e:
            print(f"获取日志失败: {e}")
            return []

    def clear_logs(self):
        """清空系统日志"""
        try:
            if not self.connection or not self.connection.open:
                if not self.connect():
                    print("数据库连接失败，无法清空日志")
                    return False

            with self.connection.cursor() as cursor:
                # 清空日志表
                cursor.execute("DELETE FROM `system_logs`")
                self.connection.commit()
                print("系统日志清空成功")
                return True
        except pymysql.Error as e:
            print(f"清空日志失败: {e}")
            if self.connection:
                self.connection.rollback()
            return False


from flask_sqlalchemy import SQLAlchemy  # 确保正确导入

db = SQLAlchemy()  # 正确实例化


class FileRecord(db.Model):
    __tablename__ = 'file_records'

    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    size = db.Column(db.Integer, nullable=False)
    rows = db.Column(db.Integer, nullable=False)
    columns = db.Column(db.Integer, nullable=False)
    upload_time = db.Column(db.DateTime, default=db.func.current_timestamp())
    status = db.Column(db.String(20), default='uploaded')
    table_name = db.Column(db.String(255), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "filename": self.filename,
            "size": self.size,
            "rows": self.rows,
            "columns": self.columns,
            "upload_time": self.upload_time.isoformat(),
            "status": self.status,
            "table_name": self.table_name
        }


# 创建数据库实例
mysql_db = Database()