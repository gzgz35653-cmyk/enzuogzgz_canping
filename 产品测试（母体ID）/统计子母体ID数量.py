import json
from pathlib import Path
import os


# -------------------------- 统计类（展示每个ID对应条数） --------------------------
class DataCountWithIdFrequency:
    """统计类：展示子体ID/母体ID各自的出现条数（按频次排序）+ 核心数量统计"""

    def __init__(self, data):
        self.data = data
        self.total_data_count = len(data)  # 原始数据总条数

    def count_field_frequency(self, field_name):
        """
        统计指定字段的频次（每个值对应出现条数）
        返回：唯一数量、非空条数、按频次降序排列的(ID, 条数)列表
        """
        field_frequency = {}
        # 统计每个ID的出现次数
        for item in self.data:
            field_val = item.get(field_name)
            if field_val is not None:  # 仅统计非空ID
                field_frequency[field_val] = field_frequency.get(field_val, 0) + 1

        # 按出现条数降序排序
        sorted_frequency = sorted(field_frequency.items(), key=lambda x: x[1], reverse=True)
        unique_count = len(field_frequency)  # 唯一ID数量
        total_field_count = sum(field_frequency.values())  # 非空数据总条数
        return unique_count, total_field_count, sorted_frequency

    def batch_count_sub_and_parent(self):
        """批量统计并展示子体ID/母体ID的频次（每个ID对应条数）"""
        # 统计子体ID（数量+每个ID对应条数）
        sub_unique, sub_total, sub_sorted_freq = self.count_field_frequency("子体ID")
        # 统计母体ID（数量+每个ID对应条数）
        parent_unique, parent_total, parent_sorted_freq = self.count_field_frequency("母体ID")

        # 输出统计结果（含每个ID对应条数）
        print("=" * 50)
        print("子体ID/母体ID 频次统计报告")
        print("=" * 50)
        print(f"原始数据总条数：{self.total_data_count}")

        # 展示子体ID详情
        print("\n" + "-" * 40)
        print(f"【子体ID统计】")
        print(f"  不同子体ID数量（唯一值）：{sub_unique}")
        print(f"  子体ID非空数据条数：{sub_total}")
        print(f"  各子体ID对应出现条数（按频次降序）：")
        for sub_id, count in sub_sorted_freq:
            print(f"    子体ID {sub_id}: {count} 条")

        # 展示母体ID详情
        print("\n" + "-" * 40)
        print(f"【母体ID统计】")
        print(f"  不同母体ID数量（唯一值）：{parent_unique}")
        print(f"  母体ID非空数据条数：{parent_total}")
        print(f"  各母体ID对应出现条数（按频次降序）：")
        for parent_id, count in parent_sorted_freq:
            print(f"    母体ID {parent_id}: {count} 条")

        print("\n" + "=" * 50)

        # 返回完整统计结果
        return {
            "原始数据总条数": self.total_data_count,
            "子体ID_唯一数量": sub_unique,
            "子体ID_非空条数": sub_total,
            "子体ID_频次排序": sub_sorted_freq,
            "母体ID_唯一数量": parent_unique,
            "母体ID_非空条数": parent_total,
            "母体ID_频次排序": parent_sorted_freq
        }


# -------------------------- 主程序（纯统计，无抽取逻辑） --------------------------
if __name__ == "__main__":
    # 配置输入文件路径
    input_file = str(Path(__file__).parent / "categoryParentId_data.json")

    # 检查文件是否存在
    if not os.path.exists(input_file):
        print(f"错误：找不到输入文件 {input_file}")
        exit(1)

    # 执行统计
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            raw_data = json.load(f)

        count_obj = DataCountWithIdFrequency(raw_data)
        stat_result = count_obj.batch_count_sub_and_parent()

        print("\n统计完成，已展示所有ID对应出现条数～")

    except json.JSONDecodeError:
        print(f"错误：{input_file} 不是有效的JSON格式文件")
    except Exception as e:
        print(f"统计过程中发生异常：{e}")