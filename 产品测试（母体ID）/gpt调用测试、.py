#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
GPT-5 Codex API调用测试脚本
渠道: Codex满血官渠 https://code.newcli.com/codex/v1
"""

import requests
import json
import base64
import mimetypes
from datetime import datetime
from io import BytesIO
from pathlib import Path

# API配置
API_KEY = "sk-ant-oat01-n1fjJuczwMr2wbf1dmgl_9oRnoPzkDtmBUukcGvJcSWlo2nxOuIQdG41FTclep7NkrFwCn4BdvhEZjUDXC1-iID9QounKAA"
BASE_URL = "https://code.newcli.com/codex/v1"
MODEL = "gpt-5.1"  # 可选: gpt-5 或 gpt-5-codex
REASONING_EFFORT = "high"  # 可选: high, medium, low, minimal


def url_to_base64(image_url: str) -> str:
    """
    将图片URL转换为Base64编码
    
    Args:
        image_url: 图片URL
    
    Returns:
        Base64编码的图片数据 URI
    """
    try:
        print(f"\n正在下载图片: {image_url}")
        response = requests.get(image_url, timeout=30)
        response.raise_for_status()
        
        # 从 URL 扩展名推断 MIME 类型
        url_path = Path(image_url)
        ext = url_path.suffix.lower()  # 如: .png, .jpg
        
        # MIME类型映射
        mime_map = {
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.gif': 'image/gif',
            '.webp': 'image/webp',
            '.bmp': 'image/bmp'
        }
        
        # 优先使用扩展名推断，其次使用响应头
        content_type = mime_map.get(ext)
        if not content_type:
            # 尝试从响应头获取
            content_type = response.headers.get('Content-Type', 'image/png')
            # 如果是 application/octet-stream，默认使用 image/png
            if 'octet-stream' in content_type:
                content_type = 'image/png'
        
        # 转换为Base64
        image_base64 = base64.b64encode(response.content).decode('utf-8')
        data_uri = f"data:{content_type};base64,{image_base64}"
        
        print(f"✅ 图片下载成功，大小: {len(response.content)} 字节")
        print(f"✅ MIME类型: {content_type}")
        print(f"✅ Base64编码完成，长度: {len(data_uri)} 字符\n")
        
        return data_uri
    except Exception as e:
        print(f"\n❌ 图片转换失败: {str(e)}")
        return None


def test_gpt_completion(prompt: str, max_tokens: int = 2000, temperature: float = 0.7, stream: bool = True, image_url: str = None, use_base64: bool = True):
    """
    测试GPT-5 API调用
    
    Args:
        prompt: 输入提示词
        max_tokens: 最大生成token数
        temperature: 温度参数，控制随机性
        stream: 是否使用流式响应
        image_url: 图片URL（支持视觉分析）
        use_base64: 是否将图片转为Base64编码（默认True，推荐）
    
    Returns:
        API响应结果
    """
    url = f"{BASE_URL}/chat/completions"
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}"
    }
    
    # 构建消息内容
    if image_url:
        # 如果需要，将URL转换为Base64
        if use_base64:
            image_data = url_to_base64(image_url)
            if not image_data:
                print("❌ Base64转换失败，终止请求")
                return None
        else:
            image_data = image_url
        
        # 多模态消息（文本+图片）
        message_content = [
            {
                "type": "text",
                "text": prompt
            },
            {
                "type": "image_url",
                "image_url": {
                    "url": image_url
                }
            }
        ]
    else:
        # 纯文本消息
        message_content = prompt
    
    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "user",
                "content": message_content
            }
        ],
        "max_tokens": max_tokens,
        "temperature": temperature,
        "reasoning_effort": REASONING_EFFORT,
        "stream": stream
    }
    
    try:
        print(f"\n{'='*60}")
        print(f"发送请求时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"模型: {MODEL}")
        print(f"推理强度: {REASONING_EFFORT}")
        print(f"提示词: {prompt[:100]}..." if len(prompt) > 100 else f"提示词: {prompt}")
        if image_url:
            print(f"图片URL: {image_url}")
        print(f"请求URL: {url}")
        print(f"{'='*60}\n")
        
        response = requests.post(url, headers=headers, json=payload, timeout=120, stream=stream)
        
        # 调试：打印原始响应
        print(f"\n响应状态码: {response.status_code}")
        print(f"Content-Type: {response.headers.get('Content-Type', 'N/A')}")
        print(f"{'='*60}\n")
        
        response.raise_for_status()
        
        # 处理流式响应
        if stream:
            print(f"\n{'='*60}")
            print("响应内容（流式）:")
            print(f"{'='*60}\n")
            
            full_content = ""
            for line in response.iter_lines():
                if line:
                    line_text = line.decode('utf-8')
                    
                    # SSE格式: data: {...}
                    if line_text.startswith('data: '):
                        data_str = line_text[6:]  # 移除 "data: " 前缀
                        
                        # 跳过 [DONE] 标记
                        if data_str == '[DONE]':
                            break
                        
                        try:
                            chunk = json.loads(data_str)
                            
                            # 提取内容
                            if 'choices' in chunk and len(chunk['choices']) > 0:
                                delta = chunk['choices'][0].get('delta', {})
                                content = delta.get('content', '')
                                if content:
                                    print(content, end='', flush=True)
                                    full_content += content
                        except json.JSONDecodeError:
                            continue
            
            print("\n")
            print(f"\n{'='*60}")
            print(f"完整响应已接收 (共 {len(full_content)} 字符)")
            print(f"{'='*60}\n")
            
            return {"content": full_content, "stream": True}
        
        # 非流式响应
        else:
            result = response.json()
        
        # 打印响应
        print(f"\n{'='*60}")
        print("响应结果:")
        print(f"{'='*60}")
        
        if 'choices' in result and len(result['choices']) > 0:
            content = result['choices'][0]['message']['content']
            print(f"\n{content}\n")
            
            # 打印使用统计
            if 'usage' in result:
                usage = result['usage']
                print(f"\n{'='*60}")
                print("Token使用统计:")
                print(f"输入tokens: {usage.get('prompt_tokens', 'N/A')}")
                print(f"输出tokens: {usage.get('completion_tokens', 'N/A')}")
                print(f"总计tokens: {usage.get('total_tokens', 'N/A')}")
                print(f"{'='*60}\n")
        else:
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


def test_basic_query():
    """基础查询测试"""
    print("\n" + "#" * 60)
    print("# 测试1: 基础查询")
    print("#" * 60)
    
    prompt = "请用中文简要介绍一下Python语言的特点。"
    result = test_gpt_completion(prompt)
    return result


def test_code_generation():
    """代码生成测试"""
    print("\n" + "#" * 60)
    print("# 测试2: 代码生成")
    print("#" * 60)
    
    prompt = """请写一个Python函数，实现快速排序算法。
