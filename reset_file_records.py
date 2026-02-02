#!/usr/bin/env python3
"""
重置file_records表
"""

from database import mysql_db

def delete_all_file_records():
    """删除file_records表中的所有记录"""
    print("开始删除file_records表中的所有记录...")
    
    # 连接数据库
    if not mysql_db.connect():
        print("数据库连接失败，无法执行操作")
        return False
    
    try:
        # 执行删除操作
        query = "DELETE FROM file_records"  # 删除所有记录
        result = mysql_db.execute_command(query)
        
        if result != -1:
            print(f"成功删除 {result} 条记录")
            return True
        else:
            print("删除记录失败")
            return False
    except Exception as e:
        print(f"执行操作时出错: {e}")
        return False
    finally:
        mysql_db.close()

def reset_auto_increment():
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

def verify_reset():
    """验证重置结果"""
    print("验证重置结果...")
    
    # 连接数据库
    if not mysql_db.connect():
        print("数据库连接失败，无法执行操作")
        return
    
    try:
        # 检查表是否为空
        query = "SELECT COUNT(*) as count FROM file_records"
        result = mysql_db.execute_query(query)
        
        if result:
            count = result[0]['count']
            print(f"file_records表中的记录数: {count}")
        
        # 检查auto_increment值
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
    except Exception as e:
        print(f"执行操作时出错: {e}")
    finally:
        mysql_db.close()

if __name__ == "__main__":
    # 步骤1: 删除所有记录
    delete_success = delete_all_file_records()
    
    if delete_success:
        # 步骤2: 重置auto_increment
        reset_success = reset_auto_increment()
        
        if reset_success:
            # 步骤3: 验证结果
            verify_reset()
            print("\n重置完成！file_records表现在为空，新记录将从ID 1开始")
        else:
            print("重置auto_increment失败")
    else:
        print("删除记录失败")
