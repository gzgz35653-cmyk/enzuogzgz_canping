"""
批量测试 Claude 模型（子体ID），找出最佳模型
支持测试多个 Claude 模型配置，并生成对比报告
"""
import json
import time
from pathlib import Path
from typing import Dict, List, Any
from datetime import datetime
import sys
import importlib.util

# 导入审核器
sys.path.insert(0, str(Path(__file__).parent))
# 动态导入，因为文件名包含空格
script_dir = Path(__file__).parent
auditor_file_names = [
    "生产审核拍照_new.py",
    "生产审核拍照.py",
    "生产审核拍照(备份).py"
]

auditor_file_path = None
for file_name in auditor_file_names:
    potential_path = script_dir / file_name
    if potential_path.exists():
        auditor_file_path = potential_path
        break

if auditor_file_path is None:
    raise FileNotFoundError(
        f"找不到审核器文件！\n"
        f"已尝试查找以下文件：\n"
        f"  - {script_dir / auditor_file_names[0]}\n"
        f"  - {script_dir / auditor_file_names[1]}\n"
        f"  - {script_dir / auditor_file_names[2]}\n"
        f"请确保审核器文件存在于脚本目录中。"
    )

spec = importlib.util.spec_from_file_location("auditor_module", auditor_file_path)
auditor_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(auditor_module)
ProductionAuditor = auditor_module.ProductionAuditor
load_test_cases = auditor_module.load_test_cases

# ==================== API密钥 ====================
API_KEY = "sk-ant-oat01-8NOyeJe1HnHBq5jK4RegnM6Yr_65O-rdYfnbcGjPTUeCfaV_CEkWLQS5heiEP-76ZAPELkSXgcDeNouEjvCf9XC7u_uinAA"

# ==================== Claude 模型配置列表 ====================
CLAUDE_MODELS = [
    {
        "name": "Claude-Opus-4.5-20251101",
        "api_key": API_KEY,
        "base_url": "https://code.newcli.com/claude",
        "model": "claude-opus-4-5-20251101",
        "enabled": True
    },
    {
        "name": "Claude-Opus-4.5",
        "api_key": API_KEY,
        "base_url": "https://code.newcli.com/claude",
        "model": "claude-opus-4-5",
        "enabled": True
    },
    {
        "name": "Claude-Sonnet-4.5-20250929",
        "api_key": API_KEY,
        "base_url": "https://code.newcli.com/claude",
        "model": "claude-sonnet-4-5-20250929",
        "enabled": True
    },
    {
        "name": "Claude-Sonnet-4.5",
        "api_key": API_KEY,
        "base_url": "https://code.newcli.com/claude",
        "model": "claude-sonnet-4-5",
        "enabled": True
    },
    {
        "name": "Claude-Haiku-4.5-20251001",
        "api_key": API_KEY,
        "base_url": "https://code.newcli.com/claude",
        "model": "claude-haiku-4-5-20251001",
        "enabled": True
    },
    {
        "name": "Claude-Opus-4.1-20250805",
        "api_key": API_KEY,
        "base_url": "https://code.newcli.com/claude",
        "model": "claude-opus-4-1-20250805",
        "enabled": False
    },
    {
        "name": "Claude-3.5-Haiku-20241022",
        "api_key": API_KEY,
        "base_url": "https://code.newcli.com/claude",
        "model": "claude-3-5-haiku-20241022",
        "enabled": False
    },
    {
        "name": "Claude-3.7-Sonnet-20250219",
        "api_key": API_KEY,
        "base_url": "https://code.newcli.com/claude",
        "model": "claude-3-7-sonnet-20250219",
        "enabled": False
    },
    {
        "name": "Claude-Sonnet-4-20250514",
        "api_key": API_KEY,
        "base_url": "https://code.newcli.com/claude",
        "model": "claude-sonnet-4-20250514",
        "enabled": False
    },
    {
        "name": "Claude-Opus-4-20250514",
        "api_key": API_KEY,
        "base_url": "https://code.newcli.com/claude",
        "model": "claude-opus-4-20250514",
        "enabled": False
    },
]

# ==================== 测试配置 ====================
TEST_CONFIG = {
    "test_cases": [
        {
            "name": "子体ID-101",
            "input_file": "数据样本/101_input.json",
            "enabled": True
        },
        {
            "name": "子体ID-5234",
            "input_file": "数据样本/5234_input.json",
            "enabled": False
        },
        {
            "name": "子体ID-12623",
            "input_file": "数据样本/12623_input.json",
            "enabled": False
        },
        {
            "name": "子体ID-8307",
            "input_file": "数据样本/8307_input.json",
            "enabled": False
        },
    ],
    "output_dir": "模型测试结果_子体ID/Claude",
    "compare_report": True,
}


