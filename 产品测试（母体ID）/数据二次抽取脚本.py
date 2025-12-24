import json
from pathlib import Path
import os

def extract_data_by_sub_id(input_file, target_sub_id, output_file, max_count=30):
    """
    从JSON文件中抽取指定子体ID的数据
    
    Args:
        input_file (str): 输入文件路径
        target_sub_id (int): 目标子体ID
        output_file (str): 输出文件路径
        max_count (int): 最大抽取数量，默认30条
    """
    try:
        # 读取原始数据
        with open(input_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        print(f"原始数据总条数: {len(data)}")
        
        # 统计所有子体ID
        sub_id_counts = {}
        for item in data:
            sub_id = item.get("子体ID")
            if sub_id in sub_id_counts:
                sub_id_counts[sub_id] += 1
            else:
                sub_id_counts[sub_id] = 1
        
        print(f"不同的子体ID数量: {len(sub_id_counts)}")
        print(f"目标子体ID {target_sub_id} 的数据条数: {sub_id_counts.get(target_sub_id, 0)}")
        
        # 显示数量最多的前10个子体ID
        sorted_ids = sorted(sub_id_counts.items(), key=lambda x: x[1], reverse=True)
        print("\n数量最多的前10个子体ID:")
        for sub_id, count in sorted_ids[:10]:
            print(f"  子体ID {sub_id}: {count} 条")
        
        # 筛选指定子体ID的数据
        filtered_data = []
        for item in data:
            if item.get("子体ID") == target_sub_id:
                filtered_data.append(item)
                # 限制数量
                if len(filtered_data) >= max_count:
                    break
        
        # 保存筛选后的数据
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(filtered_data, f, ensure_ascii=False, indent=2)
        
        print(f"\n成功抽取 {len(filtered_data)} 条子体ID为 {target_sub_id} 的数据")
        print(f"数据已保存到: {output_file}")
        
        # 显示前几条数据作为预览
        if filtered_data:
            print("\n数据预览:")
            for i, item in enumerate(filtered_data[:3]):
                print(f"第{i+1}条: produceCode={item.get('produceCode')}, 子体ID={item.get('子体ID')}")
        
        return filtered_data
        
    except FileNotFoundError:
        print(f"错误: 找不到文件 {input_file}")
    except json.JSONDecodeError:
        print(f"错误: 文件 {input_file} 不是有效的JSON格式")
    except Exception as e:
        print(f"处理过程中发生错误: {e}")

def extract_data_by_parent_id(input_file, target_parent_id, output_file, max_count=30):
    """
    从JSON文件中抽取指定母体ID的数据
    
    Args:
        input_file (str): 输入文件路径
        target_parent_id (int): 目标母体ID
        output_file (str): 输出文件路径
        max_count (int): 最大抽取数量，默认30条
    """
    try:
        # 读取原始数据
        with open(input_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        print(f"原始数据总条数: {len(data)}")
        
        # 统计所有母体ID
        parent_id_counts = {}
        for item in data:
            parent_id = item.get("母体ID")
            if parent_id in parent_id_counts:
                parent_id_counts[parent_id] += 1
            else:
                parent_id_counts[parent_id] = 1
        
        print(f"不同的母体ID数量: {len(parent_id_counts)}")
        print(f"目标母体ID {target_parent_id} 的数据条数: {parent_id_counts.get(target_parent_id, 0)}")
        
        # 显示数量最多的前10个母体ID
        sorted_ids = sorted(parent_id_counts.items(), key=lambda x: x[1], reverse=True)
        print("\n数量最多的前10个母体ID:")
        for parent_id, count in sorted_ids[:10]:
            print(f"  母体ID {parent_id}: {count} 条")
        
        # 筛选指定母体ID的数据
        filtered_data = []
        for item in data:
            if item.get("母体ID") == target_parent_id:
                filtered_data.append(item)
                # 限制数量
                if len(filtered_data) >= max_count:
                    break
        
        # 保存筛选后的数据
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(filtered_data, f, ensure_ascii=False, indent=2)
        
        print(f"\n成功抽取 {len(filtered_data)} 条母体ID为 {target_parent_id} 的数据")
        print(f"数据已保存到: {output_file}")
        
        # 显示前几条数据作为预览
        if filtered_data:
            print("\n数据预览:")
            for i, item in enumerate(filtered_data[:3]):
                print(f"第{i+1}条: produceCode={item.get('produceCode')}, 母体ID={item.get('母体ID')}")
        
        return filtered_data
        
    except FileNotFoundError:
        print(f"错误: 找不到文件 {input_file}")
    except json.JSONDecodeError:
        print(f"错误: 文件 {input_file} 不是有效的JSON格式")
    except Exception as e:
        print(f"处理过程中发生错误: {e}")

if __name__ == "__main__":
    # 配置参数
    input_file = str(Path(__file__).parent / "categoryParentId_data.json")
    
    # 询问用户按什么ID抽取数据
    extract_type = input("请选择抽取方式 (1: 按子体ID抽取, 2: 按母体ID抽取): ")
    
    # 设置数据样本目录
    data_sample_dir = Path(__file__).parent / '数据样本'
    # 确保数据样本目录存在
    data_sample_dir.mkdir(exist_ok=True)
    
    # 检查输入文件是否存在
    if not os.path.exists(input_file):
        print(f"错误: 找不到文件 {input_file}")
        exit(1)
    
    try:
        if extract_type == "1":
            target_sub_id = int(input("请输入目标子体ID: "))
            max_count = int(input("请输入最大抽取数量 (默认10): ") or 11)
            # 将输出文件设置在数据样本目录下
            output_file = data_sample_dir / f"{target_sub_id}_input.json"
            # 执行抽取
            extract_data_by_sub_id(input_file, target_sub_id, output_file, max_count)
        elif extract_type == "2":
            target_parent_id = int(input("请输入目标母体ID: "))
            max_count = int(input("请输入最大抽取数量 (默认10): ") or 11)
            # 将输出文件设置在数据样本目录下
            output_file = data_sample_dir / f"{target_parent_id}_input.json"
            # 执行抽取
            extract_data_by_parent_id(input_file, target_parent_id, output_file, max_count)
        else:
            print("无效的选择，请输入1或2")
    except ValueError:
        print("输入错误，请确保输入的是有效数字")
    except KeyboardInterrupt:
        print("\n程序已被用户中断")
    except Exception as e:
        print(f"程序执行出错: {e}")