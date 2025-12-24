"""
水印处理模块
通过接口给图片打上水印标识
"""
import http.client
import json
from typing import List
from concurrent.futures import ThreadPoolExecutor, as_completed

# 水印接口配置
WATERMARK_API = {
    "host": "47.90.153.130",
    "port": 28801,
    "path": "/partner.SopService/MarkTempImage"
}


def add_watermark(image_url: str, note: str = "稿件图") -> str:
    """
    给图片添加水印
    
    Args:
        image_url: 原始图片URL
        note: 水印文字（如 "产品图"、"出品图"、"稿件图"）
        
    Returns:
        处理后的图片URL，失败则返回原始URL
    """
    try:
        conn = http.client.HTTPConnection(WATERMARK_API["host"], WATERMARK_API["port"], timeout=15)
        payload = json.dumps({
            "imageUrl": image_url,
            "note": note
        })
        headers = {
            'Content-Type': 'application/json',
            'Accept': '*/*',
            'Host': f"{WATERMARK_API['host']}:{WATERMARK_API['port']}",
            'Connection': 'close'
        }
        conn.request("POST", WATERMARK_API["path"], payload, headers)
        res = conn.getresponse()
        data = json.loads(res.read().decode("utf-8"))
        conn.close()
        
        # 解析返回结果
        if isinstance(data, dict):
            if data.get("markedUrl"):
                return data["markedUrl"]
            elif data.get("url"):
                return data["url"]
        
        return image_url
    except Exception as e:
        # 失败时返回原始URL
        pass
    finally:
        try:
            conn.close()
        except:
            pass
    return image_url


def batch_add_watermark(image_urls: List[str], note: str = "稿件图", max_workers: int = 3) -> List[str]:
    """
    批量给图片添加水印（并行处理）
    
    Args:
        image_urls: 图片URL列表
        note: 水印文字
        max_workers: 并行线程数
        
    Returns:
        处理后的图片URL列表（保持原顺序）
    """
    if not image_urls:
        return []
    
    processed = {}
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(add_watermark, url, note): url for url in image_urls}
        for future in as_completed(futures):
            original_url = futures[future]
            try:
                processed_url = future.result(timeout=15)
                processed[original_url] = processed_url
            except Exception:
                processed[original_url] = original_url
    
    # 按原顺序返回
    return [processed.get(url, url) for url in image_urls]


if __name__ == '__main__':
    # 测试示例
    test_url = "https://i.etsystatic.com/53631192/r/il/be82d6/7237636082/il_794xN.7237636082_5tv1.jpg"
    
    print("测试单张图片水印...")
    result = add_watermark(test_url, "产品图")
    print(f"原始URL: {test_url}")
    print(f"水印URL: {result}")