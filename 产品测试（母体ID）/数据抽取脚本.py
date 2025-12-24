import requests
import json
import time
from urllib3.exceptions import InsecureRequestWarning
from pathlib import Path

# 要用SSL警告
requests.packages.urllib3.disable_warnings(InsecureRequestWarning)

# 设置请求头
headers_api1 = {
    'Accept': '*/*',
    'Accept-Language': 'zh-CN,zh;q=0.9',
    'Connection': 'keep-alive',
    'Referer': 'http://161.189.12.212:8010/',
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36',
    'token': '43e68c74-45f4-41f0-b3d1-e1dddbf602cf'
}

headers_api2 = {
    'Accept': 'application/json',
    'Accept-Language': 'zh-CN,zh;q=0.9',
    'Connection': 'keep-alive',
    'Content-Type': 'application/json;charset=UTF-8',
    'Origin': 'http://161.189.12.212:8010',
    'Referer': 'http://161.189.12.212:8010/',
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36',
    'token': '43e68c74-45f4-41f0-b3d1-e1dddbf602cf'
}

headers_api3 = {
    'Accept': '*/*',
    'Accept-Language': 'zh-CN,zh;q=0.9',
    'Connection': 'keep-alive',
    'Referer': 'http://161.189.12.212:8010/',
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36',
    'token': '43e68c74-45f4-41f0-b3d1-e1dddbf602cf'
}

# Cookie
cookies = {
    'JSESSIONID': '43e68c74-45f4-41f0-b3d1-e1dddbf602cf'
}


def get_data_from_api1(current_page, page_size, category_parent_id=None):
    """获取订单列表数据，支持按categoryParentId筛选"""
    # 构建基础URL
    base_url = "http://161.189.12.212:8010/api/produce/photoOrderAudit/page"
    params = f"current={current_page}&pageSize={page_size}&auditStatus=1"
    
    # 如果指定了categoryParentId，则添加到查询参数中
    if category_parent_id is not None:
        params += f"&categoryParentId={category_parent_id}"
    
    url = f"{base_url}?{params}"
    print(f"请求API1 URL: {url}")  # 添加调试信息
    try:
        response = requests.get(url, headers=headers_api1, cookies=cookies, verify=False, timeout=30)
        print(f"API1响应状态码: {response.status_code}")  # 添加调试信息
        
        # 检查401未授权错误
        if response.status_code == 401:
            print("❌ 错误：API返回401未授权，token可能已过期或无效！")
            print(f"   当前token: {headers_api1.get('token', '未设置')}")
            print(f"   当前JSESSIONID: {cookies.get('JSESSIONID', '未设置')}")
            print("   请检查并更新headers中的token和cookies中的JSESSIONID")
            return {"code": -1, "msg": "401未授权，token无效", "data": []}
        
        if response.status_code == 200:
            print(f"API1响应内容前200字符: {response.text[:200]}")  # 添加调试信息
            # 只有200状态码才尝试解析JSON
            try:
                return response.json()
            except ValueError as e:
                print(f"API1响应不是有效的JSON: {e}")
                print(f"实际响应内容: {response.text[:500]}")
                return {"code": -1, "msg": f"JSON解析错误: {e}", "data": []}
        else:
            print(f"API1错误响应内容: {response.text[:500]}")  # 添加调试信息
            return {"code": -1, "msg": f"HTTP {response.status_code}", "data": []}
    except requests.exceptions.RequestException as e:
        print(f"API1请求异常: {e}")
        return {"code": -1, "msg": f"请求异常: {e}", "data": []}


def get_photo_url(object_id):
    """根据对象ID获取出品图URL"""
    url = "http://161.189.12.212:8010/api/sys/sysAttachment/selectByParam"
    payload = {
        "moduleName": "photo",
        "serviceName": "produce",
        "objectId": object_id
    }
    print(f"请求API2 URL: {url}, Payload: {payload}")  # 添加调试信息
    try:
        response = requests.post(url, headers=headers_api2, cookies=cookies, data=json.dumps(payload), verify=False,
                                 timeout=30)
        print(f"API2响应状态码: {response.status_code}")  # 添加调试信息
        
        # 检查401未授权错误
        if response.status_code == 401:
            print("❌ 错误：API2返回401未授权，token可能已过期或无效！")
            return {"code": -1, "msg": "401未授权，token无效", "data": []}
        
        if response.status_code == 200:
            print(f"API2响应内容前200字符: {response.text[:200]}")  # 添加调试信息
            try:
                return response.json()
            except ValueError as e:
                print(f"API2响应不是有效的JSON: {e}")
                print(f"实际响应内容: {response.text[:500]}")
                return {"code": -1, "msg": f"JSON解析错误: {e}", "data": []}
        else:
            print(f"API2错误响应内容: {response.text[:500]}")  # 添加调试信息
            return {"code": -1, "msg": f"HTTP {response.status_code}", "data": []}
    except requests.exceptions.RequestException as e:
        print(f"API2请求异常: {e}")
        return {"code": -1, "msg": f"请求异常: {e}", "data": []}


