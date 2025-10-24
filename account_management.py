import json
import os
import pandas as pd
from datetime import datetime

class Account:
    def safe_float(self, val):
        """
        将输入的字符串 val 安全地转换为 float 型，若不能转换则返回 0.0
        """
        if isinstance(val, float):
            return val
        if isinstance(val, int):
            return float(val)
        if isinstance(val, str):
            try:
                # 去除千分位逗号，并去除前后空格
                s = val.replace(',', '').strip()
                return float(s)
            except Exception:
                return 0.0
        return 0.0
            
    def __init__(self, initial_balance: float = 0.0, initial_crypto: float = 0.0, fee_rate: float = 0.002, accname: str = '', overwrite: bool = False,coinname:str='BTC'):
        """
        初始化账户
        :param initial_balance: 初始可用资金
        :param initial_crypto: 初始持仓加密货币数量
        :param fee_rate: 手续费率，默认为0.2%
        """

        self.fee_rate = fee_rate  # 交易手续费率

        # 账户名处理
        if accname == '':
            self.accname = datetime.now().strftime('%y%m%d_%H%M%S')
        else:
            self.accname = accname  # 账户名字

        # 账户目录
        base_dir = '交易账户目录'
        self.acc_dir = os.path.join(base_dir, self.accname)
        self.accInfoDir = os.path.join(self.acc_dir, 'accountInfo.json')
        self.accTradeDir = os.path.join(self.acc_dir, 'accountTradeLog.csv')
        self.accountDailyStatusDir = os.path.join(self.acc_dir, 'accountDailyStatus.csv')
        print('打印所有目录')
        print(self.acc_dir)
        print(self.accInfoDir)
        print(self.accTradeDir)
        print(self.accountDailyStatusDir)
        # 判断账户目录是否存在，调用对应方法
        if os.path.isdir(self.acc_dir):
            self.loadaccount()
        else:
            self.createaccount(initial_balance, initial_crypto)

    def loadaccount(self):
        self.accInfo=json.load(open(self.accInfoDir, 'r'))
        self.accTrade=pd.read_csv(self.accTradeDir)
        self.accDailyStatus=pd.read_csv(self.acc_dir+'/accountDailyStatus.csv')
        # 账户加载方法
    import os

 
    def dumpDailyStatus(self,dailyData):
        
        # 准备需要的信息
        accinfo = self.accInfo
        date = str(dailyData['Date'])  # 防止date不是字符串

        open_price = self.safe_float(dailyData['Open'])
        close_price = open_price
        # if close_price is None:
        #     close_price = open_price
        # else:
        #     close_price = self.safe_float(close_price)


        initial_balance = self.safe_float(accinfo.get('初始资金', self.balance))
        balance = self.safe_float(accinfo.get('可用资金', self.balance))
        crypto = self.safe_float(accinfo.get('持有币数量', self.crypto))
        net_profit=balance+crypto*open_price-initial_balance
        # 简单处理字段：涨跌幅、交易量、交易额、手续费、净利润

        # 构造行
        row = {
            '日期': date,
            '开盘价': open_price,
            '收盘价': close_price,
            '涨跌幅': 0,
            '净利润': net_profit,
            '持仓数量': crypto,
            '持仓市值': crypto*open_price,
            '持仓盈亏金额': net_profit,
            '持仓盈亏率': net_profit/initial_balance
        }
        # 写入到csv
        file_exists = os.path.isfile(self.accountDailyStatusDir)
        columns = ['日期', '开盘价', '收盘价', '涨跌幅','净利润',
                '持仓数量',  '持仓市值', '持仓盈亏金额',  '持仓盈亏率']
        df_row = pd.DataFrame([row], columns=columns)
        if file_exists:
            print('file_exists',self.accountDailyStatusDir)
            df_exist = pd.read_csv(self.accountDailyStatusDir)
            df_all = pd.concat([df_exist, df_row], ignore_index=True)
            df_all.to_csv(self.accountDailyStatusDir, index=False)
        else:
            df_row.to_csv(self.accountDailyStatusDir, index=False)
        

    def createaccount(self,  initial_balance, initial_crypto,coinname:str='BTC'):
        # 账户创建方法
        self.balance = float(initial_balance)      # 可用资金（法币）
        self.crypto = float(initial_crypto)        # 持仓加密货币数量
        self.coinname = coinname
        self.accInfo={
            '初始资金': initial_balance,
            '可用资金': initial_balance,
            '持有币数量': initial_crypto,
            '币种': coinname,
            '创建账户日期': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        # 确保accInfoDir目录存在，如果有多级目录则递归创建
        import os
        acc_info_dir_path = os.path.dirname(self.accInfoDir)
        if acc_info_dir_path and not os.path.exists(acc_info_dir_path):
            os.makedirs(acc_info_dir_path, exist_ok=True)
        # 如果文件不存在则创建空文件
        if not os.path.isfile(self.accInfoDir):
            with open(self.accInfoDir, 'w') as f:
                pass
        # 创建 self.accTradeDir 文件（如果不存在），按 UTF-8 编码写入
        if not os.path.isfile(self.accTradeDir):
            with open(self.accTradeDir, 'w', encoding='utf-8') as f:
                f.write('时间,操作,价格,数量,手续费,总花费,交易后余额,交易后币数量,策略名称,策略原因\n')
        # 创建 self.accountDailyStatusDir 文件（如果不存在），按 UTF-8 编码写入
        if not os.path.isfile(self.accountDailyStatusDir):
            with open(self.accountDailyStatusDir, 'w', encoding='utf-8') as f:
                f.write('日期,开盘价,收盘价,涨跌幅,净利润,持仓数量,持仓市值,持仓盈亏金额,持仓盈亏率\n')
        
        json.dump(self.accInfo, open(self.accInfoDir, 'w', encoding='utf-8'), ensure_ascii=False, indent=4)
        
    
    def write_trade_log(self, operation: str, price: float, amount: float, fee: float, total_cost: float,strategy_name:str='',strategy_reason:str='',trade_datetime:str=datetime.now().strftime('%Y-%m-%d %H:%M:%S')):
        """
        写入交易日志到CSV文件
        :param operation: 操作类型 ('buy' 或 'sell')
        :param price: 交易价格
        :param amount: 交易数量
        :param fee: 手续费
        :param total_cost: 总成本（买入为正，卖出为负）
        """
        import csv
        import os
        
        write_header = not os.path.isfile(self.accTradeDir)
        with open(self.accTradeDir, 'a', newline='') as f:
            writer = csv.DictWriter(f,fieldnames=[
                '时间', '操作', '价格', '数量', '手续费', '总花费', '交易后余额', '交易后币数量',
                '策略名称', '策略原因'
            ])
            if write_header:
                writer.writeheader()
            writer.writerow({
                '时间':trade_datetime,
                '操作': operation,
                '价格': price,
                '数量': amount,
                '手续费': fee,
                '总花费': total_cost,
                '交易后余额': self.balance,
                '交易后币数量': self.crypto,
                '策略名称': strategy_name,
                '策略原因': strategy_reason
            })    

        # 更新 self.accInfo 的内容
        self.accInfo.update({
            '可用资金': self.balance,
            '持有币数量': self.crypto,
            '币种': self.coinname,
            '最新交易时间':trade_datetime,
            '最近更新时间': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        })
        json.dump(self.accInfo, open(self.accInfoDir, 'w', encoding='utf-8'), ensure_ascii=False, indent=4)

#创建writeToLog方法，将交易动作记录在
    def buy(self, price: float, amount: float,strategy_name:str='',strategy_reason:str='',trade_datetime:str=datetime.now().strftime('%Y-%m-%d %H:%M:%S')):
        """
        买入加密货币
        :param price: 市价
        :param amount: 想买入的加密货币数量
        :return: 实际买入数量
        """
        cost = price * amount
        fee = cost * self.fee_rate
        total_cost = cost + fee

        trade_success = False
        orig_amount = amount

        if total_cost > self.balance:
            # 资金不足，按最大可购买数量买
            buyable_amount = self.balance / (price * (1 + self.fee_rate))
            if buyable_amount > 0:
                cost = price * buyable_amount
                fee = cost * self.fee_rate
                total_cost = cost + fee
                amount = buyable_amount
                trade_success = True
            else:
                # 资金不足，买入失败
                amount = 0
                trade_success = False
        else:
            trade_success = True

        ##这里需要接入币安API，进行买入操作
        ##买入操作成功后，更新账户信息
        if trade_success and amount > 0:
            self.balance -= total_cost
            self.crypto += amount
            
            # 写入交易日志
            self.write_trade_log('buy', price, amount, fee, total_cost,strategy_name,strategy_reason,trade_datetime)


        return amount



    def sell(self, price: float, amount: float,strategy_name:str='',strategy_reason:str='',trade_datetime:str=datetime.now().strftime('%Y-%m-%d %H:%M:%S')):
        """
        卖出加密货币
        :param price: 市价
        :param amount: 想卖出的加密货币数量
        :return: 实际卖出数量
        """
        if amount > self.crypto:
            # 持仓不足，只卖出全部可卖
            amount = self.crypto
        if amount<=0:
            return 0

        proceeds = price * amount
        fee = proceeds * self.fee_rate
        net_proceeds = proceeds - fee

        self.crypto -= amount
        self.balance += net_proceeds

        ##这里需要接入币安API，进行卖出操作
        # 写入交易日志
        self.write_trade_log('sell', price, amount, fee, -net_proceeds,strategy_name,strategy_reason,trade_datetime)

        return amount

    def __str__(self):
        return f"资金余额: {self.balance:.2f}, 持有加密货币: {self.crypto:.6f}"

