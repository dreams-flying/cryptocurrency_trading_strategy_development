#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速测试脚本 - 验证策略是否正常工作
仅测试3天的数据以快速验证
"""

import datetime
from account_management import Account
from sliding_window_daily_data import get_next_date_data
from simulate_reading_transaction_data import query_sliding_window, simulate_price_fluctuation
from strategy_advanced import strategy

print("="*70)
print("开始快速测试...")
print("="*70)

# 创建测试账户
account = Account(
    initial_balance=10000000,
    initial_crypto=0,
    fee_rate=0.002,
    coinname='BTC',
    accname='test_run'
)

# 测试3天
test_dates = ['2021-12-01', '2021-12-02', '2021-12-03']
history_window = 365

# 状态变量
last_signal = None
last_position = 0.0
last_signal_time = 0
signal_cooldown = 30

for date_str in test_dates:
    print(f"\n测试日期: {date_str}")

    try:
        # 获取数据
        历史数据 = query_sliding_window(date_str, history_window)
        当日价格 = get_next_date_data(date_str)

        if 当日价格 is None:
            print(f"  跳过（无数据）")
            continue

        当日价格切片 = simulate_price_fluctuation(date_str, 当日价格)

        # 测试策略（只取第一个价格点）
        if len(当日价格切片) > 0:
            price, vol, timestamp = 当日价格切片[0]

            # 调用策略
            action, position, signal_info = strategy(
                历史数据.to_dict('records'),
                price,
                timestamp,
                vol if vol is not None else 0.0,
                last_signal,
                last_position,
                signal_cooldown,
                last_signal_time
            )

            print(f"  价格: {price:,.2f}")
            print(f"  信号: {action}")
            print(f"  仓位: {position:.1%}")
            print(f"  信号强度: {signal_info.get('signal_strength', 0):.1f}")
            print(f"  市场状态: {signal_info.get('market_state', 'N/A')}")

            # 如果是买入信号，执行一次交易测试
            if action == 'buy' and position > 0 and signal_info.get('signal_strength', 0) > 5:
                max_buy = account.balance / (price * (1 + account.fee_rate))
                buy_amount = max_buy * position
                actual = account.buy(price, buy_amount, "测试策略", "测试", timestamp)
                if actual > 0:
                    print(f"  ✓ 执行买入: {actual:.6f} BTC")

        # 记录每日状态
        account.dumpDailyStatus(当日价格)

    except Exception as e:
        print(f"  错误: {str(e)}")

print("\n" + "="*70)
print("测试完成!")
print(f"账户余额: {account.balance:,.2f}")
print(f"持有BTC: {account.crypto:.6f}")
print(f"账户目录: {account.acc_dir}")
print("="*70)
