import pymysql
import re
from datetime import datetime

class LINProcessor:
    """LIN协议数据处理器"""
    
    def __init__(self, db):
        self.db = db
        self.devices_count = 15
        self.segments_per_device = 3  # 绿、黄、红
        self.values_per_segment = 3  # 每个段3个值
    
    def create_device_tables(self):
        """创建15个设备的数据表"""
        try:
            for device_id in range(1, self.devices_count + 1):
                table_name = f"device_{device_id}"
                if not self.db.check_table_exists(table_name):
                    self._create_device_table(table_name)
            return True
        except Exception as e:
            print(f"创建设备表失败: {e}")
            return False
    
    def _create_device_table(self, table_name):
        """创建单个设备数据表"""
        create_table_sql = f"""
        CREATE TABLE IF NOT EXISTS `{table_name}` (
            `id` INT PRIMARY KEY AUTO_INCREMENT,
            `cycle_id` INT,
            `timestamp` VARCHAR(50),
            `green_1` INT,
            `green_2` INT,
            `green_3` INT,
            `yellow_1` INT,
            `yellow_2` INT,
            `yellow_3` INT,
            `red_1` INT,
            `red_2` INT,
            `red_3` INT,
            `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """
        
        try:
            if not self.db.connection or not self.db.connection.open:
                self.db.connect()
            
            with self.db.connection.cursor() as cursor:
                cursor.execute(create_table_sql)
                self.db.connection.commit()
                print(f"设备表 {table_name} 创建成功")
        except Exception as e:
            print(f"创建设备表 {table_name} 失败: {e}")
    
    def create_cycle_table(self):
        """创建周期表"""
        table_name = "lin_cycles"
        try:
            if not self.db.check_table_exists(table_name):
                create_table_sql = f"""
                CREATE TABLE IF NOT EXISTS `{table_name}` (
                    `id` INT PRIMARY KEY AUTO_INCREMENT,
                    `cycle_number` INT,
                    `start_time` VARCHAR(50),
                    `end_time` VARCHAR(50),
                    `status` VARCHAR(20),
                    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
                """
                
                if not self.db.connection or not self.db.connection.open:
                    self.db.connect()
                
                with self.db.connection.cursor() as cursor:
                    cursor.execute(create_table_sql)
                    self.db.connection.commit()
                    print(f"周期表 {table_name} 创建成功")
            return True
        except Exception as e:
            print(f"创建周期表失败: {e}")
            return False
    
    def parse_lin_data(self, data_hex):
        """解析LIN数据帧"""
        try:
            # 去除空格
            data_hex = data_hex.strip()
            # 分割数据
            parts = data_hex.split()
            
            if len(parts) < 8:
                return None
            
            # 解析帧头
            frame_header = parts[0] + parts[1]
            if len(frame_header) < 4:
                return None
            frame_id = frame_header[3]  # 第四位代表帧号
            
            # 解析数据部分
            data_parts = parts[2:8]
            data_groups = []
            
            for i in range(0, len(data_parts), 2):
                if i + 1 < len(data_parts):
                    # 确保数据部分是有效的十六进制
                    hex_value = data_parts[i] + data_parts[i+1]
                    if all(c in '0123456789ABCDEFabcdef' for c in hex_value):
                        data_groups.append(hex_value.upper())
            
            # 只有当有数据组时才返回
            if data_groups:
                return {
                    "frame_id": frame_id,
                    "data_groups": data_groups
                }
            return None
        except Exception as e:
            print(f"解析LIN数据失败: {e}")
            return None
    
    def hex_to_decimal(self, hex_str, reverse=False):
        """十六进制转十进制，支持反转处理"""
        try:
            # 确保输入是字符串
            if not isinstance(hex_str, str):
                return 0
            
            # 去除空格并转换为大写
            hex_str = hex_str.strip().upper()
            
            # 验证是否是有效的十六进制
            if not all(c in '0123456789ABCDEF' for c in hex_str):
                return 0
            
            # 反转处理
            if reverse and len(hex_str) == 4:
                hex_str = hex_str[2:] + hex_str[:2]
            
            return int(hex_str, 16)
        except Exception as e:
            print(f"十六进制转换失败: {e}")
            return 0
    
    def detect_cycle_end(self, pid):
        """检测通信周期结束"""
        # 检测 20 和 3C 指令相邻出现
        return pid in ['20 [20]', '3C [3C]']
    
    def process_device_data(self, device_id, cycle_id, timestamp, green_data, yellow_data, red_data, max_retries=3):
        """处理单个设备的数据"""
        # 验证设备ID范围
        if not 1 <= device_id <= 15:
            print(f"设备ID {device_id} 超出范围 (1-15)")
            return False
        
        table_name = f"device_{device_id}"
        
        for retry in range(max_retries):
            try:
                if not self.db.connection or not self.db.connection.open:
                    if not self.db.connect():
                        print(f"数据库连接失败，无法处理设备 {device_id} 数据")
                        continue
                
                # 检查表是否存在，如果不存在则创建
                if not self.db.check_table_exists(table_name):
                    self._create_device_table(table_name)
                
                # 验证数据类型
                if not isinstance(green_data, list) or not isinstance(yellow_data, list) or not isinstance(red_data, list):
                    print(f"设备 {device_id} 数据格式错误")
                    return False
                
                # 转换数据
                green_values = []
                for d in green_data:
                    value = self.hex_to_decimal(d)
                    green_values.append(value)
                
                yellow_values = []
                for d in yellow_data:
                    value = self.hex_to_decimal(d, reverse=True)
                    yellow_values.append(value)
                
                red_values = []
                for d in red_data:
                    value = self.hex_to_decimal(d, reverse=True)
                    red_values.append(value)
                
                # 确保数据长度正确
                while len(green_values) < 3:
                    green_values.append(0)
                while len(yellow_values) < 3:
                    yellow_values.append(0)
                while len(red_values) < 3:
                    red_values.append(0)
                
                # 限制数据长度，只取前3个值
                green_values = green_values[:3]
                yellow_values = yellow_values[:3]
                red_values = red_values[:3]
                
                # 插入数据
                insert_sql = f"""
                INSERT INTO `{table_name}` (
                    cycle_id, timestamp, 
                    green_1, green_2, green_3, 
                    yellow_1, yellow_2, yellow_3, 
                    red_1, red_2, red_3
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                
                with self.db.connection.cursor() as cursor:
                    cursor.execute(insert_sql, (
                        cycle_id, timestamp, 
                        green_values[0], green_values[1], green_values[2],
                        yellow_values[0], yellow_values[1], yellow_values[2],
                        red_values[0], red_values[1], red_values[2]
                    ))
                    self.db.connection.commit()
                    return True
            except Exception as e:
                print(f"处理设备 {device_id} 数据失败 (重试 {retry+1}/{max_retries}): {e}")
                if retry == max_retries - 1:
                    print(f"达到最大重试次数，跳过设备 {device_id} 数据处理")
                    return False
                # 等待一小段时间后重试
                import time
                time.sleep(0.5)
    
    def add_cycle_record(self, cycle_number, start_time, end_time, max_retries=3):
        """添加周期记录"""
        table_name = "lin_cycles"
        
        # 验证参数
        if not isinstance(cycle_number, int) or cycle_number < 1:
            print(f"周期号 {cycle_number} 无效")
            return 0
        
        if not isinstance(start_time, str) or not start_time:
            print("开始时间无效")
            return 0
        
        if not isinstance(end_time, str) or not end_time:
            print("结束时间无效")
            return 0
        
        for retry in range(max_retries):
            try:
                if not self.db.connection or not self.db.connection.open:
                    if not self.db.connect():
                        print("数据库连接失败，无法添加周期记录")
                        continue
                
                # 检查表是否存在，如果不存在则创建
                if not self.db.check_table_exists(table_name):
                    if not self.create_cycle_table():
                        print("创建周期表失败，无法添加周期记录")
                        continue
                
                insert_sql = """
                INSERT INTO `lin_cycles` (
                    cycle_number, start_time, end_time, status
                ) VALUES (%s, %s, %s, %s)
                """
                
                with self.db.connection.cursor() as cursor:
                    cursor.execute(insert_sql, (
                        cycle_number, start_time, end_time, "completed"
                    ))
                    self.db.connection.commit()
                    return cursor.lastrowid
            except Exception as e:
                print(f"添加周期记录失败 (重试 {retry+1}/{max_retries}): {e}")
                if retry == max_retries - 1:
                    print("达到最大重试次数，跳过周期记录添加")
                    return 0
                # 等待一小段时间后重试
                import time
                time.sleep(0.5)