def get_product_images(order_item_id, product_links):
    """根据订单项ID和产品链接获取产品图片URL"""
    encoded_links = requests.utils.quote(product_links)
    url = f"http://161.189.12.212:8010/api/order/orderItem/getProductImgList/{order_item_id}?productLinks={encoded_links}"
    print(f"请求API3 URL: {url}")  # 添加调试信息
    try:
        response = requests.get(url, headers=headers_api3, cookies=cookies, verify=False, timeout=30)
        print(f"API3响应状态码: {response.status_code}")  # 添加调试信息
        
        # 检查401未授权错误
        if response.status_code == 401:
            print("❌ 错误：API3返回401未授权，token可能已过期或无效！")
            return {"code": -1, "msg": "401未授权，token无效", "data": {}}
        
        if response.status_code == 200:
            print(f"API3响应内容前200字符: {response.text[:200]}")  # 添加调试信息
            try:
                return response.json()
            except ValueError as e:
                print(f"API3响应不是有效的JSON: {e}")
                print(f"实际响应内容: {response.text[:500]}")
                return {"code": -1, "msg": f"JSON解析错误: {e}", "data": {}}
        else:
            print(f"API3错误响应内容: {response.text[:500]}")  # 添加调试信息
            return {"code": -1, "msg": f"HTTP {response.status_code}", "data": {}}
    except requests.exceptions.RequestException as e:
        print(f"API3请求异常: {e}")
        return {"code": -1, "msg": f"请求异常: {e}", "data": {}}


def extract_data(max_records=10000, category_parent_id=None):
    """主函数：抽取数据并保存为指定格式
    Args:
        max_records (int): 最大记录数，默认10000
        category_parent_id (int): 筛选的categoryParentId，如果为None则不筛选
    """
    all_data = []

    try:
        # 设置每页大小和总页数
        page_size = 50  # 增大页面大小以提高效率
        total_pages = (max_records + page_size - 1) // page_size

        # 设置数据样本目录
        data_sample_dir = Path(__file__).parent / '数据样本'
        # 确保数据样本目录存在
        data_sample_dir.mkdir(exist_ok=True)

        # 保存数据到指定文件（使用脚本所在目录）
        script_dir = Path(__file__).parent
        if category_parent_id:
            output_file = script_dir / f"categoryParentId_data_{category_parent_id}.json"
        else:
            output_file = script_dir / "categoryParentId_data.json"
        
        # 确保输出文件目录存在
        output_file.parent.mkdir(parents=True, exist_ok=True)
        if category_parent_id:
            print(
                f"正在获取数据，目标 {max_records} 条记录，筛选 categoryParentId={category_parent_id}，预计需要 {total_pages} 页...")
        else:
            print(f"正在获取数据，目标 {max_records} 条记录，预计需要 {total_pages} 页...")

        print(f"正在获取数据，最多 {max_records} 条记录...")

        # 处理所有页面
        page = 1
        consecutive_empty_pages = 0  # 连续空页面计数
        max_consecutive_empty_pages = 5  # 最大连续空页面数

        while len(all_data) < max_records:
            print(f"正在处理第 {page} 页... (当前已获取 {len(all_data)} 条记录)")
            try:
                page_data = get_data_from_api1(page, page_size, category_parent_id)

                if not isinstance(page_data, dict):
                    print(f"API1响应格式异常: {type(page_data)}, content={str(page_data)[:100]}")
                    consecutive_empty_pages += 1
                    if consecutive_empty_pages >= max_consecutive_empty_pages:
                        print(f"连续 {max_consecutive_empty_pages} 页数据异常，停止抽取")
                        break
                    page += 1
                    continue

                if page_data.get('code') != 0:
                    error_msg = page_data.get('msg', '未知错误')
                    print(f"获取API1数据失败: {error_msg}")
                    
                    # 如果是401错误，立即停止
                    if '401' in str(error_msg) or '未授权' in str(error_msg) or 'token' in str(error_msg).lower():
                        print("\n❌ 检测到认证失败，请更新token和JSESSIONID后重试！")
                        print(f"   当前token: {headers_api1.get('token', '未设置')}")
                        print(f"   当前JSESSIONID: {cookies.get('JSESSIONID', '未设置')}")
                        break
                    
                    consecutive_empty_pages += 1
                    if consecutive_empty_pages >= max_consecutive_empty_pages:
                        print(f"连续 {max_consecutive_empty_pages} 页数据获取失败，停止抽取")
                        break
                    page += 1
                    continue

                # 检查是否还有更多数据
                data_list = page_data.get('data', [])
                if not data_list:
                    print(f"第 {page} 页没有数据")
                    consecutive_empty_pages += 1
                    if consecutive_empty_pages >= max_consecutive_empty_pages:
                        print(f"连续 {max_consecutive_empty_pages} 页没有数据，停止抽取")
                        break
                else:
                    consecutive_empty_pages = 0  # 重置计数器

                # 处理页面数据（根据是否指定了category_parent_id来决定是否筛选）
                process_page_data(page_data, all_data, category_parent_id)

                # 检查是否达到最大记录数
                if len(all_data) >= max_records:
                    all_data = all_data[:max_records]  # 截取前max_records条记录
                    print(f"已达到目标数量 {max_records} 条记录，停止抽取")
                    break

            except Exception as e:
                print(f"处理第 {page} 页时出错: {e}")
                consecutive_empty_pages += 1
                if consecutive_empty_pages >= max_consecutive_empty_pages:
                    print(f"连续 {max_consecutive_empty_pages} 页处理失败，停止抽取")
                    break

            page += 1
            # 添加延迟避免请求过于频繁
            time.sleep(0.5)  # 减少延迟以提高效率

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(all_data, f, ensure_ascii=False, indent=2)

        print(f"数据已保存到 {output_file}，共 {len(all_data)} 条记录")

        # 如果未达到目标数量，显示警告
        if len(all_data) < max_records:
            print(f"警告：目标抽取 {max_records} 条记录，实际只获取到 {len(all_data)} 条记录")
            print("可能原因：1.数据源本身不足 2.网络请求失败 3.数据过滤条件过严")

    except Exception as e:
        print(f"抽取数据时发生严重错误: {e}")
        import traceback
        traceback.print_exc()
        # 即使出错也尝试保存已获取的数据
        if all_data:
            if category_parent_id:
                output_file = data_sample_dir / f"{category_parent_id}_input_partial.json"
            else:
                output_file = data_sample_dir / "extracted_data_partial.json"
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(all_data, f, ensure_ascii=False, indent=2)
            print(f"部分数据已保存到 {output_file}，共 {len(all_data)} 条记录")


