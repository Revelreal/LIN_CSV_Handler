import csv
import os

# 解析CSV文件
def parse_csv_file(filepath):
    data_list = []
    skipped_rows = 0
    processed_rows = 0
    file_description_skipped = False
    header_skipped = False
    
    # 尝试不同的编码读取文件
    encodings = ['utf-8', 'gbk', 'latin1']
    file_lines = []
    
    for encoding in encodings:
        try:
            with open(filepath, 'r', encoding=encoding) as f:
                file_lines = f.readlines()
            break
        except Exception as e:
            continue
    
    if not file_lines:
        raise Exception("无法读取文件内容")
    
    # 逐行处理数据
    for line_num, line in enumerate(file_lines):
        processed_rows += 1
        
        # 跳过空行
        line = line.strip()
        if not line:
            skipped_rows += 1
            continue
        
        # 跳过文件说明行
        if not file_description_skipped:
            if 'USB2CAN' in line or 'Display List File' in line:
                file_description_skipped = True
                skipped_rows += 1
                continue
        
        # 跳过列名行
        if not header_skipped:
            if '序号' in line and 'ID[PID]' in line:
                header_skipped = True
                skipped_rows += 1
                continue
        
        # 分割CSV行
        try:
            reader = csv.reader([line])
            row_data = next(reader)
            
            if len(row_data) >= 9:
                # 解析数据
                sequence = None
                if row_data[0]:
                    try:
                        sequence = int(row_data[0])
                    except ValueError:
                        skipped_rows += 1
                        continue
                
                data_row = (
                    sequence,  # sequence
                    row_data[1] if row_data[1] else '',  # pid
                    row_data[2] if row_data[2] else '',  # data_hex
                    row_data[3] if row_data[3] else '',  # checksum_hex
                    row_data[4] if row_data[4] else '',  # checksum_mode
                    row_data[5] if row_data[5] else '',  # data_type
                    row_data[6] if row_data[6] else '',  # timestamp
                    row_data[7] if row_data[7] else '',  # channel
                    row_data[8] if len(row_data) > 8 else ''  # event
                )
                
                data_list.append(data_row)
            else:
                skipped_rows += 1
        except Exception as e:
            skipped_rows += 1
            continue
    
    return data_list, skipped_rows, processed_rows, len(file_lines)

# 备用解析方法
def parse_csv_file_alt(file_lines):
    simple_data_list = []
    
    for line_num, line in enumerate(file_lines):
        line = line.strip()
        if not line:
            continue
        
        # 跳过文件说明和表头
        if 'USB2CAN' in line or 'Display List File' in line or '序号' in line:
            continue
        
        # 分割CSV行
        try:
            import csv
            reader = csv.reader([line])
            row_data = next(reader)
            
            if len(row_data) >= 9:
                try:
                    sequence = int(row_data[0])
                    data_row = (
                        sequence,
                        row_data[1] if row_data[1] else '',
                        row_data[2] if row_data[2] else '',
                        row_data[3] if row_data[3] else '',
                        row_data[4] if row_data[4] else '',
                        row_data[5] if row_data[5] else '',
                        row_data[6] if row_data[6] else '',
                        row_data[7] if row_data[7] else '',
                        row_data[8] if len(row_data) > 8 else ''
                    )
                    simple_data_list.append(data_row)
                except (ValueError, TypeError):
                    continue
        except Exception as e:
            continue
    
    return simple_data_list

# 创建预览数据
def create_preview_data(data_list):
    preview_columns = ['序号', 'ID[PID]', '数据[HEX]', '校验和[HEX]', '校验和模式', '数据类型', '时间戳', '通道', '事件']
    preview_rows = []
    
    # 从解析的数据中创建预览行
    for row in data_list[:5]:  # 只取前5行
        preview_row = {
            '序号': row[0],
            'ID[PID]': row[1],
            '数据[HEX]': row[2],
            '校验和[HEX]': row[3],
            '校验和模式': row[4],
            '数据类型': row[5],
            '时间戳': row[6],
            '通道': row[7],
            '事件': row[8]
        }
        preview_rows.append(preview_row)
    
    return preview_columns, preview_rows
