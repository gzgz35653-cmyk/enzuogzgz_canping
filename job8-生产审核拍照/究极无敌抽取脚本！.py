import requests
import json
import time
from urllib3.exceptions import InsecureRequestWarning

# 禁用SSL警告
requests.packages.urllib3.disable_warnings(InsecureRequestWarning)

# 设置请求头
headers_api1 = {
    'Accept': '*/*',
    'Accept-Language': 'zh-CN,zh;q=0.9',
    'Connection': 'keep-alive',
    'Referer': 'http://161.189.12.212:8010/',
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36',
    'token': '65a71d30-1d96-4f3f-8eac-83b972028a10'
}

headers_api2 = {
    'Accept': 'application/json',
    'Accept-Language': 'zh-CN,zh;q=0.9',
    'Connection': 'keep-alive',
    'Content-Type': 'application/json;charset=UTF-8',
    'Origin': 'http://161.189.12.212:8010',
    'Referer': 'http://161.189.12.212:8010/',
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36',
    'token': '65a71d30-1d96-4f3f-8eac-83b972028a10'
}

headers_api3 = {
    'Accept': '*/*',
    'Accept-Language': 'zh-CN,zh;q=0.9',
    'Connection': 'keep-alive',
    'Referer': 'http://161.189.12.212:8010/',
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36',
    'token': '65a71d30-1d96-4f3f-8eac-83b972028a10'
}

# Cookie
cookies = {
    'JSESSIONID': '65a71d30-1d96-4f3f-8eac-83b972028a10'
}

def get_data_from_api1(current_page, page_size):
    """获取订单列表数据"""
    try:
        url = f"http://161.189.12.212:8010/api/produce/photoOrderAudit/page?current={current_page}&pageSize={page_size}&auditStatus=1"
        response = requests.get(url, headers=headers_api1, cookies=cookies, verify=False, timeout=30)
        
        if response.status_code != 200:
            print(f"      警告：API1返回状态码 {response.status_code}")
            return {"code": -1, "msg": f"HTTP {response.status_code}", "data": []}
        
        if not response.text or not response.text.strip():
            print(f"      警告：API1返回空响应")
            return {"code": -1, "msg": "空响应", "data": []}
        
        try:
            return response.json()
        except json.JSONDecodeError as e:
            print(f"      警告：API1响应不是有效JSON，响应内容前100字符: {response.text[:100]}")
            return {"code": -1, "msg": "JSON解析失败", "data": []}
    except requests.exceptions.RequestException as e:
        print(f"      警告：API1请求异常，错误: {str(e)[:50]}")
        return {"code": -1, "msg": f"请求异常: {str(e)[:50]}", "data": []}
    except Exception as e:
        print(f"      警告：API1发生未知错误，错误: {str(e)[:50]}")
        return {"code": -1, "msg": f"未知错误: {str(e)[:50]}", "data": []}

def get_photo_url(object_id):
    """根据对象ID获取出品图URL"""
    try:
        url = "http://161.189.12.212:8010/api/sys/sysAttachment/selectByParam"
        payload = {
            "moduleName": "photo",
            "serviceName": "produce",
            "objectId": object_id
        }
        response = requests.post(url, headers=headers_api2, cookies=cookies, data=json.dumps(payload), verify=False, timeout=30)
        
        if response.status_code != 200:
            print(f"      警告：API2返回状态码 {response.status_code}，object_id={object_id}")
            return {"code": -1, "msg": f"HTTP {response.status_code}", "data": []}
        
        if not response.text or not response.text.strip():
            print(f"      警告：API2返回空响应，object_id={object_id}")
            return {"code": -1, "msg": "空响应", "data": []}
        
        try:
            return response.json()
        except json.JSONDecodeError as e:
            print(f"      警告：API2响应不是有效JSON，object_id={object_id}，响应内容前100字符: {response.text[:100]}")
            return {"code": -1, "msg": "JSON解析失败", "data": []}
    except requests.exceptions.RequestException as e:
        print(f"      警告：API2请求异常，object_id={object_id}，错误: {str(e)[:50]}")
        return {"code": -1, "msg": f"请求异常: {str(e)[:50]}", "data": []}
    except Exception as e:
        print(f"      警告：API2发生未知错误，object_id={object_id}，错误: {str(e)[:50]}")
        return {"code": -1, "msg": f"未知错误: {str(e)[:50]}", "data": []}

