import json
from pathlib import Path


def count_sub_id_frequency(input_file):
    """
    纯统计子体ID相关数量和条数，展示所有子体ID的频次（按频次降序排列）

    Args:
        input_file (str): 输入文件路径
    """
    try:
        # 读取原始数据
        with open(input_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 1. 原始数据总条数
        print(f"原始数据总条数: {len(data)}")

        # 2. 统计所有子体ID的出现条数
        sub_id_counts = {}
        for item in data:
            sub_id = item.get("子体ID")
            if sub_id is not None:  # 排除子体ID为空的无效数据
                sub_id_counts[sub_id] = sub_id_counts.get(sub_id, 0) + 1

        # 3. 不同子体ID的数量（唯一值数量）
        print(f"不同的子体ID数量: {len(sub_id_counts)}")

        # 4. 显示所有子体ID（按频次降序排列，移除前10限制）
        sorted_ids = sorted(sub_id_counts.items(), key=lambda x: x[1], reverse=True)
        print("\n所有子体ID（按频次降序排列）:")
        for sub_id, count in sorted_ids:  # 去掉[:10]，遍历所有ID
            print(f"  子体ID {sub_id}: {count} 条")

        # 5. 返回完整的子体ID频次统计结果
        return sub_id_counts

    except FileNotFoundError:
        print(f"错误: 找不到文件 {input_file}")
    except json.JSONDecodeError:
        print(f"错误: 文件 {input_file} 不是有效的JSON格式")
    except Exception as e:
        print(f"统计过程中发生错误: {e}")


if __name__ == "__main__":
    # 仅配置输入文件路径
    input_file = "extracted_data_5863条.json"

    # 执行纯子体ID统计（展示所有ID频次）
    sub_id_stat_result = count_sub_id_frequency(input_file)

    # 若需查询某个具体子体ID的条数，可启用以下代码
    # target_sub_id = 9975
    # if sub_id_stat_result:
    #     print(f"\n子体ID {target_sub_id} 的数据条数: {sub_id_stat_result.get(target_sub_id, 0)}")