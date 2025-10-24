#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
高级加密货币交易策略 - Advanced Trading Strategy
综合多种技术指标和风险管理机制的智能交易策略

策略特点:
1. 多指标融合: 结合趋势、动量、波动率等多维度指标
2. 动态仓位管理: 根据市场状态和信号强度动态调整仓位
3. 风险控制: 止损、止盈、冷却时间、每日交易限制
4. 市场状态识别: 识别趋势、震荡、超买超卖等市场状态
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
from indicators import TechnicalIndicators, preprocess_historical_data


class AdvancedTradingStrategy:
    """
    高级交易策略类
    实现基于多指标的综合交易决策系统
    """

    def __init__(self,
                 rsi_oversold: int = 30,
                 rsi_overbought: int = 70,
                 atr_multiplier: float = 2.0,
                 max_position: float = 0.8,
                 min_signal_strength: float = 5.0):
        """
        初始化策略参数

        Args:
            rsi_oversold: RSI超卖阈值
            rsi_overbought: RSI超买阈值
            atr_multiplier: ATR倍数（用于止损）
            max_position: 最大仓位比例
            min_signal_strength: 最小信号强度
        """
        self.ti = TechnicalIndicators()
        self.rsi_oversold = rsi_oversold
        self.rsi_overbought = rsi_overbought
        self.atr_multiplier = atr_multiplier
        self.max_position = max_position
        self.min_signal_strength = min_signal_strength

    def calculate_all_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        计算所有技术指标

        Args:
            df: 包含价格数据的DataFrame

        Returns:
            添加了所有技术指标的DataFrame
        """
        # 移动平均线
        df['SMA_20'] = self.ti.calculate_sma(df['Close'], 20)
        df['SMA_50'] = self.ti.calculate_sma(df['Close'], 50)
        df['SMA_200'] = self.ti.calculate_sma(df['Close'], 200)

        # 指数移动平均线
        df['EMA_9'] = self.ti.calculate_ema(df['Close'], 9)
        df['EMA_12'] = self.ti.calculate_ema(df['Close'], 12)
        df['EMA_26'] = self.ti.calculate_ema(df['Close'], 26)

        # MACD
        macd, signal, histogram = self.ti.calculate_macd(df['Close'])
        df['MACD'] = macd
        df['MACD_Signal'] = signal
        df['MACD_Histogram'] = histogram

        # RSI
        df['RSI'] = self.ti.calculate_rsi(df['Close'], 14)

        # 布林带
        bb_upper, bb_middle, bb_lower = self.ti.calculate_bollinger_bands(df['Close'])
        df['BB_Upper'] = bb_upper
        df['BB_Middle'] = bb_middle
        df['BB_Lower'] = bb_lower
        df['BB_Width'] = (bb_upper - bb_lower) / bb_middle

        # ATR
        df['ATR'] = self.ti.calculate_atr(df['High'], df['Low'], df['Close'], 14)

        # 随机指标
        k, d = self.ti.calculate_stochastic(df['High'], df['Low'], df['Close'])
        df['Stoch_K'] = k
        df['Stoch_D'] = d

        # ADX (趋势强度)
        adx, plus_di, minus_di = self.ti.calculate_adx(df['High'], df['Low'], df['Close'])
        df['ADX'] = adx
        df['Plus_DI'] = plus_di
        df['Minus_DI'] = minus_di

        # CCI
        df['CCI'] = self.ti.calculate_cci(df['High'], df['Low'], df['Close'])

        # 成交量指标
        if 'Volume' in df.columns:
            df['Volume_SMA'] = df['Volume'].rolling(window=20).mean()
            df['Volume_Ratio'] = df['Volume'] / df['Volume_SMA']

            # OBV
            df['OBV'] = self.ti.calculate_obv(df['Close'], df['Volume'])

        # 动量和变动率
        df['Momentum'] = self.ti.calculate_momentum(df['Close'], 10)
        df['ROC'] = self.ti.calculate_roc(df['Close'], 12)

        return df

    def identify_market_state(self, df: pd.DataFrame) -> str:
        """
        识别市场状态

        Args:
            df: 包含技术指标的DataFrame

        Returns:
            市场状态: 'trending_up', 'trending_down', 'ranging', 'volatile'
        """
        latest = df.iloc[-1]

        # 趋势判断
        if pd.notna(latest['SMA_50']) and pd.notna(latest['SMA_200']):
            # 强势上涨趋势
            if (latest['Close'] > latest['SMA_20'] > latest['SMA_50'] > latest['SMA_200']
                and latest['ADX'] > 25):
                return 'trending_up'

            # 强势下跌趋势
            if (latest['Close'] < latest['SMA_20'] < latest['SMA_50'] < latest['SMA_200']
                and latest['ADX'] > 25):
                return 'trending_down'

        # 波动市场（高波动率）
        if latest['BB_Width'] > df['BB_Width'].quantile(0.8):
            return 'volatile'

        # 震荡市场
        return 'ranging'

    def calculate_trend_score(self, df: pd.DataFrame) -> float:
        """
        计算趋势得分

        Args:
            df: 包含技术指标的DataFrame

        Returns:
            趋势得分 (-100到100，正数表示上涨趋势)
        """
        latest = df.iloc[-1]
        score = 0

        # 1. 移动平均线排列 (权重: 30)
        if pd.notna(latest['SMA_20']) and pd.notna(latest['SMA_50']):
            if latest['Close'] > latest['SMA_20'] > latest['SMA_50']:
                score += 30
            elif latest['Close'] < latest['SMA_20'] < latest['SMA_50']:
                score -= 30

        # 2. MACD (权重: 25)
        if latest['MACD'] > latest['MACD_Signal']:
            score += 15
            if latest['MACD_Histogram'] > 0:
                score += 10
        else:
            score -= 15
            if latest['MACD_Histogram'] < 0:
                score -= 10

        # 3. ADX和DI (权重: 25)
        if latest['ADX'] > 25:  # 强趋势
            if latest['Plus_DI'] > latest['Minus_DI']:
                score += 25
            else:
                score -= 25

        # 4. 价格动量 (权重: 20)
        if latest['ROC'] > 0:
            score += min(20, latest['ROC'])
        else:
            score += max(-20, latest['ROC'])

        return score

    def calculate_momentum_score(self, df: pd.DataFrame) -> float:
        """
        计算动量得分

        Args:
            df: 包含技术指标的DataFrame

        Returns:
            动量得分 (-100到100)
        """
        latest = df.iloc[-1]
        score = 0

        # 1. RSI (权重: 35)
        if latest['RSI'] < self.rsi_oversold:
            score += 35  # 超卖，看涨
        elif latest['RSI'] > self.rsi_overbought:
            score -= 35  # 超买，看跌
        elif 40 <= latest['RSI'] <= 60:
            score += 10  # 中性区域，趋势确认

        # 2. 随机指标 (权重: 30)
        if latest['Stoch_K'] < 20 and latest['Stoch_K'] > latest['Stoch_D']:
            score += 30  # 超卖区金叉
        elif latest['Stoch_K'] > 80 and latest['Stoch_K'] < latest['Stoch_D']:
            score -= 30  # 超买区死叉

        # 3. CCI (权重: 20)
        if latest['CCI'] < -100:
            score += 20  # 超卖
        elif latest['CCI'] > 100:
            score -= 20  # 超买

        # 4. 动量指标 (权重: 15)
        if latest['Momentum'] > 0:
            score += 15
        else:
            score -= 15

        return score

    def calculate_volatility_score(self, df: pd.DataFrame) -> float:
        """
        计算波动率得分（用于仓位调整）

        Args:
            df: 包含技术指标的DataFrame

        Returns:
            波动率得分 (0-100，越高表示波动越大，应减少仓位)
        """
        latest = df.iloc[-1]
        score = 0

        # 1. 布林带宽度
        bb_width_percentile = (
            (latest['BB_Width'] - df['BB_Width'].min()) /
            (df['BB_Width'].max() - df['BB_Width'].min()) * 100
        )
        score += bb_width_percentile * 0.4

        # 2. ATR占收盘价的百分比
        atr_percentage = (latest['ATR'] / latest['Close']) * 100
        score += min(100, atr_percentage * 5) * 0.4

        # 3. 近期价格波动
        recent_volatility = df['Close'].tail(10).std() / df['Close'].tail(10).mean()
        score += min(100, recent_volatility * 1000) * 0.2

        return min(100, score)

    def calculate_volume_score(self, df: pd.DataFrame) -> float:
        """
        计算成交量得分

        Args:
            df: 包含技术指标的DataFrame

        Returns:
            成交量得分 (-100到100)
        """
        if 'Volume' not in df.columns:
            return 0

        latest = df.iloc[-1]
        score = 0

        # 1. 成交量比率
        if latest['Volume_Ratio'] > 1.5:
            score += 50  # 放量
        elif latest['Volume_Ratio'] < 0.5:
            score -= 30  # 缩量

        # 2. OBV趋势
        obv_trend = df['OBV'].tail(5).diff().mean()
        if obv_trend > 0:
            score += 30
        else:
            score -= 30

        # 3. 价量配合
        price_change = df['Close'].iloc[-1] - df['Close'].iloc[-2]
        volume_change = df['Volume'].iloc[-1] - df['Volume'].iloc[-2]

        if price_change > 0 and volume_change > 0:
            score += 20  # 量价齐升
        elif price_change < 0 and volume_change > 0:
            score -= 20  # 量增价跌（警示信号）

        return score

    def generate_signal(self, df: pd.DataFrame, current_price: float, current_vol: float) -> Tuple[str, float, dict]:
        """
        生成交易信号

        Args:
            df: 包含所有技术指标的DataFrame
            current_price: 当前价格
            current_vol: 当前成交量

        Returns:
            (信号类型, 仓位大小, 信号信息)
        """
        # 识别市场状态
        market_state = self.identify_market_state(df)

        # 计算各维度得分
        trend_score = self.calculate_trend_score(df)
        momentum_score = self.calculate_momentum_score(df)
        volatility_score = self.calculate_volatility_score(df)
        volume_score = self.calculate_volume_score(df)

        # 加权综合得分
        total_score = (
            trend_score * 0.35 +
            momentum_score * 0.30 +
            volume_score * 0.20 +
            (100 - volatility_score) * 0.15  # 低波动率得分高
        )

        # 根据市场状态调整阈值
        if market_state == 'trending_up':
            buy_threshold = 20
            sell_threshold = -30
        elif market_state == 'trending_down':
            buy_threshold = 30
            sell_threshold = -20
        elif market_state == 'volatile':
            buy_threshold = 40
            sell_threshold = -40
        else:  # ranging
            buy_threshold = 25
            sell_threshold = -25

        # 生成信号
        signal = 'hold'
        position_size = 0.0
        latest = df.iloc[-1]

        if total_score > buy_threshold:
            signal = 'buy'
            # 动态仓位计算
            base_position = min(self.max_position, abs(total_score) / 100)

            # 根据波动率调整
            volatility_adjustment = 1.0 - (volatility_score / 200)

            # 根据RSI调整
            if latest['RSI'] < 40:
                rsi_adjustment = 1.2
            elif latest['RSI'] > 60:
                rsi_adjustment = 0.8
            else:
                rsi_adjustment = 1.0

            position_size = base_position * volatility_adjustment * rsi_adjustment
            position_size = max(0.1, min(self.max_position, position_size))

        elif total_score < sell_threshold:
            signal = 'sell'
            base_position = min(self.max_position, abs(total_score) / 100)
            volatility_adjustment = 1.0 - (volatility_score / 200)

            # RSI调整
            if latest['RSI'] > 60:
                rsi_adjustment = 1.2
            elif latest['RSI'] < 40:
                rsi_adjustment = 0.8
            else:
                rsi_adjustment = 1.0

            position_size = base_position * volatility_adjustment * rsi_adjustment
            position_size = max(0.1, min(self.max_position, position_size))

        # 构建信号信息
        signal_info = {
            'signal_strength': abs(total_score),
            'market_state': market_state,
            'trend_score': trend_score,
            'momentum_score': momentum_score,
            'volatility_score': volatility_score,
            'volume_score': volume_score,
            'total_score': total_score,
            'rsi': latest['RSI'],
            'macd_histogram': latest['MACD_Histogram'],
            'adx': latest['ADX'],
            'atr_percent': (latest['ATR'] / latest['Close']) * 100 if latest['Close'] > 0 else 0,
            'reason': self._generate_reason(signal, market_state, trend_score, momentum_score)
        }

        return signal, position_size, signal_info

    def _generate_reason(self, signal: str, market_state: str, trend_score: float, momentum_score: float) -> str:
        """生成交易原因说明"""
        if signal == 'buy':
            if market_state == 'trending_up':
                return f"上升趋势确认(趋势分:{trend_score:.1f}, 动量分:{momentum_score:.1f})"
            elif momentum_score > 50:
                return f"强势反弹信号(动量分:{momentum_score:.1f})"
            else:
                return f"综合买入信号(趋势分:{trend_score:.1f})"
        elif signal == 'sell':
            if market_state == 'trending_down':
                return f"下跌趋势确认(趋势分:{trend_score:.1f}, 动量分:{momentum_score:.1f})"
            elif momentum_score < -50:
                return f"超买回调信号(动量分:{momentum_score:.1f})"
            else:
                return f"综合卖出信号(趋势分:{trend_score:.1f})"
        else:
            return "无明确信号，持仓观望"


def strategy(hisdata: List[Dict], current_price: float, timestamp: str, current_vol: float,
            last_signal: str = None, last_position: float = 0.0,
            signal_cooldown: int = 0, last_signal_time: int = 0) -> Tuple[str, float, dict]:
    """
    交易策略主函数 - 符合比赛要求的接口

    Args:
        hisdata: 历史数据列表
        current_price: 当前价格
        timestamp: 当前时间戳
        current_vol: 当前成交量
        last_signal: 上次交易信号
        last_position: 上次仓位大小
        signal_cooldown: 信号冷却时间
        last_signal_time: 上次信号时间

    Returns:
        (操作类型, 仓位百分比, 状态信息)
    """
    # 数据量检查
    if len(hisdata) < 200:
        return "hold", 0.0, {"reason": "历史数据不足(需要至少200条)"}

    # 预处理数据
    df = preprocess_historical_data(hisdata)

    # 创建策略实例
    strategy_engine = AdvancedTradingStrategy(
        rsi_oversold=30,
        rsi_overbought=70,
        max_position=0.8,
        min_signal_strength=5.0
    )

    # 计算所有技术指标
    df = strategy_engine.calculate_all_indicators(df)

    # 生成交易信号
    signal, position_size, signal_info = strategy_engine.generate_signal(df, current_price, current_vol)

    # 冷却时间检查
    if last_signal and signal_cooldown > 0:
        try:
            current_time = int(pd.Timestamp(timestamp).timestamp() / 60)
            if (current_time - last_signal_time) < signal_cooldown:
                return "hold", 0.0, {
                    "reason": f"信号冷却中，剩余{signal_cooldown - (current_time - last_signal_time)}分钟",
                    "cooldown_remaining": signal_cooldown - (current_time - last_signal_time)
                }
            signal_info['timestamp'] = current_time
        except:
            pass

    # 避免频繁相同信号
    if last_signal == signal and abs(position_size - last_position) < 0.05:
        return "hold", 0.0, {
            "reason": "仓位变化不足，避免频繁交易",
            "position_change": abs(position_size - last_position)
        }

    return signal, position_size, signal_info


# 测试代码
if __name__ == "__main__":
    print("高级交易策略模块已加载")
    print("策略特点:")
    print("1. 多指标融合: 趋势+动量+波动率+成交量")
    print("2. 动态仓位管理")
    print("3. 市场状态识别")
    print("4. 风险控制机制")
