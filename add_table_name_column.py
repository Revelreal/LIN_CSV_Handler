# 添加table_name字段到file_records表
from database import mysql_db

if __name__ == '__main__':
    try:
        # 连接数据库
        if mysql_db.connect():
            print("数据库连接成功")
            
            # 执行SQL语句添加字段
            with mysql_db.connection.cursor() as cursor:
                # 检查字段是否已存在
                cursor.execute("SHOW COLUMNS FROM file_records LIKE 'table_name'")
                result = cursor.fetchone()
                
                if not result:
                    # 添加字段
                    cursor.execute("ALTER TABLE file_records ADD COLUMN table_name VARCHAR(255) NULL")
                    mysql_db.connection.commit()
                    print("字段table_name添加成功")
                else:
                    print("字段table_name已存在")
                    
        else:
            print("数据库连接失败")
    except Exception as e:
        print(f"执行失败: {e}")
    finally:
        # 关闭连接
        mysql_db.close()