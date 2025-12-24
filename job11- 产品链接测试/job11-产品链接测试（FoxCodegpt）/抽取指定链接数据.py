import json
import os
from urllib.parse import urlparse

def extract_data_by_product_link(json_file_path, target_link):
    """
    从JSON文件中抽取指定product_link的数据并保存为单独的JSON文件
    
    Args:
        json_file_path (str): JSON文件路径
        target_link (str): 目标product_link
    """
    # 读取JSON文件
    with open(json_file_path, 'r', encoding='utf-8') as file:
        data = json.load(file)
    
    # 筛选匹配的数据
    matched_items = []
    for item in data:
        if 'extra' in item and 'product_links' in item['extra']:
            if item['extra']['product_links'] == target_link:
                matched_items.append(item)
    
    if not matched_items:
        print(f"未找到product_link为 {target_link} 的数据")
        return
    
    # 提取listing ID作为文件名
    parsed_url = urlparse(target_link)
    path_parts = parsed_url.path.split('/')
    listing_id = None
    for part in path_parts:
        if part.startswith('listing'):
            listing_id = part.split('listing')[-1]
            break
    
    if not listing_id:
        # 如果无法从URL中提取ID，则使用域名和路径的一部分
        listing_id = target_link.replace('https://', '').replace('http://', '').replace('/', '_').replace('.', '_')
    
    # 创建输出文件名
    output_filename = f"{listing_id}_listing.json"
    output_path = os.path.join(os.path.dirname(json_file_path), output_filename)
    
    # 保存匹配的数据到新文件
    with open(output_path, 'w', encoding='utf-8') as outfile:
        json.dump(matched_items, outfile, ensure_ascii=False, indent=2)
    
    print(f"已找到 {len(matched_items)} 条匹配的数据")
    print(f"数据已保存到: {output_path}")

def batch_extract_data_by_product_links(json_file_path, target_links):
    """
    批量抽取多个product_link的数据
    
    Args:
        json_file_path (str): JSON文件路径
        target_links (list): 目标product_link列表
    """
    # 读取JSON文件
    with open(json_file_path, 'r', encoding='utf-8') as file:
        data = json.load(file)
    
    # 为每个链接创建文件
    for target_link in target_links:
        # 筛选匹配的数据
        matched_items = []
        for item in data:
            if 'extra' in item and 'product_links' in item['extra']:
                if item['extra']['product_links'] == target_link:
                    matched_items.append(item)
        
        if not matched_items:
            print(f"未找到product_link为 {target_link} 的数据")
            continue
        
        # 提取listing ID作为文件名
        parsed_url = urlparse(target_link)
        path_parts = parsed_url.path.split('/')
        listing_id = None
        for part in path_parts:
            if part.startswith('listing'):
                listing_id = part.split('listing')[-1]
                break
        
        if not listing_id:
            # 如果无法从URL中提取ID，则使用域名和路径的一部分
            listing_id = target_link.replace('https://', '').replace('http://', '').replace('/', '_').replace('.', '_')
        
        # 创建输出文件名
        output_filename = f"{listing_id}_listing.json"
        output_path = os.path.join(os.path.dirname(json_file_path), output_filename)
        
        # 保存匹配的数据到新文件
        with open(output_path, 'w', encoding='utf-8') as outfile:
            json.dump(matched_items, outfile, ensure_ascii=False, indent=2)
        
        print(f"已找到 {len(matched_items)} 条匹配 {target_link} 的数据")
        print(f"数据已保存到: {output_path}")

if __name__ == "__main__":
    # JSON文件路径
    json_file_path = "pass_test_cases.json"
    
    # 示例：抽取单个链接的数据
    # target_link = "https://www.etsy.com/listing/1824059597"
    # extract_data_by_product_link(json_file_path, target_link)
    
    # 示例：批量抽取多个链接的数据
    target_links = [
        "https://www.etsy.com/listing/4426116979",

        # 可以在这里添加更多链接
    ]
    
    # 批量抽取数据
    batch_extract_data_by_product_links(json_file_path, target_links)