def test_single_model(model_config: Dict, test_case_config: Dict, output_dir: Path, debug: bool = False) -> Dict[str, Any]:
    """测试单个模型"""
    model_name = model_config["name"]
    test_name = test_case_config["name"]
    input_file = test_case_config["input_file"]
    
    print(f"\n{'='*80}")
    print(f"🧪 测试模型: {model_name}")
    print(f"📁 测试类别: {test_name}")
    print(f"📄 输入文件: {input_file}")
    print(f"{'='*80}\n")
    
    script_dir = Path(__file__).parent
    input_path = script_dir / input_file
    if not input_path.exists():
        print(f"❌ 输入文件不存在: {input_path}")
        return {
            "model": model_name,
            "test_case": test_name,
            "status": "failed",
            "error": f"输入文件不存在: {input_file}",
            "stats": {}
        }
    
    try:
        test_cases = load_test_cases(str(input_path))
        print(f"✅ 成功加载 {len(test_cases)} 个测试用例\n")
    except Exception as e:
        print(f"❌ 加载测试用例失败: {e}")
        return {
            "model": model_name,
            "test_case": test_name,
            "status": "failed",
            "error": str(e),
            "stats": {}
        }
    
    # 尝试动态加载对应类别的提示词（如果存在）
    file_name = Path(input_file).stem
    prompt_id = ""
    if file_name.endswith('_input'):
        prompt_id = file_name.replace('_input', '')
    elif file_name.isdigit():
        prompt_id = file_name
    
    if prompt_id:
        category_prompt_path = script_dir / '数据样本' / f"{prompt_id}_prompt.txt"
        if category_prompt_path.exists():
            try:
                with open(category_prompt_path, 'r', encoding='utf-8') as f:
                    auditor_module.AUDIT_PROMPT_TEMPLATE = f.read()
                if debug:
                    print(f"✅ 已加载类别特定提示词: {category_prompt_path}")
            except Exception as e:
                if debug:
                    print(f"⚠️  加载类别提示词失败，使用默认提示词: {e}")
    
    auditor = ProductionAuditor(
        base_url=model_config["base_url"],
        api_key=model_config["api_key"],
        model=model_config["model"]
    )
    
    # 生成输出文件名（添加时间戳，格式：YYYYMMDD_HHMMSS）
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    safe_model_name = model_name.replace(" ", "_").replace("-", "_")
    safe_test_name = test_name.replace(" ", "_")
    output_file = output_dir / f"{safe_test_name}_{safe_model_name}_{timestamp}_results.json"
    
    file_name = Path(input_file).stem
    sub_id = ""
    if file_name.endswith('_input'):
        sub_id = file_name.replace('_input', '')
    elif file_name.isdigit():
        sub_id = file_name
    
    start_time = time.time()
    
    try:
        results = auditor.audit_batch(
            test_cases=test_cases,
            output_file=str(output_file),
            input_file=str(input_path),
            sub_id=sub_id,
            debug=False
        )
        
        end_time = time.time()
        elapsed_time = end_time - start_time
        
        total = len(results)
        pass_count = sum(1 for r in results if r.get("pass", False))
        fail_count = total - pass_count
        pass_rate = (pass_count / total * 100) if total > 0 else 0
        
        manual_results = auditor.load_manual_audit_results(str(input_path), sub_id)
        comparison_results = auditor.compare_results(results, manual_results)
        
        consistent_count = sum(1 for r in comparison_results if r.get("consistent", False))
        accuracy = (consistent_count / total * 100) if total > 0 else 0
        
        stats = {
            "total": total,
            "pass_count": pass_count,
            "fail_count": fail_count,
            "pass_rate": round(pass_rate, 2),
            "accuracy": round(accuracy, 2),
            "consistent_count": consistent_count,
            "elapsed_time": round(elapsed_time, 2),
            "avg_time_per_case": round(elapsed_time / total, 2) if total > 0 else 0
        }
        
        print(f"\n✅ 测试完成！")
        print(f"   通过率: {pass_rate:.2f}%")
        print(f"   AI准确率: {accuracy:.2f}%")
        print(f"   耗时: {elapsed_time:.2f}秒")
        print(f"   结果已保存: {output_file}\n")
        
        return {
            "model": model_name,
            "test_case": test_name,
            "status": "success",
            "output_file": str(output_file),
            "stats": stats
        }
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return {
            "model": model_name,
            "test_case": test_name,
            "status": "failed",
            "error": str(e),
            "stats": {}
        }


