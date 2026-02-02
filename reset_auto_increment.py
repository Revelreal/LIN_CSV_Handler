#!/usr/bin/env python3
"""
重置file_records表的auto_increment值
"""

from database import mysql_db

def reset_file_records_auto_increment():
    """重置file_records表的auto_increment值为1"""
    print("开始重置file_records表的auto_increment值...")
    
    # 连接数据库
    if not mysql_db.connect():
        print("数据库连接失败，无法执行操作")
        return False
    
    try:
        # 执行重置auto_increment的SQL命令
        query = "ALTER TABLE file_records AUTO_INCREMENT = 1;"
        result = mysql_db.execute_command(query)
        
        if result != -1:
            print("成功重置file_records表的auto_increment值为1")
            return True
        else:
            print("重置auto_increment值失败")
            return False
    except Exception as e:
        print(f"执行操作时出错: {e}")
        return False
    finally:
        mysql_db.close()

def get_current_auto_increment():
    """获取当前file_records表的auto_increment值"""
    print("获取当前file_records表的auto_increment值...")
    
    if not mysql_db.connect():
        print("数据库连接失败，无法执行操作")
        return None
    
    try:
        query = """
        SELECT AUTO_INCREMENT 
        FROM information_schema.TABLES 
        WHERE TABLE_SCHEMA = DATABASE() 
        AND TABLE_NAME = 'file_records';
        """
        result = mysql_db.execute_query(query)
        
        if result:
            auto_increment = result[0]['AUTO_INCREMENT']
            print(f"当前file_records表的auto_increment值: {auto_increment}")
            return auto_increment
        else:
            print("获取auto_increment值失败")
            return None
    except Exception as e:
        print(f"执行操作时出错: {e}")
        return None
    finally:
        mysql_db.close()

if __name__ == "__main__":
    # 获取当前值
    current_value = get_current_auto_increment()
    
    # 重置值
    if current_value is not None:
        success = reset_file_records_auto_increment()
        
        if success:
            # 再次获取值以验证
            new_value = get_current_auto_increment()
            print(f"操作完成: 从 {current_value} 重置为 {new_value}")
        else:
            print("操作失败")
    else:
        print("无法获取当前auto_increment值，操作中止")
