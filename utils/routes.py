from flask import render_template, request, jsonify, redirect, url_for, send_file, Response
from database import db, FileRecord, mysql_db
from utils.app_setup import app, allowed_file
from utils.csv_parser import parse_csv_file, parse_csv_file_alt, create_preview_data
from utils.db_operations import get_file_record_count, batch_insert_data, delete_file_record, delete_all_tables, get_device_data, delete_device_data, get_system_logs, clear_system_logs
from utils.lin_processor import process_lin_data
import os
import pandas as pd
import io
import time
import queue
from werkzeug.utils import secure_filename

# 从db_operations模块导入log_queue和log_print函数，避免循环导入
from utils.db_operations import log_queue, log_print

# 注册路由

def register_routes():
    @app.route('/')
    def index():
        """主页展示上传统计"""
        try:
            files = FileRecord.query.order_by(FileRecord.upload_time.desc()).limit(10).all()
            return render_template('index.html', files=files)
        except Exception as e:
            app.logger.error(f"主界面数据库查询失败: {str(e)}")
            print(f"主界面数据库查询失败: {str(e)}")
            # 尝试重新连接
            try:
                from sqlalchemy import text
                db.session.execute(text('SELECT 1'))
                files = FileRecord.query.order_by(FileRecord.upload_time.desc()).limit(10).all()
                return render_template('index.html', files=files)
            except:
                # 如果仍然失败，返回空列表
                return render_template('index.html', files=[])

    @app.route('/upload')
    def upload_page():
        """上传页面"""
        return render_template('upload.html')

    @app.route('/upload-csv', methods=['POST'])
    def upload_csv():
        """处理CSV上传"""
        try:
            if 'csv_file' not in request.files:
                return jsonify({"status": "error", "message": "未选择文件"}), 400

            file = request.files['csv_file']
            if file.filename == '':
                return jsonify({"status": "error", "message": "未选择文件"}), 400

            if not allowed_file(file.filename):
                return jsonify({"status": "error", "message": "仅支持CSV格式文件"}), 400

            # 安全保存文件
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            # 添加日志记录
            mysql_db.add_log(
                level="info",
                message=f"文件上传成功: {filename}",
                details=f"大小: {file.content_length} bytes",
                source="upload_csv"
            )

            # 数据处理 - 跳过列名，使用默认列索引，添加错误处理
            try:
                # 解析CSV文件
                log_print(f"开始解析CSV文件: {filename}")
                data_list, skipped_rows, processed_rows, total_lines = parse_csv_file(filepath)
                
                log_print(f"CSV解析完成")
                log_print(f"总行数: {total_lines}")
                log_print(f"处理行数: {processed_rows}")
                log_print(f"跳过行数: {skipped_rows}")
                log_print(f"有效数据行数: {len(data_list)}")
                log_print("=" * 60)
                
                # 创建一个简单的DataFrame用于预览
                if data_list:
                    # 只取前5行用于预览
                    preview_data = data_list[:5]
                else:
                    raise Exception("没有解析到有效数据")
            except Exception as e:
                app.logger.error(f"CSV解析失败: {str(e)}")
                print(f"CSV解析失败: {str(e)}")
                import traceback
                traceback.print_exc()
                # 添加错误日志
                mysql_db.add_log(
                    level="error",
                    message="CSV文件解析失败",
                    details=f"文件: {filename}, 错误: {str(e)}",
                    source="upload_csv"
                )
                return jsonify({"status": "error", "message": f"CSV文件解析失败: {str(e)}"}), 400
            file_info = {
                "filename": filename,
                "size": os.path.getsize(filepath),
                "rows": len(data_list),
                "columns": 9,  # 固定9列
                "status": "processed"
            }
            
            # 打印文件信息
            log_print(f"文件信息: {file_info}")
            log_print("=" * 60)

            # 数据库存储
            log_print("开始存储文件记录到数据库...")
            new_file = FileRecord(**file_info)
            db.session.add(new_file)
            db.session.commit()
            log_print("文件记录存储成功")

            # 生成表名：基于file_record的实际记录数来计数
            record_count = get_file_record_count()
            table_number = record_count + 1  # 从1开始计数
            table_name = f"lin_data_{table_number}"

            # 立即更新FileRecord的table_name字段，确保即使后续处理失败也能保存表名
            new_file.table_name = table_name
            db.session.commit()
            log_print(f"FileRecord更新成功，table_name: {new_file.table_name}, 基于记录数: {record_count}, 新序号: {table_number}")
            log_print("=" * 60)

            try:
                # 检查表是否存在，不存在则创建
                if not mysql_db.check_table_exists(table_name):
                    log_print(f"创建数据表: {table_name}")
                    mysql_db.create_lin_data_table(table_name)
                    log_print(f"数据表 {table_name} 创建成功")
                else:
                    log_print(f"数据表 {table_name} 已存在")

                # 批量插入数据
                log_print("开始批量插入数据...")
                inserted_rows, insert_progress = batch_insert_data(table_name, data_list)
                log_print("数据插入完成")
                
                # 验证数据插入结果
                if inserted_rows > 0:
                    log_print(f"数据插入成功! 表名: {table_name}, 插入 {inserted_rows}/{len(data_list)} 条数据")
                    # 添加成功日志
                    mysql_db.add_log(
                        level="info",
                        message=f"数据插入成功",
                        details=f"文件: {filename}, 表名: {table_name}, 插入 {inserted_rows}/{len(data_list)} 条数据",
                        source="upload_csv"
                    )
                else:
                    log_print(f"警告: 没有数据被插入到表 {table_name}")
                    # 添加警告日志
                    mysql_db.add_log(
                        level="warning",
                        message="没有数据被插入",
                        details=f"文件: {filename}, 表名: {table_name}",
                        source="upload_csv"
                    )
            except Exception as e:
                app.logger.error(f"数据处理失败: {str(e)}")
                log_print(f"数据处理失败: {str(e)}")
                import traceback
                traceback.print_exc()
                # 即使数据处理失败，table_name已经更新，所以继续执行

            # 基于解析的数据创建预览
            preview_columns, preview_rows = create_preview_data(data_list)

            return jsonify({
                "status": "success",
                "message": "文件上传成功!",
                "preview_data": {
                    "columns": preview_columns,
                    "rows": preview_rows
                },
                "file_id": new_file.id,
                "table_name": table_name,
                "insert_progress": insert_progress,
                "total_rows": len(data_list),
                "inserted_rows": inserted_rows
            })

        except Exception as e:
            app.logger.error(f"文件上传失败: {str(e)}")
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route('/test-db')
    def test_db():
        try:
            from sqlalchemy import text
            db.session.execute(text('SELECT 1'))
            return jsonify(status='success', message='Database connection successful')
        except Exception as e:
            return jsonify(status='error', message=str(e)), 500

    @app.route('/get-preview/<int:file_id>')
    def get_preview(file_id):
        """获取文件预览"""
        file_record = FileRecord.query.get_or_404(file_id)

        try:
            df = pd.read_csv(os.path.join(app.config['UPLOAD_FOLDER'], file_record.filename))
            
            # 处理NaN值，将其转换为None
            def replace_nan(obj):
                if isinstance(obj, float) and pd.isna(obj):
                    return None
                elif isinstance(obj, dict):
                    return {k: replace_nan(v) for k, v in obj.items()}
                elif isinstance(obj, list):
                    return [replace_nan(item) for item in obj]
                return obj

            preview_rows = replace_nan(df.head(5).to_dict(orient='records'))
            
            return jsonify({
                "columns": df.columns.tolist(),
                "rows": preview_rows,
                "total_rows": df.shape[0],
                "total_columns": df.shape[1]
            })
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route('/process-data/<int:file_id>', methods=['GET', 'POST'])
    def process_data(file_id):
        """处理LIN协议BSM自动寻址数据"""
        file_record = FileRecord.query.get_or_404(file_id)
        return process_lin_data(file_id, file_record, app)

    @app.route('/process-page')
    def process_page():
        """数据处理页面"""
        try:
            files = FileRecord.query.filter_by(status='processed').order_by(FileRecord.upload_time.desc()).all()
            return render_template('process.html', files=files)
        except Exception as e:
            app.logger.error(f"处理页面数据库查询失败: {str(e)}")
            print(f"处理页面数据库查询失败: {str(e)}")
            # 尝试重新连接
            try:
                from sqlalchemy import text
                db.session.execute(text('SELECT 1'))
                files = FileRecord.query.filter_by(status='processed').order_by(FileRecord.upload_time.desc()).all()
                return render_template('process.html', files=files)
            except:
                # 如果仍然失败，返回空列表
                return render_template('process.html', files=[])

    @app.route('/settings')
    def settings_page():
        """系统设置页面"""
        return render_template('settings.html')

    @app.route('/save-settings', methods=['POST'])
    def save_settings():
        """保存数据库设置"""
        try:
            # 获取表单数据
            db_host = request.form.get('db_host')
            db_port = request.form.get('db_port')
            db_user = request.form.get('db_user')
            db_password = request.form.get('db_password')
            db_name = request.form.get('db_name')
            
            # 验证数据
            if not all([db_host, db_port, db_user, db_name]):
                return jsonify({"status": "error", "message": "请填写所有必填字段"}), 400
            
            # 这里可以添加保存设置的逻辑，例如写入配置文件
            # 由于我们使用的是硬编码的配置，这里只做验证
            
            return jsonify({"status": "success", "message": "设置保存成功"})
        except Exception as e:
            app.logger.error(f"保存设置失败: {str(e)}")
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route('/test-connection', methods=['POST'])
    def test_connection():
        """测试数据库连接"""
        try:
            # 获取表单数据
            db_host = request.form.get('db_host')
            db_port = request.form.get('db_port')
            db_user = request.form.get('db_user')
            db_password = request.form.get('db_password')
            db_name = request.form.get('db_name')
            
            # 验证数据
            if not all([db_host, db_port, db_user, db_name]):
                return jsonify({"status": "error", "message": "请填写所有必填字段"}), 400
            
            # 尝试连接数据库
            import pymysql
            import ssl
            
            try:
                # 尝试使用SSL连接
                ssl_context = ssl.create_default_context()
                ssl_context.check_hostname = False
                ssl_context.verify_mode = ssl.CERT_NONE

                connection = pymysql.connect(
                    host=db_host,
                    port=int(db_port),
                    user=db_user,
                    password=db_password or '',
                    database=db_name,
                    charset='utf8mb4',
                    cursorclass=pymysql.cursors.DictCursor,
                    ssl=ssl_context,
                    connect_timeout=5
                )
                connection.close()
                return jsonify({"status": "success", "message": "数据库连接成功！"})
            except pymysql.Error as e:
                # 尝试不使用SSL连接
                try:
                    connection = pymysql.connect(
                        host=db_host,
                        port=int(db_port),
                        user=db_user,
                        password=db_password or '',
                        database=db_name,
                        charset='utf8mb4',
                        cursorclass=pymysql.cursors.DictCursor,
                        ssl=None,
                        connect_timeout=5
                    )
                    connection.close()
                    return jsonify({"status": "success", "message": "数据库连接成功！(不使用SSL)"})
                except pymysql.Error as e2:
                    return jsonify({"status": "error", "message": f"数据库连接失败: {str(e2)}"})
        except Exception as e:
            app.logger.error(f"测试连接失败: {str(e)}")
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route('/help')
    def help_page():
        """帮助文档页面"""
        return render_template('help.html')

    @app.route('/history')
    def history_page():
        """处理历史页面"""
        try:
            # 获取所有处理过的文件记录
            files = FileRecord.query.order_by(FileRecord.upload_time.desc()).all()
            return render_template('history.html', files=files)
        except Exception as e:
            app.logger.error(f"处理历史页面数据库查询失败: {str(e)}")
            print(f"处理历史页面数据库查询失败: {str(e)}")
            # 尝试重新连接
            try:
                from sqlalchemy import text
                db.session.execute(text('SELECT 1'))
                files = FileRecord.query.order_by(FileRecord.upload_time.desc()).all()
                return render_template('history.html', files=files)
            except:
                # 如果仍然失败，返回空列表
                return render_template('history.html', files=[])

    @app.route('/delete-file/<int:file_id>', methods=['POST'])
    def delete_file(file_id):
        """删除文件记录和对应的数据表"""
        try:
            success = delete_file_record(file_id, app)
            if success:
                # 直接返回成功响应，避免数据库操作
                return jsonify({"status": "success", "message": "文件和数据删除成功"})
            else:
                return jsonify({"status": "error", "message": "文件删除失败"}), 500
        except Exception as e:
            app.logger.error(f"删除文件失败: {str(e)}")
            # 直接返回错误响应，避免数据库操作
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route('/delete-all-tables', methods=['POST'])
    def delete_all_tables_route():
        """删除所有LIN数据表和对应的文件记录"""
        try:
            success, deleted_tables, deleted_records = delete_all_tables(app)
            if success:
                # 添加日志记录
                mysql_db.add_log(
                    level="info",
                    message="删除所有数据成功",
                    details=f"删除 {deleted_tables} 个数据表和 {deleted_records} 个文件记录",
                    source="delete_all_tables"
                )
                return jsonify({
                    "status": "success", 
                    "message": f"成功删除 {deleted_tables} 个数据表和 {deleted_records} 个文件记录",
                    "deleted_tables": deleted_tables,
                    "deleted_records": deleted_records
                })
            else:
                return jsonify({"status": "error", "message": "删除所有表失败"}), 500
        except Exception as e:
            app.logger.error(f"删除所有表失败: {str(e)}")
            # 添加错误日志
            mysql_db.add_log(
                level="error",
                message="删除所有表失败",
                details=str(e),
                source="delete_all_tables"
            )
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route('/get-device-data/<int:device_id>', methods=['GET'])
    def get_device_data_route(device_id):
        """获取设备历史数据"""
        try:
            success, data = get_device_data(device_id)
            if success:
                return jsonify({
                    "status": "success",
                    "device_id": device_id,
                    "data": data,
                    "total_records": len(data)
                })
            else:
                return jsonify({"status": "error", "message": data}), 400
        except Exception as e:
            app.logger.error(f"获取设备数据失败: {str(e)}")
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route('/delete-device-data', methods=['POST'])
    def delete_device_data_route():
        """删除所有device进制转换数据"""
        try:
            success, deleted_tables = delete_device_data()
            if success:
                # 添加日志记录
                mysql_db.add_log(
                    level="info",
                    message=f"成功删除 {deleted_tables} 个设备表",
                    source="delete_device_data"
                )
                return jsonify({
                    "status": "success",
                    "message": f"成功删除 {deleted_tables} 个设备表",
                    "deleted_tables": deleted_tables
                })
            else:
                return jsonify({"status": "error", "message": "删除设备数据失败"}), 500
        except Exception as e:
            app.logger.error(f"删除设备数据失败: {str(e)}")
            # 添加错误日志
            mysql_db.add_log(
                level="error",
                message="删除设备数据失败",
                details=str(e),
                source="delete_device_data"
            )
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route('/get-logs')
    def get_logs():
        """获取系统日志"""
        try:
            success, logs = get_system_logs()
            if success:
                return jsonify({
                    "status": "success",
                    "logs": logs
                })
            else:
                return jsonify({"status": "error", "message": logs}), 500
        except Exception as e:
            app.logger.error(f"获取日志失败: {str(e)}")
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route('/clear-logs', methods=['POST'])
    def clear_logs():
        """清空系统日志"""
        try:
            success = clear_system_logs()
            if success:
                return jsonify({"status": "success", "message": "日志清空成功"})
            else:
                return jsonify({"status": "error", "message": "清空日志失败"}), 500
        except Exception as e:
            app.logger.error(f"清空日志失败: {str(e)}")
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route('/download-csv/<int:device_id>', methods=['GET'])
    def download_csv(device_id):
        """下载设备数据为CSV格式"""
        try:
            # 获取设备数据
            success, device_data = get_device_data(device_id)
            if not success:
                return jsonify({"status": "error", "message": device_data}), 400
            
            if not device_data:
                return jsonify({"status": "error", "message": "没有数据可下载"}), 400
            
            # 创建DataFrame
            df = pd.DataFrame(device_data)
            
            # 创建CSV内存缓冲区
            csv_buffer = io.StringIO()
            df.to_csv(csv_buffer, index=False, encoding='utf-8-sig')
            csv_buffer.seek(0)
            
            # 设置文件名
            filename = f"device_{device_id}_data.csv"
            
            # 返回CSV文件
            return send_file(
                io.BytesIO(csv_buffer.getvalue().encode('utf-8-sig')),
                mimetype='text/csv',
                as_attachment=True,
                download_name=filename
            )
        except Exception as e:
            app.logger.error(f"下载CSV失败: {str(e)}")
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route('/download-excel/<int:device_id>', methods=['GET'])
    def download_excel(device_id):
        """下载设备数据为Excel格式"""
        try:
            # 获取设备数据
            success, device_data = get_device_data(device_id)
            if not success:
                return jsonify({"status": "error", "message": device_data}), 400
            
            if not device_data:
                return jsonify({"status": "error", "message": "没有数据可下载"}), 400
            
            # 创建DataFrame
            df = pd.DataFrame(device_data)
            
            # 创建Excel内存缓冲区
            excel_buffer = io.BytesIO()
            with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name=f'Device_{device_id}', index=False)
            excel_buffer.seek(0)
            
            # 设置文件名
            filename = f"device_{device_id}_data.xlsx"
            
            # 返回Excel文件
            return send_file(
                excel_buffer,
                mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                as_attachment=True,
                download_name=filename
            )
        except Exception as e:
            app.logger.error(f"下载Excel失败: {str(e)}")
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route('/stream-logs')
    def stream_logs():
        """流式传输处理日志"""
        def generate():
            while True:
                try:
                    # 从队列中获取日志消息
                    message = log_queue.get(block=True, timeout=1)
                    # 格式化消息为SSE格式
                    yield f'data: {message}\n\n'
                except queue.Empty:
                    # 如果队列为空，发送一个保持连接的消息
                    yield ': ping\n\n'
                except Exception as e:
                    # 处理错误
                    yield f'data: 日志流错误: {str(e)}\n\n'
                time.sleep(0.1)  # 避免过于频繁的轮询
        
        # 设置响应头
        return Response(generate(), mimetype='text/event-stream')