def process_page_data(page_data, all_data, category_parent_id=None):
    """处理单页数据，根据category_parent_id参数决定是否筛选"""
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
            # 从produceOrderItemVO中获取母体ID
            produce_order_item = item.get('produceOrderItemVO', {})
            item_category_parent_id = produce_order_item.get('categoryParentId') if produce_order_item else None

            # 获取产品链接和子体ID
            product_links = None
            item_matrix_child_id = None
            if produce_order_item:
                product_links = produce_order_item.get('productLinks')
                item_matrix_child_id = produce_order_item.get('matrixChildId')

                # 如果指定了category_parent_id，则在API层面已经筛选，此处无需再筛选
                # 保留此逻辑以备将来需要本地筛选
                if category_parent_id is not None:
                    # 注意：这里假设API已经完成了categoryParentId的筛选，所以不需要再检查
                    pass

            # 获取稿件图URL
            manuscript_url = ""
            try:
                if produce_order_item and 'produceItemManuscriptDTOS' in produce_order_item:
                    manuscript_dtos = produce_order_item.get('produceItemManuscriptDTOS', [])
                    if manuscript_dtos and len(manuscript_dtos) > 0:
                        # 尝试多个可能的URL字段
                        manuscript_data = manuscript_dtos[0]
                        manuscript_url = (manuscript_data.get('thumbnailUrl') or
                                          manuscript_data.get('url') or
                                          manuscript_data.get('fileUrl') or
                                          manuscript_data.get('downloadUrl') or "")
            except Exception as e:
                print(f"获取稿件图时出错: {e}")

            # 检查必要信息
            missing_info = []
            if not produce_code:
                missing_info.append("produce_code")
            if not photo_id:
                missing_info.append("photo_id")
            if not order_item_id:
                missing_info.append("order_item_id")
            if not product_links:
                missing_info.append("product_links")

            if missing_info:
                print(
                    f"跳过记录，缺少必要信息 {missing_info}: produceCode={produce_code}, photo_id={photo_id}, order_item_id={order_item_id}, product_links={product_links}")
                continue

            # 获取出品图URL
            photo_url = ""
            try:
                photo_response = get_photo_url(photo_id)
                if isinstance(photo_response, dict):
                    if photo_response.get('code') == 0:
                        photo_data_list = photo_response.get('data', [])
                        if photo_data_list and len(photo_data_list) > 0:
                            photo_data = photo_data_list[0]
                            # 尝试多个可能的URL字段
                            photo_url = (photo_data.get('fileUrl') or
                                         photo_data.get('filePath') or
                                         photo_data.get('url') or
                                         photo_data.get('downloadUrl') or "")
                            if not photo_url:
                                print(f"警告：出品图URL为空，photo_data={photo_data}")
                        else:
                            print(f"警告：出品图数据为空，photo_id={photo_id}")
                    else:
                        print(f"获取出品图失败，code={photo_response.get('code')}, msg={photo_response.get('msg')}")
                else:
                    print(f"出品图响应格式异常: {type(photo_response)}, content={str(photo_response)[:100]}")
            except Exception as e:
                print(f"获取出品图时出错 (photo_id={photo_id}): {e}")

            # 获取产品图片URL
            product_image_urls = ""
            try:
                product_images_response = get_product_images(order_item_id, product_links)
                if isinstance(product_images_response, dict):
                    # 处理第一种响应格式
                    if '_id' in product_images_response and 'imgUrl' in product_images_response:
                        img_urls = product_images_response.get('imgUrl', [])
                        product_image_urls = " ".join(img_urls) if img_urls else ""
                    # 处理第二种响应格式
                    elif 'code' in product_images_response and product_images_response.get('code') == 0:
                        data = product_images_response.get('data', {})
                        if data and 'imgUrl' in data:
                            img_urls = data.get('imgUrl', [])
                            product_image_urls = " ".join(img_urls) if img_urls else ""
                    # 处理第三种可能的响应格式
                    elif 'code' in product_images_response and product_images_response.get('code') == 200:
                        data = product_images_response.get('data', {})
                        if data and 'imgUrl' in data:
                            img_urls = data.get('imgUrl', [])
                            product_image_urls = " ".join(img_urls) if img_urls else ""
                    else:
                        # 如果响应中直接包含imgUrl
                        if 'imgUrl' in product_images_response:
                            img_urls = product_images_response.get('imgUrl', [])
                            product_image_urls = " ".join(img_urls) if img_urls else ""
                        else:
                            print(
                                f"产品图片响应格式未识别: {list(product_images_response.keys()) if product_images_response else 'None'}")
                else:
                    print(
                        f"产品图片响应格式异常: {type(product_images_response)}, content={str(product_images_response)[:100]}")
            except Exception as e:
                print(f"获取产品图片时出错 (order_item_id={order_item_id}): {e}")

            # 构造备注信息
            custom_notes = ""
            if produce_order_item:
                custom_notes = produce_order_item.get('customNotes', '')
                # 如果customNotes为空，尝试其他字段
                if not custom_notes:
                    custom_notes = produce_order_item.get('remark', '')
                if not custom_notes:
                    custom_notes = produce_order_item.get('description', '')

            # 组装数据（包含子体ID和母体ID）
            extracted_item = {
                "produceCode": produce_code,
                "子体ID": item_matrix_child_id,  # 添加子体ID字段
                "母体ID": item_category_parent_id,  # 添加母体ID字段
                "产品图": product_image_urls,
                "出品图": photo_url,
                "稿件图": manuscript_url,
                "备注": custom_notes
            }

            # 即使某些图片URL为空也保留记录，除非全部为空
            if product_image_urls or photo_url or manuscript_url:
                all_data.append(extracted_item)
                if category_parent_id is not None:
                    print(
                        f"已处理: produceCode={produce_code}, categoryParentId筛选={category_parent_id}, 产品图:{bool(product_image_urls)}, 出品图:{bool(photo_url)}, 稿件图:{bool(manuscript_url)}")
                else:
                    print(
                        f"已处理: produceCode={produce_code}, 产品图:{bool(product_image_urls)}, 出品图:{bool(photo_url)}, 稿件图:{bool(manuscript_url)}")
            else:
                print(f"跳过记录，所有图片URL都为空: produceCode={produce_code}")

        except Exception as e:
            print(f"处理记录时出错: {e}")
            continue


if __name__ == "__main__":
    import sys

    # 检查是否有命令行参数
    if len(sys.argv) > 1:
        try:
            # 第一个参数是categoryParentId，第二个参数是记录数
            category_parent_id = int(sys.argv[1])
            max_records = 10  # 默认10000条记录
            if len(sys.argv) > 2:
                max_records = int(sys.argv[2])
            extract_data(max_records, category_parent_id)
        except ValueError:
            print("参数错误，请提供有效的数字作为categoryParentId和记录数")
    else:
        # 默认抽取10条数据，不按categoryParentId筛选
        extract_data(10, None)