import requests

url = "https://api.coingecko.com/api/v3/coins/bitcoin"

params = {
    "localization": "false",
    "tickers": "false",
    "market_data": "true",
    "community_data": "false",
    "developer_data": "false",
    "sparkline": "false"
}

response = requests.get(url, params=params, timeout=10)

print("状态码：", response.status_code)
print()
print(response.text)