def generate_comparison_report(all_results: List[Dict], output_dir: Path):
    """生成模型对比报告"""
    report_file = output_dir / f"Claude模型对比报告_子体ID_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    report_txt = output_dir / f"Claude模型对比报告_子体ID_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    
    by_test_case = {}
    for result in all_results:
        test_case = result["test_case"]
        if test_case not in by_test_case:
            by_test_case[test_case] = []
        by_test_case[test_case].append(result)
    
    report_data = {
        "test_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "model_type": "Claude",
        "test_type": "子体ID",
        "summary": {
            "total_tests": len(all_results),
            "successful_tests": sum(1 for r in all_results if r["status"] == "success"),
            "failed_tests": sum(1 for r in all_results if r["status"] == "failed")
        },
        "results_by_test_case": by_test_case,
        "all_results": all_results
    }
    
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report_data, f, ensure_ascii=False, indent=2)
    
    with open(report_txt, 'w', encoding='utf-8') as f:
        f.write("=" * 80 + "\n")
        f.write("📊 Claude 模型对比测试报告（子体ID）\n")
        f.write("=" * 80 + "\n")
        f.write(f"测试时间: {report_data['test_time']}\n")
        f.write(f"测试类型: 子体ID\n")
        f.write(f"总测试数: {report_data['summary']['total_tests']}\n")
        f.write(f"成功: {report_data['summary']['successful_tests']}\n")
        f.write(f"失败: {report_data['summary']['failed_tests']}\n")
        f.write("\n" + "=" * 80 + "\n\n")
        
        for test_case, results in by_test_case.items():
            f.write(f"\n📁 测试类别: {test_case}\n")
            f.write("-" * 80 + "\n")
            
            successful_results = [r for r in results if r["status"] == "success"]
            if not successful_results:
                f.write("❌ 没有成功的测试\n\n")
                continue
            
            successful_results.sort(key=lambda x: x["stats"].get("accuracy", 0), reverse=True)
            
            f.write(f"{'模型名称':<35} {'通过率':<10} {'AI准确率':<12} {'耗时(秒)':<12} {'平均耗时':<12}\n")
            f.write("-" * 80 + "\n")
            
            for result in successful_results:
                stats = result["stats"]
                model_name = result["model"]
                f.write(f"{model_name:<35} "
                       f"{stats.get('pass_rate', 0):>6.2f}%  "
                       f"{stats.get('accuracy', 0):>8.2f}%  "
                       f"{stats.get('elapsed_time', 0):>10.2f}  "
                       f"{stats.get('avg_time_per_case', 0):>10.2f}\n")
            
            if successful_results:
                best_model = successful_results[0]
                f.write(f"\n🏆 最佳模型: {best_model['model']} (准确率: {best_model['stats'].get('accuracy', 0):.2f}%)\n")
            
            f.write("\n")
        
        all_successful = [r for r in all_results if r["status"] == "success"]
        if all_successful:
            all_successful.sort(key=lambda x: x["stats"].get("accuracy", 0), reverse=True)
            
            f.write("\n" + "=" * 80 + "\n")
            f.write("🏆 总体最佳模型排名（按AI准确率）\n")
            f.write("=" * 80 + "\n")
            f.write(f"{'排名':<6} {'模型名称':<35} {'平均准确率':<15} {'平均通过率':<15}\n")
            f.write("-" * 80 + "\n")
            
            model_stats = {}
            for result in all_successful:
                model = result["model"]
                if model not in model_stats:
                    model_stats[model] = {"accuracies": [], "pass_rates": []}
                model_stats[model]["accuracies"].append(result["stats"].get("accuracy", 0))
                model_stats[model]["pass_rates"].append(result["stats"].get("pass_rate", 0))
            
            model_avg = []
            for model, stats in model_stats.items():
                avg_accuracy = sum(stats["accuracies"]) / len(stats["accuracies"])
                avg_pass_rate = sum(stats["pass_rates"]) / len(stats["pass_rates"])
                model_avg.append({
                    "model": model,
                    "avg_accuracy": avg_accuracy,
                    "avg_pass_rate": avg_pass_rate
                })
            
            model_avg.sort(key=lambda x: x["avg_accuracy"], reverse=True)
            
            for rank, model_info in enumerate(model_avg, 1):
                f.write(f"{rank:<6} "
                       f"{model_info['model']:<35} "
                       f"{model_info['avg_accuracy']:>12.2f}%  "
                       f"{model_info['avg_pass_rate']:>12.2f}%\n")
    
    print(f"\n📊 对比报告已生成:")
    print(f"   JSON: {report_file}")
    print(f"   文本: {report_txt}\n")


