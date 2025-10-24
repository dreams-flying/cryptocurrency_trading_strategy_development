##deepseek给出的一个交易策略，这是一个示例
from 模拟读取数据交易 import query_sliding_window, get_next_date_data, simulate_price_fluctuation



import pandas as pd
import numpy as np
from typing import Dict, List, Tuple

def strategy(hisdata: List[Dict], current_price: float, timestamp: str, current_vol: float, 
            last_signal: str = None, last_position: float = 0.0, 
            signal_cooldown: int = 0, last_signal_time: int = 0) -> Tuple[str, float, dict]:
    """
    综合交易策略：结合趋势跟踪、动量分析和风险管理
    
    参数:
    hisdata: 历史数据列表，每个元素是包含日期、开盘、最高、最低、收盘、成交量等数据的字典
    current_price: 当前价格
    current_vol: 当前成交量
    last_signal: 上次交易信号 ('buy', 'sell', 'hold')
    last_position: 上次仓位大小
    signal_cooldown: 信号冷却时间（分钟）
    last_signal_time: 上次信号时间戳（分钟）
    
    返回:
    tuple: (操作类型, 仓位百分比, 状态信息)
    操作类型: 'buy', 'sell', 'hold'
    仓位百分比: 0-1之间的浮点数，表示建议仓位
    状态信息: 包含信号强度、冷却状态等信息的字典
    """
    
    if len(hisdata) < 50:  # 确保有足够的历史数据
        return "hold", 0.0, {"reason": "历史数据不足"}
    
    # 转换历史数据为DataFrame便于计算
    df = preprocess_data(hisdata)
    
    # 计算技术指标
    df = calculate_indicators(df)
    
    # 获取最新指标值
    latest = df.iloc[-1]
    
    # 生成交易信号
    signal, position_size, signal_info = generate_signal_with_cooldown(
        df, latest, current_price,timestamp, current_vol, 
        last_signal, last_position, signal_cooldown, last_signal_time
    )
    
    return signal, position_size, signal_info

def preprocess_data(hisdata: List[Dict]) -> pd.DataFrame:
    """预处理历史数据"""
    df = pd.DataFrame(hisdata)
    
    # 转换数据类型
    numeric_columns = ['Open', 'High', 'Low', 'Price', 'Close']
    for col in numeric_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col].astype(str).str.replace(',', ''), errors='coerce')
    
    # 处理成交量（转换K/M等单位）
    if 'Vol.' in df.columns:
        df['Volume'] = df['Vol.'].apply(convert_volume)
    
    # 确保有收盘价列
    if 'Close' not in df.columns and 'Price' in df.columns:
        df['Close'] = df['Price']
    
    return df

def convert_volume(vol_str: str) -> float:
    """转换成交量字符串为数值"""
    if isinstance(vol_str, (int, float)):
        return float(vol_str)
    
    vol_str = str(vol_str).upper().replace(',', '')
    
    if 'K' in vol_str:
        return float(vol_str.replace('K', '')) * 1000
    elif 'M' in vol_str:
        return float(vol_str.replace('M', '')) * 1000000
    else:
        try:
            return float(vol_str)
        except:
            return 0.0

def calculate_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """计算技术指标"""
    
    # 价格数据
    close = df['Close'].values
    high = df['High'].values
    low = df['Low'].values
    volume = df['Volume'].values if 'Volume' in df.columns else np.ones(len(df))
    
    # 移动平均线
    df['MA20'] = df['Close'].rolling(window=20).mean()
    df['MA50'] = df['Close'].rolling(window=50).mean()
    df['MA9'] = df['Close'].rolling(window=9).mean()
    
    # 指数移动平均线
    df['EMA12'] = df['Close'].ewm(span=12).mean()
    df['EMA26'] = df['Close'].ewm(span=26).mean()
    
    # MACD
    df['MACD'] = df['EMA12'] - df['EMA26']
    df['MACD_Signal'] = df['MACD'].ewm(span=9).mean()
    df['MACD_Histogram'] = df['MACD'] - df['MACD_Signal']
    
    # RSI
    df['RSI'] = calculate_rsi(df['Close'], 14)
    
    # 布林带
    df['BB_Middle'] = df['Close'].rolling(window=20).mean()
    bb_std = df['Close'].rolling(window=20).std()
    df['BB_Upper'] = df['BB_Middle'] + 2 * bb_std
    df['BB_Lower'] = df['BB_Middle'] - 2 * bb_std
    df['BB_Width'] = (df['BB_Upper'] - df['BB_Lower']) / df['BB_Middle']
    
    # 成交量指标
    df['Volume_MA20'] = df['Volume'].rolling(window=20).mean()
    df['Volume_Ratio'] = df['Volume'] / df['Volume_MA20']
    
    # ATR (平均真实波幅)
    df['ATR'] = calculate_atr(df, 14)
    
    # 动量指标
    df['Momentum'] = df['Close'] / df['Close'].shift(5) - 1
    
    # 趋势强度
    df['Trend_Strength'] = calculate_trend_strength(df)
    
    return df

