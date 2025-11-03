#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库查询工具
用于查看 PostgreSQL 数据库中的波形数据
"""

import psycopg
import configparser
import sys
from datetime import datetime


def load_config(config_file='config.ini'):
    """加载配置文件"""
    config = configparser.ConfigParser()
    config.read(config_file)
    return config['DATABASE']


def query_table_stats(cursor):
    """查询表数据统计"""
    print("\n" + "=" * 70)
    print("【表数据统计】")
    print("=" * 70)
    
    tables = ['real_abp', 'real_iiecg', 'real_spo2', 'real_resp', 'real_main_vigns']
    total_records = 0
    
    for table in tables:
        try:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count = cursor.fetchone()[0]
            total_records += count
            print(f"  {table:20s}: {count:>12,} 条记录")
        except Exception as e:
            print(f"  {table:20s}: 查询失败 - {e}")
    
    print("-" * 70)
    print(f"  {'总计':20s}: {total_records:>12,} 条记录")


def query_patients(cursor):
    """查询所有患者"""
    print("\n" + "=" * 70)
    print("【所有患者列表】")
    print("=" * 70)
    
    try:
        cursor.execute("SELECT DISTINCT pid FROM real_abp ORDER BY pid")
        patients = cursor.fetchall()
        
        if patients:
            for i, patient in enumerate(patients, 1):
                print(f"  {i}. {patient[0]}")
        else:
            print("  没有找到患者数据")
    except Exception as e:
        print(f"  查询失败: {e}")


def query_patient_data(cursor, pid, limit=10):
    """查询特定患者的数据"""
    print("\n" + "=" * 70)
    print(f"【患者 {pid} 的数据示例（前 {limit} 行）】")
    print("=" * 70)
    
    try:
        cursor.execute(f"""
            SELECT time_point, point, data 
            FROM real_abp 
            WHERE pid = %s 
            LIMIT %s
        """, (pid, limit))
        
        rows = cursor.fetchall()
        
        if rows:
            print(f"  {'时间':25s} {'点':>5s} {'数据':>15s}")
            print("  " + "-" * 50)
            for row in rows:
                print(f"  {str(row[0]):25s} {row[1]:>5d} {row[2]:>15.2f}")
        else:
            print(f"  患者 {pid} 没有数据")
    except Exception as e:
        print(f"  查询失败: {e}")


def query_time_range_data(cursor, pid, start_time, end_time):
    """查询时间范围内的数据"""
    print("\n" + "=" * 70)
    print(f"【患者 {pid} 在 {start_time} 至 {end_time} 的数据统计】")
    print("=" * 70)
    
    tables = ['real_abp', 'real_iiecg', 'real_spo2', 'real_resp', 'real_main_vigns']
    
    for table in tables:
        try:
            cursor.execute(f"""
                SELECT COUNT(*) 
                FROM {table} 
                WHERE pid = %s 
                  AND time_point BETWEEN %s AND %s
            """, (pid, start_time, end_time))
            
            count = cursor.fetchone()[0]
            status = "✓" if count > 0 else "✗"
            print(f"  [{status}] {table:20s}: {count:>10,} 条记录")
        except Exception as e:
            print(f"  [✗] {table:20s}: 查询失败 - {e}")


def query_patient_stats(cursor, pid):
    """查询患者的详细统计"""
    print("\n" + "=" * 70)
    print(f"【患者 {pid} 的详细统计】")
    print("=" * 70)
    
    tables = ['real_abp', 'real_iiecg', 'real_spo2', 'real_resp', 'real_main_vigns']
    
    for table in tables:
        try:
            cursor.execute(f"""
                SELECT 
                    COUNT(*) as count,
                    MIN(time_point) as min_time,
                    MAX(time_point) as max_time
                FROM {table}
                WHERE pid = %s
            """, (pid,))
            
            result = cursor.fetchone()
            if result and result[0] > 0:
                count, min_time, max_time = result
                print(f"\n  {table}:")
                print(f"    记录数: {count:,}")
                print(f"    最早时间: {min_time}")
                print(f"    最晚时间: {max_time}")
            else:
                print(f"\n  {table}: 无数据")
        except Exception as e:
            print(f"\n  {table}: 查询失败 - {e}")


def interactive_query(cursor):
    """交互式查询"""
    while True:
        print("\n" + "=" * 70)
        print("【交互式查询菜单】")
        print("=" * 70)
        print("  1. 查询表数据统计")
        print("  2. 查询所有患者")
        print("  3. 查询特定患者的数据")
        print("  4. 查询时间范围内的数据")
        print("  5. 查询患者的详细统计")
        print("  0. 退出")
        print("-" * 70)
        
        choice = input("请选择操作 (0-5): ").strip()
        
        if choice == '1':
            query_table_stats(cursor)
        elif choice == '2':
            query_patients(cursor)
        elif choice == '3':
            pid = input("请输入患者ID (例如: R444098): ").strip()
            limit = input("请输入显示行数 (默认10): ").strip() or "10"
            try:
                query_patient_data(cursor, pid, int(limit))
            except ValueError:
                print("  [✗] 行数必须是数字")
        elif choice == '4':
            pid = input("请输入患者ID (例如: R444098): ").strip()
            start_time = input("请输入开始时间 (例如: 2025-07-15 00:00:00): ").strip()
            end_time = input("请输入结束时间 (例如: 2025-07-15 23:59:59): ").strip()
            query_time_range_data(cursor, pid, start_time, end_time)
        elif choice == '5':
            pid = input("请输入患者ID (例如: R444098): ").strip()
            query_patient_stats(cursor, pid)
        elif choice == '0':
            print("  [✓] 退出")
            break
        else:
            print("  [✗] 无效选择，请重试")


def main():
    """主函数"""
    try:
        # 加载配置
        print("[*] 加载配置文件...")
        db_config = load_config('config.ini')
        
        # 连接数据库
        print("[*] 连接数据库...")
        conn = psycopg.connect(
            host=db_config['HOST'],
            port=db_config['PORT'],
            dbname=db_config['DATABASE'],
            user=db_config['USER'],
            password=db_config['PASSWORD']
        )
        cursor = conn.cursor()
        print("[✓] 数据库连接成功\n")
        
        # 显示连接信息
        print("=" * 70)
        print("【数据库连接信息】")
        print("=" * 70)
        print(f"  主机: {db_config['HOST']}")
        print(f"  端口: {db_config['PORT']}")
        print(f"  数据库: {db_config['DATABASE']}")
        print(f"  用户: {db_config['USER']}")
        print(f"  连接时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # 进入交互式查询
        interactive_query(cursor)
        
        # 关闭连接
        cursor.close()
        conn.close()
        print("\n[✓] 数据库连接已关闭")
    
    except FileNotFoundError as e:
        print(f"[✗] 配置文件不存在: {e}")
        sys.exit(1)
    except psycopg.Error as e:
        print(f"[✗] 数据库连接失败: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"[✗] 发生错误: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()

