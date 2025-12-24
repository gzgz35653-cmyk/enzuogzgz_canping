#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
简单测试脚本，用于验证API连接是否正常
"""

import json
import requests
from pathlib import Path

# API配置
API_KEY = "sk-bFbE6BpDnJyx1SgYskJhppISbwRInnK3IyJKIkQICr7o8Bp5"
BASE_URL = "https://api.bltcy.ai/v1/chat/completions"
MODEL = "gpt-5"

def test_api_connection():
    """测试API连接"""
    print("测试API连接...")
    
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    # 简单的测试消息
    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "user",
                "content": "你好，请回复'测试成功'四个字"
            }
        ],
        "max_tokens": 100
    }
    
    try:
        response = requests.post(
            BASE_URL,
            headers=headers,
            json=payload,
            timeout=30
        )
        
        print(f"状态码: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print("API响应:")
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return True
        else:
            print(f"错误响应: {response.text}")
            return False
            
    except Exception as e:
        print(f"连接错误: {e}")
        return False

if __name__ == "__main__":
    print("=== API连接测试 ===")
    success = test_api_connection()
    if success:
        print("\n✅ API连接测试成功!")
    else:
        print("\n❌ API连接测试失败!")