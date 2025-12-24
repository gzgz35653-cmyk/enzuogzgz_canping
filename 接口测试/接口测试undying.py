import requests
import json
import time

def test_magic_backpack_story():
    # 配置参数
    api_key = "sk-oblccONoA7UfMtuSZ3c60FBsr3sbg5qWicsf6DV299XZP89j"
    url = "https://undyapi.com/v1/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}"
    }
    
    # 图片URL
    image_url = "https://partner-esa.vimidiy.com/partner.SopService/ShowImage?id=85dc8d10b236bf25a804586a54697384abf75236"
    
    # 请求体数据 - OpenAI格式（带图片）
    data = {
        "model": "gemini-3-flash-preview",
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "请详细描述这张图片的内容，包括图片中的物体、场景、颜色、布局等细节。"
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": image_url
                        }
                    }
                ]
            }
        ],
        "temperature": 0.7,
        "max_tokens": 2000
    }

    # 重试配置
    max_retries = 3
    retry_delay = 5  # 秒
    
    # 先测试网络连通性
    print("正在测试API服务器连通性...")
    try:
        test_response = requests.get("https://vip.undyingapi.com", timeout=5)
        print(f"✓ 服务器可访问 (状态码: {test_response.status_code})")
    except requests.exceptions.Timeout:
        print("✗ 连接服务器超时，可能需要代理或VPN")
    except requests.exceptions.RequestException as e:
        print(f"✗ 无法连接到服务器: {e}")
    
    print("\n" + "="*50)
    for attempt in range(max_retries):
        try:
            print(f"正在尝试请求... (第 {attempt + 1}/{max_retries} 次)")
            print(f"请求URL: {url}")
            print(f"模型: {data['model']}")
            # 发送POST请求，设置连接超时10秒，读取超时60秒
            response = requests.post(
                url, 
                headers=headers, 
                json=data, 
                timeout=(10, 60)  # (连接超时, 读取超时)
            )
            # 检查请求是否成功
            response.raise_for_status()
            # 解析响应数据
            result = response.json()
            
            # 提取并显示图片描述
            if "choices" in result and len(result["choices"]) > 0:
                content = result["choices"][0]["message"]["content"]
                print("\n" + "="*50)
                print("图片描述：")
                print("="*50)
                print(content)
                print("\n" + "="*50)
                print(f"使用Token数: {result.get('usage', {}).get('total_tokens', 'N/A')}")
            else:
                print("响应结果：")
                print(json.dumps(result, indent=2, ensure_ascii=False))
            
            return  # 成功后退出

        except requests.exceptions.Timeout as e:
            print(f"请求超时：{e}")
            if attempt < max_retries - 1:
                print(f"等待 {retry_delay} 秒后重试...")
                time.sleep(retry_delay)
            else:
                print("已达到最大重试次数，请检查：")
                print("1. 网络连接是否正常")
                print("2. API服务器是否可访问")
                print("3. 是否需要使用代理")
                
        except requests.exceptions.RequestException as e:
            # 捕获所有请求相关的异常
            print(f"请求失败：{e}")
            if hasattr(e, 'response') and e.response is not None:
                # 输出错误响应的内容
                print(f"错误响应内容：{e.response.text}")
            break  # 非超时错误不重试

if __name__ == "__main__":
    test_magic_backpack_story()