def calculate_rsi(prices: pd.Series, period: int) -> pd.Series:
    """计算RSI指标"""
    delta = prices.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

def calculate_atr(df: pd.DataFrame, period: int) -> pd.Series:
    """计算平均真实波幅(ATR)"""
    high_low = df['High'] - df['Low']
    high_close = np.abs(df['High'] - df['Close'].shift())
    low_close = np.abs(df['Low'] - df['Close'].shift())
    true_range = np.maximum(np.maximum(high_low, high_close), low_close)
    atr = true_range.rolling(window=period).mean()
    return atr

def calculate_trend_strength(df: pd.DataFrame) -> pd.Series:
    """计算趋势强度"""
    # 基于多个移动平均线的排列
    ma_short = df['MA9']
    ma_medium = df['MA20']
    ma_long = df['MA50']
    
    # 趋势强度评分 (0-100)
    trend_score = np.zeros(len(df))
    
    for i in range(1, len(df)):
        # 多头排列加分
        if ma_short.iloc[i] > ma_medium.iloc[i] > ma_long.iloc[i]:
            trend_score[i] += 40
        # 空头排列减分
        elif ma_short.iloc[i] < ma_medium.iloc[i] < ma_long.iloc[i]:
            trend_score[i] -= 40
        
        # 价格在MA20之上加分
        if df['Close'].iloc[i] > ma_medium.iloc[i]:
            trend_score[i] += 20
        else:
            trend_score[i] -= 20
        
        # MACD金叉/死叉
        if df['MACD'].iloc[i] > df['MACD_Signal'].iloc[i] and df['MACD'].iloc[i-1] <= df['MACD_Signal'].iloc[i-1]:
            trend_score[i] += 20
        elif df['MACD'].iloc[i] < df['MACD_Signal'].iloc[i] and df['MACD'].iloc[i-1] >= df['MACD_Signal'].iloc[i-1]:
            trend_score[i] -= 20
    
    return pd.Series(trend_score, index=df.index)

def generate_signal_with_cooldown(df: pd.DataFrame, latest: pd.Series, current_price: float, timestamp: str, current_vol: float,
                                 last_signal: str = None, last_position: float = 0.0, 
                                 signal_cooldown: int = 0, last_signal_time: int = 0) -> Tuple[str, float, dict]:
    """生成带冷却机制的交易信号"""
    
    # 获取当前时间（分钟）- 使用传入的timestamp参数
    current_time = int(pd.Timestamp(timestamp).timestamp() / 60)
    
    # 检查冷却时间
    if last_signal and (current_time - last_signal_time) < signal_cooldown:
        return "hold", 0.0, {
            "reason": f"信号冷却中，剩余{signal_cooldown - (current_time - last_signal_time)}分钟",
            "cooldown_remaining": signal_cooldown - (current_time - last_signal_time)
        }
    
    # 生成基础信号
    signal, position_size, signal_info = generate_signal(df, latest, current_price, current_vol)
    print("基础信号：",position_size)
    # 添加冷却逻辑
    if signal != "hold":
        # 检查是否与上次信号相同
        if last_signal == signal:
            # 相同信号需要更强的确认
            if signal_info.get("signal_strength", 0) < 5:  # 信号强度阈值
                return "hold", 0.0, {
                    "reason": "相同信号需要更强确认",
                    "signal_strength": signal_info.get("signal_strength", 0)
                }
        
        # 检查仓位变化是否足够大
        if last_signal and abs(position_size - last_position) < 0.01:  # 仓位变化小于3%
            return "hold", 0.0, {
                "reason": "仓位变化不足，避免频繁交易",
                "position_change": abs(position_size - last_position)
            }
    
    # 添加时间戳到信号信息
    signal_info["timestamp"] = current_time
    signal_info["cooldown_remaining"] = 0
    
    return signal, position_size, signal_info