要求:
1. 函数名为 quick_sort
2. 添加详细注释
3. 包含类型提示
"""
    result = test_gpt_completion(prompt)
    return result


def test_reasoning():
    """推理能力测试"""
    print("\n" + "#" * 60)
    print("# 测试3: 推理能力")
    print("#" * 60)
    
    prompt = """一个农夫需要把狼、羊和白菜运过河，但船一次只能带一样东西。
如果狼和羊单独在一起，狼会吃掉羊；如果羊和白菜单独在一起，羊会吃掉白菜。
请给出详细的过河方案。
"""
    result = test_gpt_completion(prompt)
    return result


def test_image_description(image_url: str, prompt: str = "请详细描述这张图片的内容。", use_base64: bool = False):
    """图片描述测试"""
    print("\n" + "#" * 60)
    print("# 测试4: 图片描述（多模态）")
    print("#" * 60)
    
    result = test_gpt_completion(prompt, image_url=image_url, max_tokens=3000, use_base64=use_base64)
    return result


def test_custom_prompt(custom_prompt: str):
    """自定义提示词测试"""
    print("\n" + "#" * 60)
    print("# 自定义提示词测试")
    print("#" * 60)
    
    result = test_gpt_completion(custom_prompt)
    return result


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("GPT-5 Codex API 测试脚本")
    print("渠道: Codex满血官渠")
    print(f"Base URL: {BASE_URL}")
    print(f"Model: {MODEL}")
    print(f"Reasoning Effort: {REASONING_EFFORT}")
    print("=" * 60)
    
    # 图片描述测试
    image_url = "https://partner-esa.vimidiy.com/partner.SopService/ShowImage?id=f880b991ad15cc2c27ab6db6862d455ace0e84b0"

    # 方式1: 直接传URL（让模型服务器下载）
    # ⚠️ 注意：如果图片在中国AWS S3或内网，模型服务器可能无法访问
    # test_image_description(image_url, prompt="请详细描述这张图片的内容，包括颜色、文字、图案、排版等所有细节。", use_base64=False)
    
    # 方式2: 转Base64传输（✅ 推荐，特别是中国S3或私有图片）
    test_image_description(image_url, prompt="请详细描述这张图片的内容，包括颜色、文字、图案、排版等所有细节。", use_base64=False)
    
    # 取消注释以运行其他测试
    # test_basic_query()
    # test_code_generation()
    # test_reasoning()
    
    # 自定义测试示例
    # test_custom_prompt("你的自定义提示词")
    
    print("\n" + "=" * 60)
    print("测试完成!")
    print("=" * 60 + "\n")