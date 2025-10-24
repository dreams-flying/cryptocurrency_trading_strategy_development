#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
技术指标计算模块 - Technical Indicators
提供各种常用技术指标的计算功能，包括趋势、动量、波动率等指标
"""

import numpy as np
import pandas as pd
from typing import Union, Tuple


class TechnicalIndicators:
    """
    技术指标计算类
    提供各种技术指标的计算方法
    """

    @staticmethod
    def calculate_sma(data: Union[pd.Series, np.ndarray], period: int) -> pd.Series:
        """
        简单移动平均线 (Simple Moving Average)

        Args:
            data: 价格数据
            period: 周期

        Returns:
            SMA值
        """
        if isinstance(data, np.ndarray):
            data = pd.Series(data)
        return data.rolling(window=period).mean()

    @staticmethod
    def calculate_ema(data: Union[pd.Series, np.ndarray], period: int) -> pd.Series:
        """
        指数移动平均线 (Exponential Moving Average)

        Args:
            data: 价格数据
            period: 周期

        Returns:
            EMA值
        """
        if isinstance(data, np.ndarray):
            data = pd.Series(data)
        return data.ewm(span=period, adjust=False).mean()

    @staticmethod
    def calculate_rsi(data: Union[pd.Series, np.ndarray], period: int = 14) -> pd.Series:
        """
        相对强弱指标 (Relative Strength Index)

        Args:
            data: 价格数据
            period: 周期，默认14

        Returns:
            RSI值 (0-100)
        """
        if isinstance(data, np.ndarray):
            data = pd.Series(data)

        # 计算价格变化
        delta = data.diff()

        # 分别计算上涨和下跌
        gain = delta.where(delta > 0, 0)
        loss = -delta.where(delta < 0, 0)

        # 计算平均涨跌幅
        avg_gain = gain.rolling(window=period).mean()
        avg_loss = loss.rolling(window=period).mean()

        # 计算RS和RSI
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))

        return rsi

    @staticmethod
    def calculate_macd(data: Union[pd.Series, np.ndarray],
                      fast_period: int = 12,
                      slow_period: int = 26,
                      signal_period: int = 9) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        MACD指标 (Moving Average Convergence Divergence)

        Args:
            data: 价格数据
            fast_period: 快线周期，默认12
            slow_period: 慢线周期，默认26
            signal_period: 信号线周期，默认9

        Returns:
            (MACD线, 信号线, MACD柱)
        """
        if isinstance(data, np.ndarray):
            data = pd.Series(data)

        # 计算快慢EMA
        ema_fast = data.ewm(span=fast_period, adjust=False).mean()
        ema_slow = data.ewm(span=slow_period, adjust=False).mean()

        # 计算MACD线
        macd_line = ema_fast - ema_slow

        # 计算信号线
        signal_line = macd_line.ewm(span=signal_period, adjust=False).mean()

        # 计算MACD柱
        macd_histogram = macd_line - signal_line

        return macd_line, signal_line, macd_histogram

    @staticmethod
    def calculate_bollinger_bands(data: Union[pd.Series, np.ndarray],
                                  period: int = 20,
                                  std_dev: float = 2.0) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        布林带 (Bollinger Bands)

        Args:
            data: 价格数据
            period: 周期，默认20
            std_dev: 标准差倍数，默认2

        Returns:
            (上轨, 中轨, 下轨)
        """
        if isinstance(data, np.ndarray):
            data = pd.Series(data)

        # 中轨：移动平均线
        middle_band = data.rolling(window=period).mean()

        # 标准差
        std = data.rolling(window=period).std()

        # 上下轨
        upper_band = middle_band + (std * std_dev)
        lower_band = middle_band - (std * std_dev)

        return upper_band, middle_band, lower_band

    @staticmethod
    def calculate_atr(high: Union[pd.Series, np.ndarray],
                     low: Union[pd.Series, np.ndarray],
                     close: Union[pd.Series, np.ndarray],
                     period: int = 14) -> pd.Series:
        """
        平均真实波幅 (Average True Range)

        Args:
            high: 最高价数据
            low: 最低价数据
            close: 收盘价数据
            period: 周期，默认14

        Returns:
            ATR值
        """
        if isinstance(high, np.ndarray):
            high = pd.Series(high)
        if isinstance(low, np.ndarray):
            low = pd.Series(low)
        if isinstance(close, np.ndarray):
            close = pd.Series(close)

        # 计算真实波幅
        high_low = high - low
        high_close = np.abs(high - close.shift())
        low_close = np.abs(low - close.shift())

        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)

        # 计算ATR
        atr = true_range.rolling(window=period).mean()

        return atr

    @staticmethod
    def calculate_stochastic(high: Union[pd.Series, np.ndarray],
                            low: Union[pd.Series, np.ndarray],
                            close: Union[pd.Series, np.ndarray],
                            period: int = 14,
                            smooth_k: int = 3,
                            smooth_d: int = 3) -> Tuple[pd.Series, pd.Series]:
        """
        随机指标 (Stochastic Oscillator)

        Args:
            high: 最高价数据
            low: 最低价数据
            close: 收盘价数据
            period: 周期，默认14
            smooth_k: K线平滑周期，默认3
            smooth_d: D线平滑周期，默认3

        Returns:
            (K线, D线)
        """
        if isinstance(high, np.ndarray):
            high = pd.Series(high)
        if isinstance(low, np.ndarray):
            low = pd.Series(low)
        if isinstance(close, np.ndarray):
            close = pd.Series(close)

        # 计算最高价和最低价
        lowest_low = low.rolling(window=period).min()
        highest_high = high.rolling(window=period).max()

        # 计算%K
        k_fast = 100 * (close - lowest_low) / (highest_high - lowest_low)

        # 平滑%K
        k_slow = k_fast.rolling(window=smooth_k).mean()

        # 计算%D
        d = k_slow.rolling(window=smooth_d).mean()

        return k_slow, d

    @staticmethod
    def calculate_obv(close: Union[pd.Series, np.ndarray],
                     volume: Union[pd.Series, np.ndarray]) -> pd.Series:
        """
        能量潮指标 (On-Balance Volume)

        Args:
            close: 收盘价数据
            volume: 成交量数据

        Returns:
            OBV值
        """
        if isinstance(close, np.ndarray):
            close = pd.Series(close)
        if isinstance(volume, np.ndarray):
            volume = pd.Series(volume)

        # 计算价格变化方向
        price_change = close.diff()

        # 根据价格变化决定成交量符号
        obv = pd.Series(index=close.index, dtype=float)
        obv.iloc[0] = volume.iloc[0]

        for i in range(1, len(close)):
            if price_change.iloc[i] > 0:
                obv.iloc[i] = obv.iloc[i-1] + volume.iloc[i]
            elif price_change.iloc[i] < 0:
                obv.iloc[i] = obv.iloc[i-1] - volume.iloc[i]
            else:
                obv.iloc[i] = obv.iloc[i-1]

        return obv

    @staticmethod
    def calculate_adx(high: Union[pd.Series, np.ndarray],
                     low: Union[pd.Series, np.ndarray],
                     close: Union[pd.Series, np.ndarray],
                     period: int = 14) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        平均趋向指标 (Average Directional Index)

        Args:
            high: 最高价数据
            low: 最低价数据
            close: 收盘价数据
            period: 周期，默认14

        Returns:
            (ADX, +DI, -DI)
        """
        if isinstance(high, np.ndarray):
            high = pd.Series(high)
        if isinstance(low, np.ndarray):
            low = pd.Series(low)
        if isinstance(close, np.ndarray):
            close = pd.Series(close)

        # 计算+DM和-DM
        high_diff = high.diff()
        low_diff = -low.diff()

        plus_dm = pd.Series(0.0, index=high.index)
        minus_dm = pd.Series(0.0, index=high.index)

        plus_dm[(high_diff > low_diff) & (high_diff > 0)] = high_diff
        minus_dm[(low_diff > high_diff) & (low_diff > 0)] = low_diff

        # 计算ATR
        atr = TechnicalIndicators.calculate_atr(high, low, close, period)

        # 计算+DI和-DI
        plus_dm_smooth = plus_dm.rolling(window=period).sum()
        minus_dm_smooth = minus_dm.rolling(window=period).sum()

        plus_di = 100 * plus_dm_smooth / atr
        minus_di = 100 * minus_dm_smooth / atr

        # 计算DX和ADX
        dx = 100 * np.abs(plus_di - minus_di) / (plus_di + minus_di)
        adx = dx.rolling(window=period).mean()

        return adx, plus_di, minus_di

    @staticmethod
    def calculate_cci(high: Union[pd.Series, np.ndarray],
                     low: Union[pd.Series, np.ndarray],
                     close: Union[pd.Series, np.ndarray],
                     period: int = 20) -> pd.Series:
        """
        顺势指标 (Commodity Channel Index)

        Args:
            high: 最高价数据
            low: 最低价数据
            close: 收盘价数据
            period: 周期，默认20

        Returns:
            CCI值
        """
        if isinstance(high, np.ndarray):
            high = pd.Series(high)
        if isinstance(low, np.ndarray):
            low = pd.Series(low)
        if isinstance(close, np.ndarray):
            close = pd.Series(close)

        # 计算典型价格
        typical_price = (high + low + close) / 3

        # 计算SMA和平均偏差
        sma = typical_price.rolling(window=period).mean()
        mean_deviation = typical_price.rolling(window=period).apply(
            lambda x: np.mean(np.abs(x - x.mean()))
        )

        # 计算CCI
        cci = (typical_price - sma) / (0.015 * mean_deviation)

        return cci

    @staticmethod
    def calculate_williams_r(high: Union[pd.Series, np.ndarray],
                            low: Union[pd.Series, np.ndarray],
                            close: Union[pd.Series, np.ndarray],
                            period: int = 14) -> pd.Series:
        """
        威廉指标 (Williams %R)

        Args:
            high: 最高价数据
            low: 最低价数据
            close: 收盘价数据
            period: 周期，默认14

        Returns:
            Williams %R值 (-100到0)
        """
        if isinstance(high, np.ndarray):
            high = pd.Series(high)
        if isinstance(low, np.ndarray):
            low = pd.Series(low)
        if isinstance(close, np.ndarray):
            close = pd.Series(close)

        # 计算周期内最高价和最低价
        highest_high = high.rolling(window=period).max()
        lowest_low = low.rolling(window=period).min()

        # 计算Williams %R
        williams_r = -100 * (highest_high - close) / (highest_high - lowest_low)

        return williams_r

    @staticmethod
    def calculate_momentum(data: Union[pd.Series, np.ndarray], period: int = 10) -> pd.Series:
        """
        动量指标 (Momentum)

        Args:
            data: 价格数据
            period: 周期，默认10

        Returns:
            动量值
        """
        if isinstance(data, np.ndarray):
            data = pd.Series(data)

        momentum = data.diff(period)
        return momentum

    @staticmethod
    def calculate_roc(data: Union[pd.Series, np.ndarray], period: int = 12) -> pd.Series:
        """
        变动率指标 (Rate of Change)

        Args:
            data: 价格数据
            period: 周期，默认12

        Returns:
            ROC值 (%)
        """
        if isinstance(data, np.ndarray):
            data = pd.Series(data)

        roc = ((data - data.shift(period)) / data.shift(period)) * 100
        return roc


