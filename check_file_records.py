#!/usr/bin/env python3
"""
检查file_records表中的数据
"""

from database import mysql_db

def check_file_records():
    """检查file_records表中的数据"""
    print("开始检查file_records表中的数据...")
    
    # 连接数据库
    if not mysql_db.connect():
        print("数据库连接失败，无法执行操作")
        return
    
    try:
        # 查询所有记录
        query = "SELECT * FROM file_records ORDER BY id DESC"  # 按ID降序排列，先看最大的ID
        result = mysql_db.execute_query(query)
        
        if result:
            print(f"file_records表中共有 {len(result)} 条记录")
            print("\n最新的几条记录:")
            # 只显示前5条记录
            for i, record in enumerate(result[:5]):
                print(f"记录 {i+1}:")
                print(f"  ID: {record['id']}")
                print(f"  文件名: {record['filename']}")
                print(f"  大小: {record['size']}")
                print(f"  行数: {record['rows']}")
                print(f"  列数: {record['columns']}")
                print(f"  上传时间: {record['upload_time']}")
                print(f"  状态: {record['status']}")
                print(f"  表名: {record['table_name']}")
                print()
            
            # 获取最大ID
            max_id = max([record['id'] for record in result])
            print(f"最大ID值: {max_id}")
        else:
            print("file_records表为空")
    except Exception as e:
        print(f"执行操作时出错: {e}")
    finally:
        mysql_db.close()

def get_max_id():
    """获取file_records表中的最大ID"""
    print("获取file_records表中的最大ID...")
    
    if not mysql_db.connect():
        print("数据库连接失败，无法执行操作")
        return None
    
    try:
        query = "SELECT MAX(id) as max_id FROM file_records"
        result = mysql_db.execute_query(query)
        
        if result:
            max_id = result[0]['max_id']
            print(f"最大ID值: {max_id}")
            return max_id
        else:
            print("获取最大ID失败")
            return None
    except Exception as e:
        print(f"执行操作时出错: {e}")
        return None
    finally:
        mysql_db.close()

if __name__ == "__main__":
    check_file_records()
    get_max_id()
