#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试数据库初始化脚本
创建测试表和生成测试数据
"""

import psycopg
from datetime import datetime, timedelta
import random


def create_test_database():
    """创建测试数据库"""
    try:
        # 连接到默认数据库
        conn = psycopg.connect(
            host='127.0.0.1',
            port=5432,
            dbname='postgres',
            user='postgres',
            password='root'
        )
        conn.autocommit = True
        cursor = conn.cursor()

        # 删除旧数据库（如果存在）
        cursor.execute("DROP DATABASE IF EXISTS waveform_export_test;")

        # 创建新数据库
        cursor.execute("CREATE DATABASE waveform_export_test;")
        print("[✓] 测试数据库创建成功")

        cursor.close()
        conn.close()
    except Exception as e:
        print(f"[✗] 创建数据库失败: {e}")
        raise


def create_test_tables():
    """创建测试表"""
    try:
        conn = psycopg.connect(
            host='127.0.0.1',
            port=5432,
            dbname='waveform_export_test',
            user='postgres',
            password='root'
        )
        cursor = conn.cursor()
        
        # 创建 real_abp 表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS real_abp (
                id SERIAL PRIMARY KEY,
                pid VARCHAR(50) NOT NULL,
                time_point TIMESTAMP NOT NULL,
                point INTEGER,
                data FLOAT
            );
            CREATE INDEX idx_abp_pid_time ON real_abp(pid, time_point);
        """)
        
        # 创建 real_iiecg 表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS real_iiecg (
                id SERIAL PRIMARY KEY,
                pid VARCHAR(50) NOT NULL,
                time_point TIMESTAMP NOT NULL,
                point INTEGER,
                data FLOAT
            );
            CREATE INDEX idx_iiecg_pid_time ON real_iiecg(pid, time_point);
        """)
        
        # 创建 real_spo2 表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS real_spo2 (
                id SERIAL PRIMARY KEY,
                pid VARCHAR(50) NOT NULL,
                time_point TIMESTAMP NOT NULL,
                point INTEGER,
                data FLOAT
            );
            CREATE INDEX idx_spo2_pid_time ON real_spo2(pid, time_point);
        """)
        
        # 创建 real_resp 表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS real_resp (
                id SERIAL PRIMARY KEY,
                pid VARCHAR(50) NOT NULL,
                time_point TIMESTAMP NOT NULL,
                point INTEGER,
                data FLOAT
            );
            CREATE INDEX idx_resp_pid_time ON real_resp(pid, time_point);
        """)
        
        # 创建 real_main_vigns 表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS real_main_vigns (
                id SERIAL PRIMARY KEY,
                pid VARCHAR(50) NOT NULL,
                time_point TIMESTAMP NOT NULL,
                hr FLOAT,
                sbp FLOAT,
                dbp FLOAT,
                spo2 FLOAT,
                rr FLOAT
            );
            CREATE INDEX idx_vigns_pid_time ON real_main_vigns(pid, time_point);
        """)
        
        conn.commit()
        print("[✓] 测试表创建成功")
        
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"[✗] 创建表失败: {e}")
        raise


def insert_test_data():
    """插入测试数据"""
    try:
        conn = psycopg.connect(
            host='127.0.0.1',
            port=5432,
            dbname='waveform_export_test',
            user='postgres',
            password='root'
        )
        cursor = conn.cursor()
        
        # 测试数据配置
        test_cases = [
            {
                'pid': 'R444098',
                'date': datetime(2025, 7, 15),
                'tables': ['real_abp', 'real_iiecg', 'real_spo2', 'real_main_vigns']
            },
            {
                'pid': 'R777888',
                'date': datetime(2025, 7, 16),
                'tables': ['real_abp', 'real_iiecg', 'real_main_vigns']
            },
            {
                'pid': 'R999999',
                'date': datetime(2025, 7, 17),
                'tables': ['real_abp', 'real_resp']
            }
        ]
        
        for case in test_cases:
            pid = case['pid']
            base_date = case['date']
            
            # 为每个表插入数据
            for table in case['tables']:
                if table == 'real_main_vigns':
                    # 插入指标数据
                    for hour in range(24):
                        for minute in range(0, 60, 10):
                            timestamp = base_date + timedelta(hours=hour, minutes=minute)
                            cursor.execute(f"""
                                INSERT INTO {table} (pid, time_point, hr, sbp, dbp, spo2, rr)
                                VALUES (%s, %s, %s, %s, %s, %s, %s)
                            """, (
                                pid, timestamp,
                                60 + random.randint(-10, 10),  # HR
                                120 + random.randint(-20, 20),  # SBP
                                80 + random.randint(-15, 15),   # DBP
                                98 + random.randint(-2, 2),     # SpO2
                                16 + random.randint(-2, 2)      # RR
                            ))
                else:
                    # 插入波形数据
                    for hour in range(24):
                        for minute in range(0, 60, 1):
                            for point in range(100):
                                timestamp = base_date + timedelta(hours=hour, minutes=minute)
                                cursor.execute(f"""
                                    INSERT INTO {table} (pid, time_point, point, data)
                                    VALUES (%s, %s, %s, %s)
                                """, (
                                    pid, timestamp, point,
                                    random.uniform(50, 150)
                                ))
            
            print(f"[✓] 插入 {pid} 的测试数据")
        
        conn.commit()
        print("[✓] 测试数据插入成功")
        
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"[✗] 插入数据失败: {e}")
        raise


def main():
    """主函数"""
    print("开始初始化测试数据库...\n")
    create_test_database()
    create_test_tables()
    insert_test_data()
    print("\n[✓] 测试数据库初始化完成")


if __name__ == '__main__':
    main()

