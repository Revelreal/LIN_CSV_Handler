from lin_processor import LINProcessor
from datetime import datetime

# 处理LIN协议BSM自动寻址数据
def process_lin_data(file_id, file_record, app):
    def generate():
        try:
            # 创建应用程序上下文
            with app.app_context():
                # 初始化LIN处理器
                lin_processor = LINProcessor(mysql_db)
                
                # 创建必要的数据库表
                lin_processor.create_cycle_table()
                lin_processor.create_device_tables()

                # 读取CSV文件
                file_path = app.config['UPLOAD_FOLDER'] + '/' + file_record.filename
                
                # 尝试不同的编码读取文件
                encodings = ['utf-8', 'gbk', 'latin1']
                file_lines = []
                
                for encoding in encodings:
                    try:
                        with open(file_path, 'r', encoding=encoding) as f:
                            file_lines = f.readlines()
                        break
                    except Exception as e:
                        continue
                
                if not file_lines:
                    yield f"data: {{\"status\": \"error\", \"message\": \"无法读取文件内容\"}}\n\n"
                    return
                
                # 估算总周期数
                total_lines = len(file_lines)
                # 基于经验值估算：每行大约对应0.01个周期，或者根据文件大小估算
                estimated_total_cycles = max(1, min(500, int(total_lines * 0.01)))
                
                # 发送初始化信息
                yield f"data: {{\"status\": \"processing\", \"message\": \"开始处理数据\", \"estimated_total_cycles\": {estimated_total_cycles}}}\n\n"
                
                # 处理数据
                processed_cycles = 0
                processed_devices = 0
                current_cycle = {
                    "start_time": None,
                    "end_time": None,
                    "devices_data": {}
                }
                
                # 初始化设备数据
                for device_id in range(1, 16):
                    current_cycle["devices_data"][device_id] = {
                        "green": [],
                        "yellow": [],
                        "red": []
                    }
                
                # 逐行处理
                skip_lines = 0
                device_index = 0
                segment_index = 0  # 0: 绿, 1: 黄, 2: 红
                
                for line_num, line in enumerate(file_lines):
                    line = line.strip()
                    if not line:
                        skip_lines += 1
                        continue
                    
                    # 跳过文件说明和表头
                    if 'USB2CAN' in line or 'Display List File' in line or '序号' in line:
                        skip_lines += 1
                        continue
                    
                    # 分割CSV行
                    import csv
                    reader = csv.reader([line])
                    row_data = next(reader)
                    
                    if len(row_data) >= 9:
                        sequence = row_data[0]
                        pid = row_data[1]
                        data_hex = row_data[2]
                        timestamp = row_data[6]
                        
                        # 检测周期结束
                        if lin_processor.detect_cycle_end(pid):
                            if current_cycle["start_time"]:
                                current_cycle["end_time"] = timestamp
                                # 处理当前周期数据
                                cycle_id = lin_processor.add_cycle_record(
                                    processed_cycles + 1,
                                    current_cycle["start_time"],
                                    current_cycle["end_time"]
                                )
                                
                                # 处理每个设备的数据
                                for device_id, device_data in current_cycle["devices_data"].items():
                                    if device_data["green"] or device_data["yellow"] or device_data["red"]:
                                        lin_processor.process_device_data(
                                            device_id,
                                            cycle_id,
                                            current_cycle["start_time"],
                                            device_data["green"],
                                            device_data["yellow"],
                                            device_data["red"]
                                        )
                                        processed_devices += 1
                                
                                processed_cycles += 1
                                
                                # 发送进度信息
                                yield f"data: {{\"status\": \"processing\", \"message\": \"处理中\", \"current_cycle\": {processed_cycles}, \"estimated_total_cycles\": {estimated_total_cycles}}}\n\n"
                                
                                # 重置周期数据
                                current_cycle = {
                                    "start_time": None,
                                    "end_time": None,
                                    "devices_data": {}
                                }
                                for device_id in range(1, 16):
                                    current_cycle["devices_data"][device_id] = {
                                        "green": [],
                                        "yellow": [],
                                        "red": []
                                    }
                    
                    # 解析LIN数据
                    parsed_data = lin_processor.parse_lin_data(data_hex)
                    if parsed_data and parsed_data["frame_id"] == "1":  # 只处理第一帧
                        # 确定设备和段
                        device_id = (device_index % 15) + 1
                        segment = ["green", "yellow", "red"][segment_index % 3]
                        
                        # 存储数据
                        if parsed_data["data_groups"]:
                            current_cycle["devices_data"][device_id][segment].extend(parsed_data["data_groups"])
                        
                        # 更新索引
                        device_index += 1
                        if device_index % 15 == 0:
                            segment_index += 1
                        
                        # 设置周期开始时间
                        if not current_cycle["start_time"]:
                            current_cycle["start_time"] = timestamp
                
                # 处理最后一个周期
                if current_cycle["start_time"]:
                    current_cycle["end_time"] = timestamp
                    cycle_id = lin_processor.add_cycle_record(
                        processed_cycles + 1,
                        current_cycle["start_time"],
                        current_cycle["end_time"]
                    )
                    
                    for device_id, device_data in current_cycle["devices_data"].items():
                        if device_data["green"] or device_data["yellow"] or device_data["red"]:
                            lin_processor.process_device_data(
                                device_id,
                                cycle_id,
                                current_cycle["start_time"],
                                device_data["green"],
                                device_data["yellow"],
                                device_data["red"]
                            )
                            processed_devices += 1
                    
                    processed_cycles += 1
                    # 发送最终进度信息
                    yield f"data: {{\"status\": \"processing\", \"message\": \"处理中\", \"current_cycle\": {processed_cycles}, \"estimated_total_cycles\": {estimated_total_cycles}}}\n\n"
                
                # 基础数据处理结果
                basic_info = {
                    "filename": file_record.filename,
                    "total_rows": len(file_lines),
                    "skipped_rows": skip_lines,
                    "processed_rows": len(file_lines) - skip_lines
                }

                # LIN协议数据处理结果
                lin_processing = {
                    "device_count": 15,
                    "processed_cycles": processed_cycles,
                    "estimated_total_cycles": estimated_total_cycles,
                    "processed_devices": processed_devices,
                    "processing_status": "completed",
                    "processed_at": datetime.now().isoformat()
                }

                # 生成处理结果
                result = {
                    "basic_info": basic_info,
                    "lin_processing": lin_processing,
                    "status": "success"
                }

                # 更新文件状态
                file_record.status = "processed"
                db.session.commit()

                # 发送最终结果
                yield f"data: {json.dumps(result)}\n\n"
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            yield f"data: {{\"status\": \"error\", \"message\": \"{str(e)}\"}}\n\n"
    
    # 添加必要的导入
    import json
    from database import mysql_db, db
    
    # 返回流式响应
    return app.response_class(generate(), mimetype='text/event-stream')
