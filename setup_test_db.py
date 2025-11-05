#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试数据库初始化脚本
创建测试表和生成测试数据（离线机格式）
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
    """创建测试表（离线机格式：无id字段，包含vid/name/device_id）"""
    try:
        conn = psycopg.connect(
            host='127.0.0.1',
            port=5432,
            dbname='waveform_export_test',
            user='postgres',
            password='root'
        )
        cursor = conn.cursor()

        # 创建 real_abp 表（离线机格式）
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS real_abp (
                pid VARCHAR(50) NOT NULL,
                vid VARCHAR(50) NOT NULL,
                name VARCHAR(100) NOT NULL,
                device_id VARCHAR(50) NOT NULL,
                time_point TIMESTAMP NOT NULL,
                point FLOAT,
                data FLOAT
            );
            CREATE INDEX idx_abp_pid_time ON real_abp(pid, time_point);
        """)

        # 创建 real_iiecg 表（离线机格式）
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS real_iiecg (
                pid VARCHAR(50) NOT NULL,
                vid VARCHAR(50) NOT NULL,
                name VARCHAR(100) NOT NULL,
                device_id VARCHAR(50) NOT NULL,
                time_point TIMESTAMP NOT NULL,
                point FLOAT,
                data FLOAT
            );
            CREATE INDEX idx_iiecg_pid_time ON real_iiecg(pid, time_point);
        """)

        # 创建 real_spo2 表（离线机格式）
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS real_spo2 (
                pid VARCHAR(50) NOT NULL,
                vid VARCHAR(50) NOT NULL,
                name VARCHAR(100) NOT NULL,
                device_id VARCHAR(50) NOT NULL,
                time_point TIMESTAMP NOT NULL,
                point FLOAT,
                data FLOAT
            );
            CREATE INDEX idx_spo2_pid_time ON real_spo2(pid, time_point);
        """)

        # 创建 real_resp 表（离线机格式）
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS real_resp (
                pid VARCHAR(50) NOT NULL,
                vid VARCHAR(50) NOT NULL,
                name VARCHAR(100) NOT NULL,
                device_id VARCHAR(50) NOT NULL,
                time_point TIMESTAMP NOT NULL,
                point FLOAT,
                data FLOAT
            );
            CREATE INDEX idx_resp_pid_time ON real_resp(pid, time_point);
        """)

        # 创建 real_main_vigns 表（离线机格式）
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS real_main_vigns (
                pid VARCHAR(50) NOT NULL,
                vid VARCHAR(50) NOT NULL,
                name VARCHAR(100) NOT NULL,
                device_id VARCHAR(50) NOT NULL,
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
        print("[✓] 测试表创建成功（离线机格式）")

        cursor.close()
        conn.close()
    except Exception as e:
        print(f"[✗] 创建表失败: {e}")
        raise


def generate_vid():
    """生成访问ID（格式：1001525315-1）"""
    base = random.randint(1000000000, 9999999999)
    suffix = random.randint(1, 9)
    return f"{base}-{suffix}"


def generate_device_id():
    """生成设备ID（MAC地址格式：00-0F-14-1D-B1-37）"""
    parts = [f"{random.randint(0, 255):02X}" for _ in range(6)]
    return "-".join(parts)


def insert_test_data():
    """插入测试数据（离线机格式）"""
    try:
        conn = psycopg.connect(
            host='127.0.0.1',
            port=5432,
            dbname='waveform_export_test',
            user='postgres',
            password='root'
        )
        cursor = conn.cursor()

        # 测试数据配置（离线机格式）
        test_cases = [
            {
                'pid': 'R473434',
                'vid': '1001525315-1',
                'name': '王翔辉',
                'device_id': '00-0F-14-1D-B1-37',
                'date': datetime(2025, 10, 26),
                'tables': ['real_abp', 'real_iiecg', 'real_spo2', 'real_main_vigns']
            },
            {
                'pid': 'R444098',
                'vid': generate_vid(),
                'name': '张三',
                'device_id': generate_device_id(),
                'date': datetime(2025, 7, 15),
                'tables': ['real_abp', 'real_iiecg', 'real_spo2', 'real_main_vigns']
            },
            {
                'pid': 'R777888',
                'vid': generate_vid(),
                'name': '李四',
                'device_id': generate_device_id(),
                'date': datetime(2025, 7, 16),
                'tables': ['real_abp', 'real_iiecg', 'real_main_vigns']
            },
            {
                'pid': 'R999999',
                'vid': generate_vid(),
                'name': '王五',
                'device_id': generate_device_id(),
                'date': datetime(2025, 7, 17),
                'tables': ['real_abp', 'real_resp']
            }
        ]

        for case in test_cases:
            pid = case['pid']
            vid = case['vid']
            name = case['name']
            device_id = case['device_id']
            base_date = case['date']

            # 为每个表插入数据
            for table in case['tables']:
                if table == 'real_main_vigns':
                    # 插入指标数据
                    for hour in range(24):
                        for minute in range(0, 60, 10):
                            timestamp = base_date + timedelta(hours=hour, minutes=minute)
                            cursor.execute(f"""
                                INSERT INTO {table} (pid, vid, name, device_id, time_point, hr, sbp, dbp, spo2, rr)
                                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                            """, (
                                pid, vid, name, device_id, timestamp,
                                60 + random.randint(-10, 10),  # HR
                                120 + random.randint(-20, 20),  # SBP
                                80 + random.randint(-15, 15),   # DBP
                                98 + random.randint(-2, 2),     # SpO2
                                16 + random.randint(-2, 2)      # RR
                            ))
                else:
                    # 插入波形数据（离线机格式：point为小数递增，同一时刻的所有记录使用相同timestamp）
                    for hour in range(24):
                        for minute in range(0, 60, 1):
                            # 同一时刻的所有记录使用相同的timestamp
                            timestamp = base_date + timedelta(hours=hour, minutes=minute)

                            # point从0.781开始，每次递增0.008（模拟离线机数据）
                            start_point = 0.781
                            point_increment = 0.008

                            for i in range(100):
                                point_value = start_point + i * point_increment
                                cursor.execute(f"""
                                    INSERT INTO {table} (pid, vid, name, device_id, time_point, point, data)
                                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                                """, (
                                    pid, vid, name, device_id, timestamp,
                                    round(point_value, 3),
                                    random.uniform(50, 150)
                                ))

            print(f"[✓] 插入 {pid} ({name}) 的测试数据")

        conn.commit()
        print("[✓] 测试数据插入成功（离线机格式）")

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

