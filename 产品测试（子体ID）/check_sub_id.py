import json

# 读取数据文件
with open('extracted_data_5863条.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

print(f"总数据条数: {len(data)}")

# 统计子体ID
sub_id_counts = {}
for item in data:
    sub_id = item.get("子体ID")
    if sub_id in sub_id_counts:
        sub_id_counts[sub_id] += 1
    else:
        sub_id_counts[sub_id] = 1

print(f"不同子体ID的数量: {len(sub_id_counts)}")
print(f"子体ID为12895的数据条数: {sub_id_counts.get(12895, 0)}")

# 显示前20个子体ID及其数量
sorted_ids = sorted(sub_id_counts.items(), key=lambda x: x[1], reverse=True)
print("\n数量最多的前40个子体ID:")
for sub_id, count in sorted_ids[:80]:
    print(f"  子体ID {sub_id}: {count} 条")