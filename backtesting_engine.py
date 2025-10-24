#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
回测引擎 - Backtesting Engine
执行策略回测，统计交易结果，生成性能报告

使用方法:
    python backtesting_engine.py

可选参数:
    --start-date: 回测开始日期 (默认: 2021-12-01)
    --end-date: 回测结束日期 (默认: 2024-01-31)
    --initial-balance: 初始资金 (默认: 10000000)
    --history-window: 历史数据窗口大小 (默认: 365)
    --cooldown: 交易冷却时间(分钟) (默认: 30)
    --max-trades: 每日最大交易次数 (默认: 3)
"""

import argparse
import datetime
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
import sys
import os

# 导入必要模块
from account_management import Account
from sliding_window_daily_data import get_next_date_data
from simulate_reading_transaction_data import query_sliding_window, simulate_price_fluctuation
from strategy_advanced import strategy


class BacktestingEngine:
    """回测引擎类"""

    def __init__(self,
                 start_date: str = "2021-12-01",
                 end_date: str = "2024-01-31",
                 initial_balance: float = 10000000,
                 history_window: int = 365,
                 signal_cooldown: int = 30,
                 max_daily_trades: int = 3,
                 fee_rate: float = 0.002):
        """
        初始化回测引擎

        Args:
            start_date: 回测开始日期
            end_date: 回测结束日期
            initial_balance: 初始资金
            history_window: 历史数据窗口大小（天）
            signal_cooldown: 交易冷却时间（分钟）
            max_daily_trades: 每日最大交易次数
            fee_rate: 交易手续费率
        """
        self.start_date = datetime.datetime.strptime(start_date, "%Y-%m-%d").date()
        self.end_date = datetime.datetime.strptime(end_date, "%Y-%m-%d").date()
        self.initial_balance = initial_balance
        self.history_window = history_window
        self.signal_cooldown = signal_cooldown
        self.max_daily_trades = max_daily_trades
        self.fee_rate = fee_rate

        # 创建账户
        self.account = Account(
            initial_balance=initial_balance,
            initial_crypto=0,
            fee_rate=fee_rate,
            coinname='BTC'
        )

        # 状态跟踪变量
        self.last_signal = None
        self.last_position = 0.0
        self.last_signal_time = 0

        # 统计数据
        self.total_trades = 0
        self.buy_trades = 0
        self.sell_trades = 0
        self.daily_stats = []

        print(f"\n{'='*70}")
        print(f"回测引擎初始化完成")
        print(f"{'='*70}")
        print(f"回测期间: {start_date} 至 {end_date}")
        print(f"初始资金: {initial_balance:,.0f}")
        print(f"历史窗口: {history_window}天")
        print(f"冷却时间: {signal_cooldown}分钟")
        print(f"每日最多: {max_daily_trades}笔交易")
        print(f"手续费率: {fee_rate*100:.2f}%")
        print(f"账户目录: {self.account.acc_dir}")
        print(f"{'='*70}\n")

    def run_backtest(self):
        """执行回测"""
        current_date = self.start_date

        print(f"开始回测...")
        print(f"{'-'*70}\n")

        while current_date <= self.end_date:
            date_str = current_date.strftime("%Y-%m-%d")

            try:
                # 获取历史数据和当日价格
                历史数据 = query_sliding_window(date_str, self.history_window)
                当日价格 = get_next_date_data(date_str)

                if 当日价格 is None:
                    print(f"[{date_str}] 无下一日数据，跳过")
                    current_date += datetime.timedelta(days=1)
                    continue

                # 模拟日内价格波动
                当日价格切片 = simulate_price_fluctuation(date_str, 当日价格)

                # 每日交易计数
                daily_trade_count = 0
                daily_signals = []

                # 遍历日内价格切片
                for price, vol, timestamp in 当日价格切片:
                    # 检查每日交易限制
                    if daily_trade_count >= self.max_daily_trades:
                        break

                    # 调用策略函数
                    action, position, signal_info = strategy(
                        历史数据.to_dict('records'),
                        price,
                        timestamp,
                        vol if vol is not None else 0.0,
                        self.last_signal,
                        self.last_position,
                        self.signal_cooldown,
                        self.last_signal_time
                    )

                    # 执行交易
                    if self._should_execute_trade(action, position, signal_info):
                        success = self._execute_trade(
                            action, position, price, timestamp, signal_info
                        )
                        if success:
                            daily_trade_count += 1
                            daily_signals.append({
                                'time': timestamp,
                                'action': action,
                                'position': position,
                                'price': price,
                                'signal_strength': signal_info.get('signal_strength', 0)
                            })

                # 记录每日状态
                self.account.dumpDailyStatus(当日价格)

                # 计算当日统计
                current_assets = self.account.balance + self.account.crypto * float(当日价格['Close'])
                profit = current_assets - self.initial_balance
                profit_rate = (profit / self.initial_balance) * 100

                # 保存统计数据
                self.daily_stats.append({
                    'date': date_str,
                    'balance': self.account.balance,
                    'crypto': self.account.crypto,
                    'total_assets': current_assets,
                    'profit': profit,
                    'profit_rate': profit_rate,
                    'trades': daily_trade_count
                })

                # 打印日报
                if daily_trade_count > 0:
                    print(f"[{date_str}] 交易{daily_trade_count}笔 | "
                          f"总资产: {current_assets:,.0f} | "
                          f"收益率: {profit_rate:+.2f}% | "
                          f"持仓: {self.account.crypto:.6f} BTC")
                    for sig in daily_signals:
                        print(f"  └─ {sig['time']} {sig['action'].upper():5s} "
                              f"仓位:{sig['position']:.1%} 价格:{sig['price']:,.2f} "
                              f"信号强度:{sig['signal_strength']:.1f}")

            except Exception as e:
                print(f"[{date_str}] 错误: {str(e)}")

            current_date += datetime.timedelta(days=1)

        print(f"\n{'-'*70}")
        print(f"回测完成!")
        print(f"{'='*70}\n")

        # 生成回测报告
        self.generate_report()

    def _should_execute_trade(self, action: str, position: float, signal_info: Dict) -> bool:
        """判断是否应该执行交易"""
        if action == "hold":
            return False

        # 检查信号强度
        if signal_info.get("signal_strength", 0) < 5:
            return False

        # 检查仓位大小
        if position < 0.05:
            return False

        return True

    def _execute_trade(self, action: str, position: float, price: float,
                      timestamp: str, signal_info: Dict) -> bool:
        """执行交易"""
        strategy_name = "高级多指标策略"
        strategy_reason = signal_info.get('reason', 'N/A')

        if action == "buy":
            # 计算买入数量
            max_buy_qty = self.account.balance / (price * (1 + self.account.fee_rate))
            buy_amount = max_buy_qty * position

            if buy_amount > 0:
                actual_bought = self.account.buy(
                    price=price,
                    amount=buy_amount,
                    strategy_name=strategy_name,
                    strategy_reason=strategy_reason,
                    trade_datetime=timestamp
                )

                if actual_bought > 0:
                    self.total_trades += 1
                    self.buy_trades += 1
                    self.last_signal = action
                    self.last_position = position
                    self.last_signal_time = signal_info.get("timestamp", 0)
                    return True

        elif action == "sell":
            # 计算卖出数量
            sell_amount = self.account.crypto * position

            if sell_amount > 0:
                actual_sold = self.account.sell(
                    price=price,
                    amount=sell_amount,
                    strategy_name=strategy_name,
                    strategy_reason=strategy_reason,
                    trade_datetime=timestamp
                )

                if actual_sold > 0:
                    self.total_trades += 1
                    self.sell_trades += 1
                    self.last_signal = action
                    self.last_position = position
                    self.last_signal_time = signal_info.get("timestamp", 0)
                    return True

        return False

    def generate_report(self):
        """生成回测报告"""
        if not self.daily_stats:
            print("无统计数据")
            return

        # 转换为DataFrame
        df_stats = pd.DataFrame(self.daily_stats)

        # 最终统计
        final_assets = df_stats['total_assets'].iloc[-1]
        total_profit = final_assets - self.initial_balance
        total_profit_rate = (total_profit / self.initial_balance) * 100

        # 最大回撤
        cumulative_max = df_stats['total_assets'].cummax()
        drawdown = (df_stats['total_assets'] - cumulative_max) / cumulative_max * 100
        max_drawdown = drawdown.min()

        # 胜率计算
        trades_df = pd.read_csv(self.account.accTradeDir)
        if len(trades_df) > 0:
            # 计算每笔交易的盈亏
            buy_trades_df = trades_df[trades_df['操作'] == 'buy']
            sell_trades_df = trades_df[trades_df['操作'] == 'sell']

        # 打印报告
        print(f"\n{'='*70}")
        print(f"回测报告")
        print(f"{'='*70}\n")

        print(f"【基本信息】")
        print(f"  回测期间:     {self.start_date} 至 {self.end_date}")
        print(f"  交易天数:     {len(df_stats)} 天")
        print(f"  初始资金:     {self.initial_balance:,.0f}")
        print(f"\n【收益情况】")
        print(f"  最终资产:     {final_assets:,.0f}")
        print(f"  总收益:       {total_profit:+,.0f}")
        print(f"  收益率:       {total_profit_rate:+.2f}%")
        print(f"  最大回撤:     {max_drawdown:.2f}%")
        print(f"\n【交易统计】")
        print(f"  总交易次数:   {self.total_trades}")
        print(f"  买入次数:     {self.buy_trades}")
        print(f"  卖出次数:     {self.sell_trades}")
        print(f"  日均交易:     {self.total_trades / len(df_stats):.2f} 笔/天")
        print(f"\n【账户状态】")
        print(f"  可用资金:     {self.account.balance:,.2f}")
        print(f"  持有BTC:      {self.account.crypto:.6f}")
        print(f"  账户目录:     {self.account.acc_dir}")
        print(f"\n{'='*70}\n")

        # 保存报告到文件
        report_file = os.path.join(self.account.acc_dir, "backtest_report.txt")
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(f"{'='*70}\n")
            f.write(f"回测报告\n")
            f.write(f"{'='*70}\n\n")
            f.write(f"【基本信息】\n")
            f.write(f"  回测期间:     {self.start_date} 至 {self.end_date}\n")
            f.write(f"  交易天数:     {len(df_stats)} 天\n")
            f.write(f"  初始资金:     {self.initial_balance:,.0f}\n")
            f.write(f"\n【收益情况】\n")
            f.write(f"  最终资产:     {final_assets:,.0f}\n")
            f.write(f"  总收益:       {total_profit:+,.0f}\n")
            f.write(f"  收益率:       {total_profit_rate:+.2f}%\n")
            f.write(f"  最大回撤:     {max_drawdown:.2f}%\n")
            f.write(f"\n【交易统计】\n")
            f.write(f"  总交易次数:   {self.total_trades}\n")
            f.write(f"  买入次数:     {self.buy_trades}\n")
            f.write(f"  卖出次数:     {self.sell_trades}\n")
            f.write(f"  日均交易:     {self.total_trades / len(df_stats):.2f} 笔/天\n")

        print(f"报告已保存至: {report_file}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='加密货币交易策略回测引擎')
    parser.add_argument('--start-date', type=str, default='2021-12-01',
                       help='回测开始日期 (格式: YYYY-MM-DD)')
    parser.add_argument('--end-date', type=str, default='2024-01-31',
                       help='回测结束日期 (格式: YYYY-MM-DD)')
    parser.add_argument('--initial-balance', type=float, default=10000000,
                       help='初始资金')
    parser.add_argument('--history-window', type=int, default=365,
                       help='历史数据窗口大小（天）')
    parser.add_argument('--cooldown', type=int, default=30,
                       help='交易冷却时间（分钟）')
    parser.add_argument('--max-trades', type=int, default=3,
                       help='每日最大交易次数')

    args = parser.parse_args()

    # 创建回测引擎
    engine = BacktestingEngine(
        start_date=args.start_date,
        end_date=args.end_date,
        initial_balance=args.initial_balance,
        history_window=args.history_window,
        signal_cooldown=args.cooldown,
        max_daily_trades=args.max_trades
    )

    # 运行回测
    engine.run_backtest()


if __name__ == "__main__":
    main()
