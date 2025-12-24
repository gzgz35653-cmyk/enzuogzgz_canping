#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Claude Opus 4.5 API调用测试脚本
渠道: AWS特价CC https://code.newcli.com/claude/aws
"""

import requests
import json
import base64
from datetime import datetime

# API配置
API_KEY = "sk-ant-oat01-n1fjJuczwMr2wbf1dmgl_9oRnoPzkDtmBUukcGvJcSWlo2nxOuIQdG41FTclep7NkrFwCn4BdvhEZjUDXC1-iID9QounKAA"
BASE_URL = "https://code.newcli.com/claude/aws"
MODEL = "claude-opus-4-5"


def url_to_base64(image_url: str) -> tuple:
    """
    将图片URL转换为Base64编码
    
    Args:
        image_url: 图片URL
    
    Returns:
        (Base64编码字符串, MIME类型)
    """
    try:
        print(f"\n正在下载图片: {image_url}")
        response = requests.get(image_url, timeout=30)
        response.raise_for_status()
        
        # 获取MIME类型
        content_type = response.headers.get('Content-Type', 'image/png')
        if 'octet-stream' in content_type:
            content_type = 'image/png'
        
        # 转换为Base64
        image_base64 = base64.b64encode(response.content).decode('utf-8')
        
        print(f"✅ 图片下载成功，大小: {len(response.content)} 字节")
        print(f"✅ MIME类型: {content_type}")
        print(f"✅ Base64编码完成\n")
        
        return image_base64, content_type
    except Exception as e:
        print(f"\n❌ 图片转换失败: {str(e)}")
        return None, None


def test_claude_chat(prompt: str, max_tokens: int = 2048, temperature: float = 0.7, image_url: str = None):
    """
    测试Claude Opus 4.5对话功能（支持图片）
    
    Args:
        prompt: 输入提示词
        max_tokens: 最大生成token数
        temperature: 温度参数，控制随机性
        image_url: 图片URL（可选）
    
    Returns:
        API响应结果
    """
    # Claude API使用 /v1/messages 端点
    url = f"{BASE_URL}/v1/messages"
    
    headers = {
        "Content-Type": "application/json",
        "x-api-key": API_KEY,
        "anthropic-version": "2023-06-01"
    }
    
    # 构建消息内容
    if image_url:
        # 将图片URL转换为Base64
        image_base64, media_type = url_to_base64(image_url)
        if not image_base64:
            print("❌ Base64转换失败，终止请求")
            return None
        
        # 多模态消息（文本+图片）- 使用Base64格式
        message_content = [
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": media_type,
                    "data": image_base64
                }
            },
            {
                "type": "text",
                "text": prompt
            }
        ]
    else:
        # 纯文本消息
        message_content = prompt
    
    payload = {
        "model": MODEL,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "messages": [
            {
                "role": "user",
                "content": message_content
            }
        ]
    }
    
    try:
        print(f"\n{'='*60}")
        print(f"发送请求时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"模型: {MODEL}")
        print(f"提示词: {prompt[:100]}..." if len(prompt) > 100 else f"提示词: {prompt}")
        if image_url:
            print(f"图片URL: {image_url}")
        print(f"请求URL: {url}")
        print(f"{'='*60}\n")
        
        response = requests.post(url, headers=headers, json=payload, timeout=120)
        
        # 打印响应信息
        print(f"\n响应状态码: {response.status_code}")
        print(f"Content-Type: {response.headers.get('Content-Type', 'N/A')}")
        print(f"{'='*60}\n")
        
        response.raise_for_status()
        
        result = response.json()
        
        # 打印响应
        print(f"\n{'='*60}")
        print("响应结果:")
        print(f"{'='*60}")
        
        # Claude API响应格式
        if 'content' in result and len(result['content']) > 0:
            content = result['content'][0]['text']
            print(f"\n{content}\n")
            
            # 打印使用统计
            if 'usage' in result:
                usage = result['usage']
                print(f"\n{'='*60}")
                print("Token使用统计:")
                print(f"输入tokens: {usage.get('input_tokens', 'N/A')}")
                print(f"输出tokens: {usage.get('output_tokens', 'N/A')}")
                print(f"{'='*60}\n")
            
            return result
        else:
            print("未找到有效响应")
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return result
            
    except requests.exceptions.RequestException as e:
        print(f"\n❌ 请求错误: {str(e)}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"状态码: {e.response.status_code}")
            print(f"响应内容: {e.response.text}")
        return None
    except Exception as e:
        print(f"\n❌ 发生错误: {str(e)}")
        return None


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("Claude Opus 4.5 API 测试脚本")
    print("渠道: AWS特价CC")
    print(f"Base URL: {BASE_URL}")
    print(f"Model: {MODEL}")
    print("=" * 60)
    
    # 图片描述测试
    print("\n" + "#" * 60)
    print("# 图片描述测试")
    print("#" * 60)
    
    image_url = "https://partner-esa.vimidiy.com/partner.SopService/ShowImage?id=85dc8d10b236bf25a804586a54697384abf75236"
    prompt = "请详细描述这张图片的内容，包括颜色、文字、图案、排版等所有细节。"
    result = test_claude_chat(prompt, image_url=image_url, max_tokens=3000)
    
    print("\n" + "=" * 60)
    print("✅ 测试完成!")
    print("=" * 60 + "\n")