def preprocess_historical_data(hisdata: list) -> pd.DataFrame:
    """
    预处理历史数据，转换为DataFrame并清理数据

    Args:
        hisdata: 历史数据列表

    Returns:
        处理后的DataFrame
    """
    df = pd.DataFrame(hisdata)

    # 转换数值列
    numeric_columns = ['Open', 'High', 'Low', 'Price', 'Close']
    for col in numeric_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(
                df[col].astype(str).str.replace(',', ''),
                errors='coerce'
            )

    # 处理成交量
    if 'Vol.' in df.columns:
        df['Volume'] = df['Vol.'].apply(convert_volume)

    # 确保有收盘价
    if 'Close' not in df.columns and 'Price' in df.columns:
        df['Close'] = df['Price']

    return df


def convert_volume(vol_str) -> float:
    """
    转换成交量字符串为数值

    Args:
        vol_str: 成交量字符串（如'34.73K'）

    Returns:
        数值型成交量
    """
    if isinstance(vol_str, (int, float)):
        return float(vol_str)

    vol_str = str(vol_str).upper().replace(',', '')

    if 'K' in vol_str:
        return float(vol_str.replace('K', '')) * 1000
    elif 'M' in vol_str:
        return float(vol_str.replace('M', '')) * 1000000
    elif 'B' in vol_str:
        return float(vol_str.replace('B', '')) * 1000000000
    else:
        try:
            return float(vol_str)
        except:
            return 0.0


# 测试代码
if __name__ == "__main__":
    # 生成测试数据
    np.random.seed(42)
    prices = pd.Series(100 + np.cumsum(np.random.randn(100)))

    # 测试各种指标
    ti = TechnicalIndicators()

    sma = ti.calculate_sma(prices, 20)
    ema = ti.calculate_ema(prices, 20)
    rsi = ti.calculate_rsi(prices, 14)

    print("SMA (最后5个值):")
    print(sma.tail())
    print("\nEMA (最后5个值):")
    print(ema.tail())
    print("\nRSI (最后5个值):")
    print(rsi.tail())