def get_product_images(order_item_id, product_links):
    """根据订单项ID和产品链接获取产品图片URL"""
    try:
        encoded_links = requests.utils.quote(product_links)
        url = f"http://161.189.12.212:8010/api/order/orderItem/getProductImgList/{order_item_id}?productLinks={encoded_links}"
        response = requests.get(url, headers=headers_api3, cookies=cookies, verify=False, timeout=30)
        
        # 检查响应状态码
        if response.status_code != 200:
            print(f"      警告：API3返回状态码 {response.status_code}，order_item_id={order_item_id}")
            return {}
        
        # 检查响应内容是否为空
        if not response.text or not response.text.strip():
            print(f"      警告：API3返回空响应，order_item_id={order_item_id}")
            return {}
        
        # 尝试解析JSON
        try:
            return response.json()
        except json.JSONDecodeError as e:
            print(f"      警告：API3响应不是有效JSON，order_item_id={order_item_id}，响应内容前100字符: {response.text[:100]}")
            return {}
    except requests.exceptions.RequestException as e:
        print(f"      警告：API3请求异常，order_item_id={order_item_id}，错误: {str(e)[:50]}")
        return {}
    except Exception as e:
        print(f"      警告：获取产品图片时发生未知错误，order_item_id={order_item_id}，错误: {str(e)[:50]}")
        return {}

def extract_data(max_records=100):
    """主函数：抽取数据并保存为指定格式
    Args:
        max_records (int): 最大记录数，默认100
    """
    all_data = []
    
    # 设置每页大小和总页数
    page_size = 10
    total_pages = (max_records + page_size - 1) // page_size
    
    print(f"正在获取数据，最多 {max_records} 条记录...")
    
    # 处理所有页面
    for page in range(1, total_pages + 1):
        print(f"正在处理第 {page} 页...")
        page_data = get_data_from_api1(page, page_size)
        
        if page_data.get('code') != 0:
            print("获取API1数据失败:", page_data.get('msg'))
            break
        
        process_page_data(page_data, all_data)
        
        # 检查是否达到最大记录数
        if len(all_data) >= max_records:
            all_data = all_data[:max_records]  # 截取前max_records条记录
            break
        
        # 添加延迟避免请求过于频繁
        time.sleep(1)
    
    # 保存数据到文件
    output_file = "生产审核拍照_input1.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(all_data, f, ensure_ascii=False, indent=2)
    
    print(f"数据已保存到 {output_file}，共 {len(all_data)} 条记录")

def process_page_data(page_data, all_data):
    """处理单页数据"""
    if page_data.get('code') != 0:
        print("获取页面数据失败:", page_data.get('msg'))
        return
    
    data_list = page_data.get('data', [])
    
    for item in data_list:
        try:
            # 提取基本信息
            produce_code = item.get('produceCode')
            order_item_id = item.get('orderItemId')
            photo_id = item.get('id')  # 用于获取出品图
            
            # 获取产品链接
            product_links = None
            produce_order_item = item.get('produceOrderItemVO', {})
            if produce_order_item:
                product_links = produce_order_item.get('productLinks')
            
            # 获取稿件图URL
            manuscript_url = ""
            if produce_order_item and 'produceItemManuscriptDTOS' in produce_order_item:
                manuscript_dtos = produce_order_item.get('produceItemManuscriptDTOS', [])
                if manuscript_dtos and len(manuscript_dtos) > 0:
                    manuscript_url = manuscript_dtos[0].get('thumbnailUrl', '')
            
            # 如果缺少必要信息则跳过
            if not produce_code or not photo_id or not order_item_id or not product_links:
                print(f"跳过记录，缺少必要信息: produceCode={produce_code}, photo_id={photo_id}, order_item_id={order_item_id}, product_links={product_links}")
                continue
            
            # 获取出品图URL
            photo_response = get_photo_url(photo_id)
            photo_url = ""
            if photo_response.get('code') == 0 and photo_response.get('data'):
                photo_data = photo_response.get('data')[0]
                photo_url = photo_data.get('fileUrl', '')
            
            # 获取产品图片URL
            product_image_urls = ""
            product_images_response = get_product_images(order_item_id, product_links)
            if product_images_response:
                # 处理多种可能的响应格式
                if '_id' in product_images_response and 'imgUrl' in product_images_response:
                    img_urls = product_images_response.get('imgUrl', [])
                    product_image_urls = " ".join(img_urls) if img_urls else ""
                elif 'code' in product_images_response and product_images_response.get('code') == 0:
                    data = product_images_response.get('data', {})
                    if data and 'imgUrl' in data:
                        img_urls = data.get('imgUrl', [])
                        product_image_urls = " ".join(img_urls) if img_urls else ""
                elif 'imgUrl' in product_images_response:
                    img_urls = product_images_response.get('imgUrl', [])
                    product_image_urls = " ".join(img_urls) if img_urls else ""
            
            # 构造备注信息
            custom_notes = produce_order_item.get('customNotes', '')
            
            # 组装数据
            extracted_item = {
                "produceCode": produce_code,
                "产品图": product_image_urls,
                "出品图": photo_url,
                "稿件图": manuscript_url,
                "备注": custom_notes
            }
            
            all_data.append(extracted_item)
            print(f"已处理: produceCode={produce_code}")
            
        except Exception as e:
            print(f"处理记录时出错: {e}")
            continue

if __name__ == "__main__":
    extract_data(1000)  # 只抽取1000条数据