def generate_signal(df: pd.DataFrame, latest: pd.Series, current_price: float, current_vol: float) -> Tuple[str, float, dict]:
    """生成交易信号和仓位大小"""

    # 初始化信号分数
    buy_score = 0
    sell_score = 0

    # 1. 趋势判断 (权重: 40%)
    trend_weight = 0.4

    # 多头趋势条件
    if latest['MA20'] > latest['MA50'] and latest['Close'] > latest['MA20']:
        buy_score += 40 * trend_weight
    # 空头趋势条件
    elif latest['MA20'] < latest['MA50'] and latest['Close'] < latest['MA20']:
        sell_score += 40 * trend_weight

    # 趋势强度
    if latest['Trend_Strength'] > 20:
        buy_score += 20 * trend_weight
    elif latest['Trend_Strength'] < -20:
        sell_score += 20 * trend_weight

    # 2. 动量判断 (权重: 30%)
    momentum_weight = 0.3

    # MACD信号
    if latest['MACD'] > latest['MACD_Signal'] and latest['MACD_Histogram'] > 0:
        buy_score += 25 * momentum_weight
    elif latest['MACD'] < latest['MACD_Signal'] and latest['MACD_Histogram'] < 0:
        sell_score += 25 * momentum_weight

    # RSI信号
    if latest['RSI'] < 30:
        buy_score += 15 * momentum_weight
    elif latest['RSI'] > 70:
        sell_score += 15 * momentum_weight
    elif 40 < latest['RSI'] < 60:
        if buy_score > sell_score:
            buy_score += 10 * momentum_weight
        else:
            sell_score += 10 * momentum_weight

    # 3. 波动率和风险判断 (权重: 20%)
    risk_weight = 0.2

    bb_position = (latest['Close'] - latest['BB_Lower']) / (latest['BB_Upper'] - latest['BB_Lower'])
    if bb_position < 0.2:
        buy_score += 15 * risk_weight
    elif bb_position > 0.8:
        sell_score += 15 * risk_weight

    bb_width_ma20 = df['BB_Width'].rolling(20).mean().iloc[-1] if len(df['BB_Width']) >= 20 else df['BB_Width'].mean()
    if latest['BB_Width'] < bb_width_ma20:
        position_size_multiplier = 0.9  # less strict, allow more position in low volatility
    else:
        position_size_multiplier = 0.7  # also more relaxed

    # 4. 成交量确认 (权重: 10%)
    volume_weight = 0.1

    if latest['Volume_Ratio'] > 1.2:
        if buy_score > sell_score:
            buy_score += 10 * volume_weight
        else:
            sell_score += 10 * volume_weight

    current_volume_ratio = current_vol / latest['Volume_MA20']
    if current_volume_ratio > 1.5:
        if buy_score > sell_score:
            buy_score += 5 * volume_weight

    # 生成最终信号
    signal_threshold = 5  # 放宽阈值，更容易出信号
    score_gap = buy_score - sell_score
    signal_strength = abs(score_gap)

    if score_gap > signal_threshold:
        signal = "buy"
        # 容许更高base_position（不再min到0.8,而是1.0），且叠加不严格的波动调整
        base_position = min(1.0, score_gap / 60.0)  # 控制仓位分母减小，容易取较大值
        position_size = base_position * position_size_multiplier

        # 根据波动率调整仓位，但调整上限不再过分严格
        if latest['ATR'] > 0 and latest['Close'] > 0:
            volatility_adjustment = 1.0 - min(0.3, latest['ATR'] / latest['Close'])
            position_size *= volatility_adjustment

    elif -score_gap > signal_threshold:
        signal = "sell"
        base_position = min(1.0, abs(score_gap) / 60.0)
        position_size = base_position * position_size_multiplier

        # 做空允许更高仓位，不再只到0.7
        if latest['ATR'] > 0 and latest['Close'] > 0:
            volatility_adjustment = 1.0 - min(0.3, latest['ATR'] / latest['Close'])
            position_size *= volatility_adjustment

    else:
        signal = "hold"
        position_size = 0.0

    # 仓位范围上限允许到1.0
    
    position_size = max(0.0, min(1.0, signal_strength/200))

    signal_info = {
        "signal_strength": signal_strength,
        "buy_score": buy_score,
        "sell_score": sell_score,
        "trend_strength": latest.get('Trend_Strength', 0),
        "rsi": latest.get('RSI', 50),
        "macd_histogram": latest.get('MACD_Histogram', 0),
        "volume_ratio": latest.get('Volume_Ratio', 1.0),
        "atr_percent": (latest.get('ATR', 0) / latest['Close']) * 100 if latest['Close'] > 0 else 0
    }
    
    return signal, position_size, signal_info

