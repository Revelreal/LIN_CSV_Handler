import os
from database import db, FileRecord, mysql_db
from sqlalchemy import text

# 直接定义log_print函数，避免循环导入
import queue

# 创建全局日志队列，设置最大容量为10000，避免内存溢出
log_queue = queue.Queue(maxsize=10000)

def log_print(*args, **kwargs):
    message = ' '.join(map(str, args))
    print(message, **kwargs)
    try:
        # 使用非阻塞方式放入队列，避免队列满时阻塞
        log_queue.put(message, block=False)
    except queue.Full:
        # 队列满时，移除最早的消息，再放入新消息
        try:
            log_queue.get_nowait()
            log_queue.put(message, block=False)
        except:
            pass

# 获取文件记录数
def get_file_record_count():
    try:
        count = db.session.query(FileRecord).count()
        return count
    except Exception as e:
        print(f"获取file_record记录数失败: {str(e)}")
        return 0

# 批量插入数据
def batch_insert_data(table_name, data_list):
    inserted_rows = 0
    insert_progress = []

    if data_list:
        batch_size = 500
        total_batches = (len(data_list) + batch_size - 1) // batch_size
        progress_interval = 10
        
        log_print(f"开始插入数据到表 {table_name}")
        log_print(f"总数据行数: {len(data_list)}")
        log_print(f"批处理大小: {batch_size}")
        log_print(f"总批次数: {total_batches}")
        log_print("=" * 60)
        
        for batch_idx in range(total_batches):
            start_idx = batch_idx * batch_size
            end_idx = min((batch_idx + 1) * batch_size, len(data_list))
            batch_data = data_list[start_idx:end_idx]
            
            try:
                # 确保数据库连接正常
                if not mysql_db.connection or not mysql_db.connection.open:
                    mysql_db.connect()
                
                batch_result = mysql_db.insert_lin_data_batch(table_name, batch_data)
                inserted_rows += batch_result
                
                # 计算进度百分比
                percentage = (inserted_rows / len(data_list)) * 100
                
                # 记录插入进度
                current_progress = {
                    "batch": batch_idx + 1,
                    "total_batches": total_batches,
                    "inserted_rows": inserted_rows,
                    "total_rows": len(data_list),
                    "percentage": percentage
                }
                insert_progress.append(current_progress)
                
                # 输出详细的进度日志
                log_print(f"批次: {batch_idx + 1}/{total_batches}")
                log_print(f"处理范围: {start_idx + 1}-{end_idx}")
                log_print(f"本批次插入: {batch_result} 行")
                log_print(f"累计插入: {inserted_rows}/{len(data_list)} 行")
                log_print(f"进度: {percentage:.2f}%")
                log_print("-" * 60)
            except Exception as e:
                # 尝试重新连接数据库
                try:
                    mysql_db.connect()
                except:
                    pass
                # 继续处理下一批次
                log_print(f"批次 {batch_idx + 1} 处理失败: {str(e)}")
                log_print("继续处理下一批次...")
                log_print("-" * 60)
                continue
        
        log_print(f"数据插入完成!")
        log_print(f"最终插入行数: {inserted_rows}/{len(data_list)}")
        log_print(f"完成百分比: {(inserted_rows / len(data_list)) * 100:.2f}%")
        log_print("=" * 60)
    else:
        log_print("没有数据需要插入")
    
    return inserted_rows, insert_progress

# 删除文件记录和对应的数据表
def delete_file_record(file_id, app):
    try:
        # 查询文件记录
        file_record = FileRecord.query.get_or_404(file_id)
        table_name = file_record.table_name
        filename = file_record.filename
        
        # 删除对应的文件
        # 确保路径正确，使用os.path.join
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
                print(f"文件删除成功: {file_path}")
            except Exception as e:
                print(f"删除文件失败: {str(e)}")
                # 继续执行，即使文件删除失败也删除数据库记录
        
        # 删除对应的数据表
        if table_name:
            try:
                # 确保数据库连接成功
                if not mysql_db.connection or not mysql_db.connection.open:
                    mysql_db.connect()
                
                try:
                    with mysql_db.connection.cursor() as cursor:
                        cursor.execute(f"DROP TABLE IF EXISTS `{table_name}`")
                        mysql_db.connection.commit()
                    print(f"数据表删除成功: {table_name}")
                except Exception as e:
                    print(f"删除数据表失败: {str(e)}")
                    # 继续执行，即使数据表删除失败也删除数据库记录
            except Exception as e:
                print(f"数据库操作失败: {str(e)}")
                # 继续执行，即使数据库操作失败也删除数据库记录
        
        # 删除文件记录
        db.session.delete(file_record)
        db.session.commit()
        
        # 直接返回成功，避免数据库操作
        return True
    except Exception as e:
        print(f"删除文件失败: {str(e)}")
        return False

