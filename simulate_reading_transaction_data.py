import pandas as pd
from sliding_window_daily_data import get_sliding_window_data,get_next_date_data

def query_sliding_window(ydate, range_arg):
    data = get_sliding_window_data(ydate, range_arg)
    print("获得的数据：")
    print(data)
    return data



def simulate_price_fluctuation(ydate, df):
    """
    根据给定日期获取open, high, low，模拟价格从low波动到high。
    平均每步至少变动0.5，最多100步走到high，每步输出一次价格。
    增加一个维度，按照切片的step，将一天24小时切分为step个时间戳，同步放入每个事件切片中，并用result返回。
    返回：波动价格的list，每项为 (price, volume, timestamp)
    """

    # 如果数据是空直接返回
    if df is None or len(df) == 0:
        print(f"{ydate} 无数据")
        return []

    # 假设open, high, low 列名为这些
    # 支持传入的是Series或DataFrame
    row = None
    if isinstance(df, pd.Series):
        row = df
    elif isinstance(df, pd.DataFrame):
        # 寻找日期等于ydate的那一行
        df_date = df[df['Date'] == ydate]
        if len(df_date) == 0:
            # 如果没找到完全匹配日期，试试第一行
            row = df.iloc[0]
        else:
            row = df_date.iloc[0]
    else:
        print("不支持的数据类型")
        return []

    try:
        low = float(str(row['Low']).replace(',', ''))
        high = float(str(row['High']).replace(',', ''))
    except Exception as e:
        print("数据提取失败:", e)
        return []

    if high <= low:
        print(f"{ydate} high小于等于low（异常）")
        return [low]

    MIN_STEP = 0.5
    MAX_STEPS = 100
    delta = high - low

    # 计算所需步数
    min_steps_needed = int((delta / MIN_STEP) + 0.9999)
    steps = min(MAX_STEPS, max(1, min_steps_needed))

    step_size = delta / steps

    # 取成交量，支持各种字段名
    if 'Vol.' in row:
        vol_val = row['Vol.']
    elif 'Volume' in row:
        vol_val = row['Volume']
    elif '成交量' in row:
        vol_val = row['成交量']
    else:
        vol_val = None

    # 尝试将vol_val转为float
    try:
        if isinstance(vol_val, str):
            s = vol_val.replace(',', '').strip()
            if s.endswith('K') or s.endswith('k'):
                vol = float(s[:-1]) * 1000
            elif s.endswith('M') or s.endswith('m'):
                vol = float(s[:-1]) * 1000000
            elif s.endswith('B') or s.endswith('b'):
                vol = float(s[:-1]) * 1000000000
            else:
                vol = float(s)
        else:
            vol = float(vol_val)
    except Exception as e:
        print("成交量提取/转换失败:", e)
        vol = None

    # 生成24小时的等分时间戳，覆盖steps+1份（含0点和24点）
    # ydate为YYYY-MM-DD，拼接小时
    from datetime import datetime, timedelta

    try:
        base_date = datetime.strptime(str(ydate), "%Y-%m-%d")
    except Exception:
        # 若ydate不是标准YYYY-MM-DD，降级为字符串拼接（fallback）
        base_date = None

    # 步数steps, 每步的小时数
    hour_step = 24 / steps
    result = []
    for i in range(steps):
        price = low + step_size * i
        # 时间戳
        if base_date is not None:
            hour = hour_step * i
            dt = base_date + timedelta(hours=hour)
            timestamp = dt.strftime('%Y-%m-%d %H:%M')
        else:
            timestamp = f"{ydate} {int(hour_step * i):02d}:00"
        # 成交量线性分配，按价格分布等比例
        if vol is not None:
            cur_vol = vol * ((i + 1) / steps)  # 第i步~第i+1步的成交量
        else:
            cur_vol = None
        result.append((round(price, 2),
                       round(cur_vol, 2) if cur_vol is not None else None,
                       timestamp))
    # 最后一价确保为high，成交量为总量，时间为24:00
    if base_date is not None:
        last_timestamp = (base_date + timedelta(hours=24)).strftime('%Y-%m-%d %H:%M')
    else:
        last_timestamp = f"{ydate} 24:00"
    if vol is not None:
        result.append((round(high, 2), round(vol, 2), last_timestamp))
    else:
        result.append((round(high, 2), None, last_timestamp))

    total_vol = result[-1][1] if result and result[-1][1] is not None else None
    print(f"{ydate}价格从{low}波动到{high}，共{steps}步: 总成交量={total_vol}")
    # for p, v, ts in result:
    #     print(f"价格: {p}，成交量: {v}，时间: {ts}")
    return result




if __name__ == "__main__":
    ydate = '2021-12-01'
    range_arg = 365
    historical_data=query_sliding_window(ydate, range_arg)
    price_of_the_day=get_next_date_data(ydate)
    the_day_price_slice=simulate_price_fluctuation(ydate,price_of_the_day)

    for price, vol in the_day_price_slice:

        print(f"分布价格: {price}, 对应成交量: {vol}")

    # 历史数据（query_sliding_window返回）为列表，每个元素是一个字典（dict），每个字典代表一天的数据
    # 典型字段示例：{
    #     'Date': '2021-12-01',      # 日期，字符串格式YYYY-MM-DD
    #     'Open': '109.82',          # 开盘价，字符串或float
    #     'High': '112.34',          # 最高价，字符串或float
    #     'Low': '108.75',           # 最低价，字符串或float
    #     'Close': '110.10',         # 收盘价，字符串或float
    #     'Vol.': '34.73K',          # 成交量，字符串（带单位如K/M等）
    #     其他可能字段，如'Change %'等
    # }

