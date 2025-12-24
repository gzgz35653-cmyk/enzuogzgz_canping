import json

# 读取数据文件
with open('./categoryParentId_data.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

print(f"总数据条数: {len(data)}")

# 统计子体ID
sub_id_counts = {}
for item in data:
    sub_id = item.get("母体ID")
    if sub_id in sub_id_counts:
        sub_id_counts[sub_id] += 1
    else:
        sub_id_counts[sub_id] = 1

print(f"不同母体ID的数量: {len(sub_id_counts)}")

# 显示前20个子体ID及其数量
sorted_ids = sorted(sub_id_counts.items(), key=lambda x: x[1], reverse=True)

for sub_id, count in sorted_ids[:80]:
    print(f"  母体ID {sub_id}: {count} 条")