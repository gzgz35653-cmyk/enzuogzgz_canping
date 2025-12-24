import requests
import json

# 配置项（替换为你的实际 API Key）
GEMINI_API_KEY = "sk-ant-oat01-iKZOvsduTjjgkIEx8UzfF38bfDUsrf_v95KEeUD2W9YkUcq3LN9u5KAiPw76-TaS-v1YQT1J3NiSWgbAKeGx7o8fMTrYwAA"
BASE_URL = "https://code.newcli.com"
GEMINI_MODEL = "gemini-3-pro-preview"

# 步骤1：调用 /auth 接口获取认证凭证
def get_auth_token():
    auth_url = f"{BASE_URL}/auth"
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    # 传入 API Key 进行鉴权
    payload = {
        "apiKey": GEMINI_API_KEY
    }
    try:
        response = requests.post(auth_url, headers=headers, json=payload, timeout=30)
        if response.status_code == 200:
            auth_data = response.json()
            print("✅ 鉴权成功，返回数据：")
            print(json.dumps(auth_data, ensure_ascii=False, indent=2))
            # 根据实际返回结构提取 Token/Cookie（需根据接口返回调整）
            return auth_data.get("token") or auth_data.get("cookie")
        else:
            print(f"❌ 鉴权失败，状态码：{response.status_code}，信息：{response.text}")
            return None
    except Exception as e:
        print(f"❌ 鉴权接口调用异常：{str(e)}")
        return None

# 步骤2：使用认证凭证调用 Gemini 接口
def call_gemini_api(token):
    gemini_url = f"{BASE_URL}/gemini"
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    # 根据鉴权接口返回的凭证类型添加头部
    if token:
        # 若返回的是 Bearer Token
        headers["Authorization"] = f"Bearer {token}"
        # 若返回的是 Cookie，替换为下面这行（需根据实际 Cookie 键名调整）
        # headers["Cookie"] = f"auth_token={token}"

    payload = {
        "model": GEMINI_MODEL,
        "prompt": "请简单介绍一下自己",
        "max_tokens": 150,
        "temperature": 0.7
    }

    try:
        response = requests.post(gemini_url, headers=headers, json=payload, timeout=30)
        print("\n===== Gemini 接口响应 =====")
        print(f"状态码：{response.status_code}")
        print(f"响应内容：{json.dumps(response.json(), ensure_ascii=False, indent=2)}")
    except Exception as e:
        print(f"❌ Gemini 接口调用异常：{str(e)}")

if __name__ == "__main__":
    # 先鉴权获取凭证
    auth_token = get_auth_token()
    if auth_token:
        # 再调用 Gemini 接口
        call_gemini_api(auth_token)
    else:
        print("❌ 未获取到认证凭证，终止调用")