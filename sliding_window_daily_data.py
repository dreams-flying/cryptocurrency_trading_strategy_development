import pandas as pd
from datetime import datetime, timedelta

def parse_vol(val):
    """
    将成交量字符串统一为数字（单位为1，不带K/B/M）。
    例如: '34.73K' -> 34730, '41.41K' -> 41410, '2.5M' -> 2500000, '900' -> 900, '4.1B'-> 4100000000
    """
    if pd.isnull(val):
        return None
    if isinstance(val, (int, float)):
        return val
    s = str(val).strip().replace(",", "")
    if s.endswith("K") or s.endswith("k"):
        return float(s[:-1]) * 1_000
    elif s.endswith("M") or s.endswith("m"):
        return float(s[:-1]) * 1_000_000
    elif s.endswith("B") or s.endswith("b"):
        return float(s[:-1]) * 1_000_000_000
    else:
        try:
            return float(s)
        except:
            return None

def parse_price(val):
    """
    解析价格字符串，处理逗号分隔符
    例如: '108,234.2' -> 108234.2
    """
    if pd.isnull(val):
        return None
    if isinstance(val, (int, float)):
        return val
    s = str(val).strip().replace(",", "")
    try:
        return float(s)
    except:
        return None

def get_sliding_window_data(enddate, range_days, csv_file='HistoricalData.csv'):
    """
    读取HistoricalData.csv，返回滑动窗口内的日盘口数据
    :param enddate: str, 结束日期 (如 '2024-06-01' 或 datetime/date 对象)
    :param range_days: int, 向前取的天数（窗口长度，包括enddate当天）
    :param csv_file: str, CSV文件名
    :return: DataFrame，滑动窗口的日盘口数据（按日期升序排列）
    """
    # 读取数据
    df = pd.read_csv(csv_file)

    # 日期列字段名兼容处理
    date_col = None
    for col in ['Date', 'date', '日期']:
        if col in df.columns:
            date_col = col
            break
    if date_col is None:
        raise ValueError('找不到日期列，请检查CSV文件结构.')

    # Vol字段单位转换
    vol_col = None
    for col in ['Vol.', 'Volume', '成交量']:
        if col in df.columns:
            vol_col = col
            break
    if vol_col is not None:
        df[vol_col] = df[vol_col].map(parse_vol)
    
    # 价格字段处理（去除逗号）
    price_cols = ['Price', 'Open', 'High', 'Low']
    for col in price_cols:
        if col in df.columns:
            df[col] = df[col].map(parse_price)

    # 标准化日期格式
    def parse_date(s):
        # 支持常见格式，包括CSV文件中的格式
        for fmt in ("%m/%d/%Y"):
            try:
                return datetime.strptime(str(s), fmt).date()
            except Exception:
                continue
        # pandas自动解析最后尝试
        try:
            return pd.to_datetime(s).date()
        except:
            raise ValueError(f'无法解析日期字符串: {s}')

    df[date_col] = df[date_col].map(parse_date)

    # 结束日期转datetime.date对象
    if isinstance(enddate, str):
        end_dt = parse_date(enddate)
    elif isinstance(enddate, datetime):
        end_dt = enddate.date()
    else:
        end_dt = enddate # 若已是date对象

    # historicalData已按日期升序排列，直接定位enddate所在行，向上取range_days行数据
    idx = df[df[date_col] == end_dt].index
    if len(idx) == 0:
        raise ValueError(f"未找到指定的enddate: {enddate}")
    idx = idx[0]
    start_idx = max(0, idx - range_days + 1)
    window_df = df.iloc[start_idx:idx+1].copy()

    # 返回窗口内的数据
    return window_df

def get_next_date_data(enddate, csv_file='HistoricalData.csv'):
    """
    给定enddate，返回其nextdate（下一个交易日，按csv数据日期升序）对应的当日数据
    :param enddate: str 或 datetime/date，参考日
    :param csv_file: str, CSV文件名
    :return: Series（某日数据），如找不到nextdate则返回None
    """
    df = pd.read_csv(csv_file)

    # 日期列字段名兼容处理
    date_col = None
    for col in ['Date', 'date', '日期']:
        if col in df.columns:
            date_col = col
            break
    if date_col is None:
        raise ValueError('找不到日期列，请检查CSV文件结构.')
    
    # Vol字段单位转换
    def parse_vol(val):
        if pd.isnull(val):
            return None
        if isinstance(val, (int, float)):
            return val
        s = str(val).strip().replace(",", "")
        if s.endswith("K") or s.endswith("k"):
            return float(s[:-1]) * 1_000
        elif s.endswith("M") or s.endswith("m"):
            return float(s[:-1]) * 1_000_000
        elif s.endswith("B") or s.endswith("b"):
            return float(s[:-1]) * 1_000_000_000
        else:
            try:
                return float(s)
            except:
                return None

    vol_col = None
    for col in ['Vol.', 'Volume', '成交量']:
        if col in df.columns:
            vol_col = col
            break
    if vol_col is not None:
        df[vol_col] = df[vol_col].map(parse_vol)

    # 标准化日期格式
    def parse_date(s):
        for fmt in ("%m/%d/%Y"):
            try:
                return datetime.strptime(str(s), fmt).date()
            except Exception:
                continue
        try:
            return pd.to_datetime(s).date()
        except:
            raise ValueError(f'无法解析日期字符串: {s}')
    df[date_col] = df[date_col].map(parse_date)

    # 将enddate转为date对象
    if isinstance(enddate, str):
        end_dt = parse_date(enddate)
    elif isinstance(enddate, datetime):
        end_dt = enddate.date()
    else:
        end_dt = enddate # 若已是date对象

    # 升序排列所有日期
    sorted_dates = sorted(df[date_col].unique())
    for idx, dt in enumerate(sorted_dates):
        if dt == end_dt:
            if idx+1 < len(sorted_dates):
                next_dt = sorted_dates[idx+1]
                next_row = df[df[date_col] == next_dt]
                if not next_row.empty:
                    # 若当天多条，取第一条
                    return next_row.iloc[0]
            break
    return None


def main():
    csv_path = 'HistoricalData.csv'
    end_date = '2021-12-01'
    window_days = 10

    # 调用滑动窗口数据获取函数
    # 参数顺序：enddate, range_days, csv_file
    window_df = get_sliding_window_data(end_date, window_days, csv_path)
    print(window_df)

if __name__ == '__main__':
    main()