# 使用示例
if __name__ == "__main__":
    import datetime
    from 账户管理 import Account

    # 创建一个初始账户 (假设用 100000 资金，空加密货币)
    account = Account(initial_balance=10000000, initial_crypto=0, fee_rate=0.002)

    # 循环从 '2021-12-01' 到 2022-01-31（含）
    start_date = datetime.date(2021, 12, 1)
    end_date = datetime.date(2024, 1, 31)
    range_arg = 365

    # 状态跟踪变量
    last_signal = None
    last_position = 0.0
    signal_cooldown = 30  # 30分钟冷却时间
    last_signal_time = 0
    daily_trade_count = 0
    max_daily_trades = 3  # 每天最多3次交易

    current_date = start_date
    while current_date <= end_date:
        截止前一日的日期 = current_date.strftime("%Y-%m-%d")
        print(f"\n==== 模拟日期: {截止前一日的日期} ====")
        #比如2022年12月30日数据
        历史数据 = query_sliding_window(截止前一日的日期, range_arg)
        #当日价格就是2022年12月31日的数据
        当日价格 = get_next_date_data(截止前一日的日期)
        当日价格切片 = simulate_price_fluctuation(截止前一日的日期, 当日价格)
        daily_trade_count = 0
        account.dumpDailyStatus(当日价格)

        for price, vol, timestamp in 当日价格切片:
            # 检查每日交易限制
            if daily_trade_count >= max_daily_trades:
                print(f"达到每日交易限制({max_daily_trades}次)，跳过剩余交易")
                break
            
            ##这里是调用策略函数，返回action, position, signal_info
            action, position, signal_info = strategy(
                历史数据, price,timestamp, vol, 
                last_signal, last_position, signal_cooldown, last_signal_time,
            )
            # print(action,signal_info)
            # print("position:::",position)
            # 检查是否应该执行交易
            should_execute = False

            if action == "buy" and position > 0:
                # 买入条件：信号强度足够且不是重复信号
                if signal_info.get("signal_strength", 0) > 5:
                    should_execute = True
            elif action == "sell" and position > 0:
                # 卖出条件：信号强度足够且不是重复信号
                if signal_info.get("signal_strength", 0) > 5:
                    should_execute = True

            if should_execute:
                if action == "buy":
                    # 按照当前可用资金买入对应比例的加密货币
                    max_buy_qty = account.balance / (price * (1 + account.fee_rate))
                    buy_amount = max_buy_qty * position
                    actual_bought = account.buy(price,trade_datetime=timestamp, amount= buy_amount)
                    print(f"操作: {action}, 仓位: {position:.1%}, 买入数量: {actual_bought:.6f}，账户: {account}，日期{截止前一日的日期}")
                    print(f"信号强度: {signal_info.get('signal_strength', 0):.1f}, 原因: {signal_info.get('reason', 'N/A')}")
                    
                    # 更新状态
                    last_signal = action
                    last_position = position
                    last_signal_time = signal_info.get("timestamp", 0)
                    daily_trade_count += 1
                    
                elif action == "sell":
                    # 卖出当前仓位比例的加密货币
                    sell_amount = account.crypto * position
                    actual_sold = account.sell(price,trade_datetime=timestamp, amount= sell_amount)
                    print(f"操作: {action}, 仓位: {position:.1%}, 卖出数量: {actual_sold:.6f}，账户: {account}，日期{截止前一日的日期}")
                    print(f"信号强度: {signal_info.get('signal_strength', 0):.1f}, 原因: {signal_info.get('reason', 'N/A')}")
                    
                    # 更新状态
                    last_signal = action
                    last_position = position
                    last_signal_time = signal_info.get("timestamp", 0)
                    daily_trade_count += 1
            else:
                # 不执行交易，但显示原因
                reason = signal_info.get('reason', '信号强度不足')
                print(f"跳过交易: {action}, 仓位: {position:.1%}, 原因: {reason}")
                
        current_date += datetime.timedelta(days=1)