def check_prerequisites():
    """检查运行前准备条件"""
    script_dir = Path(__file__).parent
    enabled_test_cases = [t for t in TEST_CONFIG["test_cases"] if t.get("enabled", True)]
    
    missing_files = []
    for test_case in enabled_test_cases:
        input_file = test_case["input_file"]
        input_path = script_dir / input_file
        if not input_path.exists():
            missing_files.append({
                "test_case": test_case["name"],
                "file": input_file,
                "path": str(input_path)
            })
    
    return len(missing_files) == 0, missing_files


def main():
    """主函数"""
    print("=" * 80)
    print("🚀 Claude 模型批量测试工具（子体ID）")
    print("=" * 80)
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    script_dir = Path(__file__).parent
    output_dir = script_dir / TEST_CONFIG["output_dir"]
    output_dir.mkdir(parents=True, exist_ok=True)
    
    enabled_models = [m for m in CLAUDE_MODELS if m.get("enabled", True)]
    enabled_test_cases = [t for t in TEST_CONFIG["test_cases"] if t.get("enabled", True)]
    
    print(f"📋 测试配置:")
    print(f"   模型数量: {len(enabled_models)}")
    for model in enabled_models:
        print(f"     - {model['name']} ({model['model']})")
    print(f"   测试类别数量: {len(enabled_test_cases)}")
    for test_case in enabled_test_cases:
        print(f"     - {test_case['name']} ({test_case['input_file']})")
    print(f"   总测试数: {len(enabled_models) * len(enabled_test_cases)}\n")
    
    if len(enabled_models) == 0:
        print("❌ 没有启用的模型，请至少启用一个模型")
        print("\n💡 提示: 编辑脚本中的 CLAUDE_MODELS，将模型的 enabled 设置为 True")
        return
    
    if len(enabled_test_cases) == 0:
        print("❌ 没有启用的测试类别，请至少启用一个测试类别")
        print("\n💡 提示: 编辑脚本中的 TEST_CONFIG，将测试类别的 enabled 设置为 True")
        return
    
    # 检查前置条件
    print("🔍 检查前置条件...")
    is_ready, missing_files = check_prerequisites()
    
    if not is_ready:
        print("\n❌ 缺少必要的测试数据文件！")
        print("\n缺少的文件:")
        for missing in missing_files:
            print(f"   - {missing['test_case']}: {missing['file']}")
            print(f"     路径: {missing['path']}")
        
        print("\n" + "=" * 80)
        print("📝 请先完成以下步骤:")
        print("=" * 80)
        print("\n步骤1: 抽取原始数据")
        print("   python 数据抽取脚本.py <子体ID> <记录数>")
        print("   例如: python 数据抽取脚本.py 101 100")
        
        print("\n步骤2: 筛选测试样本（如果需要）")
        print("   python 数据二次抽取脚本.py")
        print("   交互输入: 1 (按子体ID), <子体ID>, 50")
        
        print("\n步骤3: 配置并运行批量测试")
        print("   1. 编辑批量测试脚本，确保类别已启用")
        print("   2. 运行: python 批量测试_Claude模型.py")
        print("\n" + "=" * 80)
        return
    
    print("✅ 所有测试数据文件已准备就绪！\n")
    
    all_results = []
    total_tests = len(enabled_models) * len(enabled_test_cases)
    current_test = 0
    
    for model_config in enabled_models:
        for test_case_config in enabled_test_cases:
            current_test += 1
            print(f"\n[{current_test}/{total_tests}] 开始测试...")
            
            result = test_single_model(model_config, test_case_config, output_dir, debug=False)
            all_results.append(result)
            
            if current_test < total_tests:
                print("⏳ 等待5秒后继续下一个测试...")
                time.sleep(5)
    
    if TEST_CONFIG["compare_report"]:
        generate_comparison_report(all_results, output_dir)
    
    print("\n" + "=" * 80)
    print("✅ 所有测试完成！")
    print("=" * 80)


if __name__ == "__main__":
    main()

