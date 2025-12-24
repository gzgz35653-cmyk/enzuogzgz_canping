import json
from collections import Counter

def count_products_by_link(json_file_path):
    """
    统计JSON文件中每个商品链接的产品数量
    """
    try:
        # 读取JSON文件
        with open(json_file_path, 'r', encoding='utf-8') as file:
            data = json.load(file)
        
        # 提取所有product_links
        product_links = []
        for item in data:
            if 'extra' in item and 'product_links' in item['extra']:
                link = item['extra']['product_links']
                if link:  # 只添加非空链接
                    product_links.append(link)
        
        # 统计每个链接出现的次数
        link_counts = Counter(product_links)
        
        # 按出现次数降序排列
        sorted_links = sorted(link_counts.items(), key=lambda x: x[1], reverse=True)
        
        # 输出结果
        print(f"总共找到 {len(data)} 条记录")
        print(f"有效商品链接种类数: {len(link_counts)}")
        print("\n商品链接统计结果:")
        print("-" * 80)
        print(f"{'排名':<4} {'链接':<50} {'数量':<6}")
        print("-" * 80)
        
        for i, (link, count) in enumerate(sorted_links, 1):
            # 截取链接显示，避免过长
            display_link = link[:47] + "..." if len(link) > 50 else link
            print(f"{i:<4} {display_link:<50} {count:<6}")
        
        return link_counts
        
    except FileNotFoundError:
        print(f"错误: 找不到文件 {json_file_path}")
    except json.JSONDecodeError:
        print(f"错误: {json_file_path} 不是有效的JSON文件")
    except Exception as e:
        print(f"发生错误: {str(e)}")

if __name__ == "__main__":
    # 指定JSON文件路径
    json_file_path = "pass_test_cases.json"
    
    # 统计商品链接
    result = count_products_by_link(json_file_path)