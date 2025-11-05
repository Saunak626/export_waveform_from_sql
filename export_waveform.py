#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库波形导出工具
根据CSV文件中的任务配置，从PostgreSQL数据库导出波形数据
"""

import os
import sys
import csv
import configparser
from datetime import datetime
from pathlib import Path
import psycopg
from psycopg import sql


class DatabaseManager:
    """数据库连接和操作管理"""
    
    def __init__(self, config_file='config.ini'):
        """初始化数据库管理器"""
        self.config = self._load_config(config_file)
        self.connection = None
        self.cursor = None
    
    def _load_config(self, config_file):
        """从配置文件读取数据库连接参数"""
        config = configparser.ConfigParser()
        if not os.path.exists(config_file):
            raise FileNotFoundError(f"配置文件不存在: {config_file}")
        config.read(config_file)
        return config['DATABASE']
    
    def connect(self):
        """建立数据库连接"""
        try:
            self.connection = psycopg.connect(
                host=self.config['HOST'],
                port=self.config['PORT'],
                dbname=self.config['DATABASE'],
                user=self.config['USER'],
                password=self.config['PASSWORD']
            )
            self.cursor = self.connection.cursor()
            print("[✓] 数据库连接成功")
        except psycopg.Error as e:
            print(f"[✗] 数据库连接失败: {e}")
            raise
    
    def disconnect(self):
        """关闭数据库连接"""
        if self.cursor:
            self.cursor.close()
        if self.connection:
            self.connection.close()
        print("[✓] 数据库连接已关闭")
    
    def check_data_exists(self, table_name, pid, start_timestamp, end_timestamp):
        """检查指定表中是否存在数据"""
        query = sql.SQL("""
            SELECT 1
            FROM {table} a
            WHERE pid = %s
              AND a.time_point BETWEEN %s AND %s
            LIMIT 1
        """).format(table=sql.Identifier(table_name))

        # 打印SQL调试信息
        print(f"  [调试] 检查表: {table_name}")
        print(f"  [调试] SQL: SELECT 1 FROM {table_name} a WHERE pid = '{pid}' AND a.time_point BETWEEN '{start_timestamp}' AND '{end_timestamp}' LIMIT 1")

        self.cursor.execute(query, (pid, start_timestamp, end_timestamp))
        result = self.cursor.fetchone() is not None
        print(f"  [调试] 结果: {'有数据' if result else '无数据'}\n")
        return result
    
    def export_data(self, table_name, pid, start_timestamp, end_timestamp, output_file):
        """导出数据到CSV文件"""
        # 确定SELECT列
        if table_name == 'real_main_vigns':
            select_clause = 'a.*'
        else:
            select_clause = 'a.time_point, a.point, a.data'

        query = f"""
            SELECT {select_clause}
            FROM {table_name} a
            WHERE pid = %s
              AND a.time_point BETWEEN %s AND %s
            ORDER BY a.time_point
        """

        # 打印SQL调试信息
        print(f"  [调试] 导出表: {table_name}")
        print(f"  [调试] SQL: SELECT {select_clause} FROM {table_name} a WHERE pid = '{pid}' AND a.time_point BETWEEN '{start_timestamp}' AND '{end_timestamp}' ORDER BY a.time_point")

        try:
            # 执行查询
            self.cursor.execute(query, (pid, start_timestamp, end_timestamp))
            rows = self.cursor.fetchall()

            if not rows:
                return False

            # 获取列名
            col_names = [desc[0] for desc in self.cursor.description]

            # 写入CSV文件
            with open(output_file, 'w', encoding='utf-8', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(col_names)
                writer.writerows(rows)

            return True
        except Exception as e:
            print(f"[✗] 导出 {table_name} 失败: {e}")
            return False


class CSVProcessor:
    """CSV文件处理和预检查"""
    
    TABLES = ['real_abp', 'real_iiecg', 'real_spo2', 'real_resp', 'real_main_vigns']
    
    def __init__(self, csv_file, db_manager):
        """初始化CSV处理器"""
        self.csv_file = csv_file
        self.db_manager = db_manager
        self.tasks = []
        self.invalid_rows = []
    
    def process(self):
        """处理CSV文件并执行预检查"""
        if not os.path.exists(self.csv_file):
            raise FileNotFoundError(f"CSV文件不存在: {self.csv_file}")
        
        with open(self.csv_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row_num, row in enumerate(reader, start=2):  # 从第2行开始（跳过表头）
                self._process_row(row, row_num)
    
    def _process_row(self, row, row_num):
        """处理单行数据"""
        try:
            # 提取字段
            date_str = row.get('采集日期', '').strip()
            start_time = row.get('开始时间', '').strip() or '00:00:00'
            end_time = row.get('结束时间', '').strip() or '23:59:59'
            pid = row.get('住院号', '').strip().strip('"\'')

            # 打印CSV解析调试信息
            print(f"\n[调试] 处理CSV第 {row_num} 行:")
            print(f"  原始数据 - 采集日期: '{date_str}', 开始时间: '{row.get('开始时间', '').strip()}', 结束时间: '{row.get('结束时间', '').strip()}', 住院号: '{pid}'")

            # 验证住院号格式
            if not pid.startswith('R'):
                self.invalid_rows.append({
                    'row': row_num,
                    'reason': f'住院号 "{pid}" 格式不正确 (非R开头)'
                })
                print(f"  [✗] 住院号格式错误\n")
                return

            # 构建时间戳
            try:
                start_timestamp = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]} {start_time}"
                end_timestamp = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]} {end_time}"
                datetime.fromisoformat(start_timestamp)  # 验证格式
                datetime.fromisoformat(end_timestamp)
                print(f"  转换后 - 开始时间: '{start_timestamp}', 结束时间: '{end_timestamp}'")
            except ValueError:
                self.invalid_rows.append({
                    'row': row_num,
                    'reason': f'日期或时间格式错误: {date_str} {start_time}-{end_time}'
                })
                print(f"  [✗] 日期时间格式错误\n")
                return

            # 检查数据存在性
            print(f"  开始检查数据库中的数据...")
            data_availability = {}
            for table in self.TABLES:
                exists = self.db_manager.check_data_exists(
                    table, pid, start_timestamp, end_timestamp
                )
                data_availability[table] = exists
            
            # 如果至少有一个表有数据，则添加到任务列表
            if any(data_availability.values()):
                self.tasks.append({
                    'row': row_num,
                    'pid': pid,
                    'date': date_str,
                    'start_timestamp': start_timestamp,
                    'end_timestamp': end_timestamp,
                    'data_availability': data_availability
                })
                print(f"  [✓] 该行数据有效，已添加到任务列表\n")
            else:
                print(f"  [✗] 所有表都没有数据，该行无效\n")

        except Exception as e:
            self.invalid_rows.append({
                'row': row_num,
                'reason': f'处理错误: {str(e)}'
            })
            print(f"  [✗] 处理异常: {str(e)}\n")
    
    def generate_report(self):
        """生成执行报告"""
        report = []
        report.append("\n" + "="*60)
        report.append("[执行报告]")
        report.append("="*60)
        report.append(f"\n处理CSV文件完成。发现 {len(self.tasks)} 个有效任务，{len(self.invalid_rows)} 个无效任务。\n")
        
        # 显示无效条目
        if self.invalid_rows:
            report.append("-"*60)
            report.append("[无效条目]")
            for invalid in self.invalid_rows:
                report.append(f"* CSV第 {invalid['row']} 行: {invalid['reason']}")
            report.append("")
        
        # 显示导出任务详情
        if self.tasks:
            report.append("-"*60)
            report.append("[导出任务详情]\n")
            for idx, task in enumerate(self.tasks, 1):
                report.append(f"任务 {idx} (CSV第 {task['row']} 行):")
                report.append(f"  - 病人 (pid):         {task['pid']}")
                report.append(f"  - 日期 (date):        {task['date']}")
                report.append(f"  - 查询时间范围:     {task['start_timestamp']} 至 {task['end_timestamp']}")
                report.append(f"  - 计划导出目录:     {task['date']}_{task['pid']}")
                report.append("  - 数据可用性:")
                for table in self.TABLES:
                    status = "√" if task['data_availability'][table] else "X"
                    status_text = "" if task['data_availability'][table] else " (未找到数据)"
                    report.append(f"    [{status}] {table}{status_text}")
                report.append("")
        
        report.append("-"*60)
        report.append("即将开始自动导出...\n")
        report.append("="*60 + "\n")
        
        return "\n".join(report)


class DataExporter:
    """数据导出执行器"""
    
    def __init__(self, db_manager, output_base_dir='./output'):
        """初始化导出器"""
        self.db_manager = db_manager
        self.output_base_dir = output_base_dir
        Path(output_base_dir).mkdir(parents=True, exist_ok=True)
    
    def export_tasks(self, tasks):
        """执行所有导出任务"""
        for task in tasks:
            self._export_single_task(task)
    
    def _export_single_task(self, task):
        """导出单个任务"""
        task_dir = f"{task['date']}_{task['pid']}"
        task_path = os.path.join(self.output_base_dir, task_dir)
        Path(task_path).mkdir(parents=True, exist_ok=True)
        
        for table in CSVProcessor.TABLES:
            if task['data_availability'][table]:
                output_file = os.path.join(task_path, f"{table}.csv")
                success = self.db_manager.export_data(
                    table,
                    task['pid'],
                    task['start_timestamp'],
                    task['end_timestamp'],
                    output_file
                )
                if success:
                    print(f"  [✓] {table}.csv")
        
        print(f"[已完成] {task_dir}\n")


def main():
    """主函数"""
    try:
        # 初始化数据库管理器
        db_manager = DatabaseManager('config.ini')
        db_manager.connect()
        
        # 处理CSV文件
        csv_processor = CSVProcessor('subject_name.csv', db_manager)
        csv_processor.process()
        
        # 生成报告
        report = csv_processor.generate_report()
        print(report)
        
        # 执行导出
        if csv_processor.tasks:
            exporter = DataExporter(db_manager)
            print("[开始导出数据]\n")
            exporter.export_tasks(csv_processor.tasks)
            print("[所有任务完成]")
        else:
            print("[无有效任务可导出]")
        
        # 关闭连接
        db_manager.disconnect()
    
    except Exception as e:
        print(f"[✗] 脚本执行失败: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()

