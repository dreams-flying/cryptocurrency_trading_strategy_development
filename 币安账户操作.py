import hashlib
import hmac
import requests
import time

# 替换为你的 API Key 和 Secret

api_key = 'joTg20KixQIbva8BwQzf7prN5RCICqZPv5NTdp7hnhlM5qvLRco0AXvzsRjFnSFo'
api_secret = 'yv7r0XGBL3lPzEiNLf7CRksrMCmS8ZBHEkNqHHAZOSivA8pSg1hMJMszfyZrUQyr'
# 请求的 URL 和参数
url = "https://api.binance.com/api/v3/account"
params = {
    "timestamp": int(time.time() * 1000),
    # 其他参数...
}

# 生成签名
def generate_signature(params, api_secret):
    # 参数排序
    sorted_params = sorted(params.items())
    query_string = "&".join([f"{k}={v}" for k, v in sorted_params])
    
    # HMAC-SHA256 签名
    signature = hmac.new(
        api_secret.encode('utf-8'),
        query_string.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    return signature

# 获取签名
signature = generate_signature(params, api_secret)

# SOCKS5代理配置
PROXY_HOST = '127.0.0.1'
PROXY_PORT = 7890
proxies = {
    'http': f'socks5://{PROXY_HOST}:{PROXY_PORT}',
    'https': f'socks5://{PROXY_HOST}:{PROXY_PORT}'
}

# 准备请求头
headers = {
    "X-MBX-APIKEY": api_key,
    "Content-Type": "application/x-www-form-urlencoded"
}

# 发送请求（使用socks代理）
response = requests.get(
    url, 
    headers=headers, 
    params={**params, "signature": signature}, 
    # proxies=proxies  
)
#需要开启系统代理  台湾 V-04 *GPT
print(response.json())