# 删除所有LIN数据表和对应的文件记录
def delete_all_tables(app):
    try:
        # 确保数据库连接成功
        if not mysql_db.connection or not mysql_db.connection.open:
            if not mysql_db.connect():
                return False, 0, 0
        
        # 删除所有LIN数据表
        deleted_tables = mysql_db.delete_all_lin_data_tables()
        
        # 删除对应的文件记录
        file_records = FileRecord.query.filter(FileRecord.table_name.like('lin_data_%')).all()
        deleted_records = 0
        
        for record in file_records:
            try:
                # 删除对应的文件
                file_path = app.config['UPLOAD_FOLDER'] + '/' + record.filename
                if os.path.exists(file_path):
                    os.remove(file_path)
                
                # 删除文件记录
                db.session.delete(record)
                deleted_records += 1
            except Exception as e:
                continue
        
        db.session.commit()
        
        # 重置file_records表的auto_increment值为1
        mysql_db.reset_file_records_auto_increment()
        
        return True, deleted_tables, deleted_records
    except Exception as e:
        print(f"删除所有表失败: {str(e)}")
        return False, 0, 0

# 获取设备数据
def get_device_data(device_id):
    try:
        if device_id < 1 or device_id > 15:
            return False, "设备ID必须在1-15之间"
        
        table_name = f"device_{device_id}"
        
        if not mysql_db.check_table_exists(table_name):
            return False, f"设备 {device_id} 的数据表不存在"
        
        # 查询设备数据
        query = f"""
        SELECT 
            id, cycle_id, timestamp, 
            green_1, green_2, green_3, 
            yellow_1, yellow_2, yellow_3, 
            red_1, red_2, red_3 
        FROM `{table_name}` 
        ORDER BY timestamp ASC
        """
        
        # 添加重试逻辑
        max_retries = 3
        results = []
        for retry in range(max_retries):
            try:
                if not mysql_db.connection or not mysql_db.connection.open:
                    mysql_db.connect()
                
                with mysql_db.connection.cursor() as cursor:
                    cursor.execute(query)
                    results = cursor.fetchall()
                break
            except Exception as e:
                if retry == max_retries - 1:
                    raise
                import time
                time.sleep(1)
        
        # 转换数据格式
        device_data = []
        for idx, row in enumerate(results, 1):
            device_data.append({
                "index": idx,
                "id": row['id'],
                "cycle_id": row['cycle_id'],
                "timestamp": row['timestamp'],
                "green_1": row['green_1'],
                "green_2": row['green_2'],
                "green_3": row['green_3'],
                "yellow_1": row['yellow_1'],
                "yellow_2": row['yellow_2'],
                "yellow_3": row['yellow_3'],
                "red_1": row['red_1'],
                "red_2": row['red_2'],
                "red_3": row['red_3']
            })
        
        return True, device_data
    except Exception as e:
        print(f"获取设备数据失败: {str(e)}")
        return False, str(e)

# 删除所有device进制转换数据
def delete_device_data():
    try:
        deleted_tables = 0
        
        # 确保数据库连接成功
        if not mysql_db.connection or not mysql_db.connection.open:
            if not mysql_db.connect():
                return False, 0
        
        # 删除15个设备表
        for device_id in range(1, 16):
            table_name = f"device_{device_id}"
            try:
                with mysql_db.connection.cursor() as cursor:
                    cursor.execute(f"DROP TABLE IF EXISTS `{table_name}`")
                    mysql_db.connection.commit()
                deleted_tables += 1
            except Exception as e:
                # 尝试重新连接
                if not mysql_db.connection or not mysql_db.connection.open:
                    if not mysql_db.connect():
                        break
                continue
        
        # 删除周期表
        try:
            if not mysql_db.connection or not mysql_db.connection.open:
                if not mysql_db.connect():
                    return False, deleted_tables
            
            with mysql_db.connection.cursor() as cursor:
                cursor.execute("DROP TABLE IF EXISTS `lin_cycles`")
                mysql_db.connection.commit()
        except Exception as e:
            pass
        
        return True, deleted_tables
    except Exception as e:
        print(f"删除设备数据失败: {str(e)}")
        return False, 0

# 获取系统日志
def get_system_logs():
    try:
        # 确保日志表存在
        mysql_db.create_logs_table()
        
        # 获取日志
        logs = mysql_db.get_logs(limit=50)
        
        # 格式化日志数据
        formatted_logs = []
        for log in logs:
            formatted_logs.append({
                "id": log['id'],
                "timestamp": log['timestamp'].strftime('%Y-%m-%d %H:%M:%S') if hasattr(log['timestamp'], 'strftime') else str(log['timestamp']),
                "level": log['level'],
                "message": log['message'],
                "details": log['details'],
                "source": log['source']
            })
        
        return True, formatted_logs
    except Exception as e:
        print(f"获取日志失败: {str(e)}")
        return False, str(e)

# 清空系统日志
def clear_system_logs():
    try:
        # 清空日志
        success = mysql_db.clear_logs()
        
        if success:
            # 添加操作日志
            mysql_db.add_log(
                level="info",
                message="系统日志已清空",
                source="clear_logs"
            )
        
        return success
    except Exception as e:
        print(f"清空日志失败: {str(e)}")
        return False
