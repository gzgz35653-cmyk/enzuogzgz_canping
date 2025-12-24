"""
批量测试 Gemini 模型（子体ID），找出最佳模型
支持测试多个 Gemini 模型配置，并生成对比报告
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
spec = importlib.util.spec_from_file_location("auditor_module", Path(__file__).parent / "生产审核拍照_new.py")
auditor_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(auditor_module)
ProductionAuditor = auditor_module.ProductionAuditor
load_test_cases = auditor_module.load_test_cases

# ==================== API密钥 ====================
API_KEY = "sk-ant-oat01-8NOyeJe1HnHBq5jK4RegnM6Yr_65O-rdYfnbcGjPTUeCfaV_CEkWLQS5heiEP-76ZAPELkSXgcDeNouEjvCf9XC7u_uinAA"

# ==================== Gemini 模型配置列表 ====================
GEMINI_MODELS = [
    {
        "name": "Gemini-3-Pro",
        "api_key": API_KEY,
        "base_url": "https://code.newcli.com/gemini",
        "model": "gemini-3-pro",
        "enabled": True  # 是否启用此模型测试
    },
    {
        "name": "Gemini-3-Pro-High",
        "api_key": API_KEY,
        "base_url": "https://code.newcli.com/gemini",
        "model": "gemini-3-pro-high",
        "enabled": True
    },
    {
        "name": "Gemini-3-Pro-Preview",
        "api_key": API_KEY,
        "base_url": "https://code.newcli.com/gemini",
        "model": "gemini-3-pro-preview",
        "enabled": True
    },
    {
        "name": "Gemini-2.5-Pro",
        "api_key": API_KEY,
        "base_url": "https://code.newcli.com/gemini",
        "model": "gemini-2.5-pro",
        "enabled": True
    },
    {
        "name": "Gemini-2.5-Flash",
        "api_key": API_KEY,
        "base_url": "https://code.newcli.com/gemini",
        "model": "gemini-2.5-flash",
        "enabled": True
    },
    {
        "name": "Gemini-2.5-Flash-Lite",
        "api_key": API_KEY,
        "base_url": "https://code.newcli.com/gemini",
        "model": "gemini-2.5-flash-lite",
        "enabled": True
    },
]

# ==================== 测试配置 ====================
# 注意：子体ID目录下的数据样本文件是按子体ID命名的（如101_input.json, 5234_input.json等）
TEST_CONFIG = {
    "test_cases": [
        {
            "name": "子体ID-12537",
            "input_file": "数据样本/12537_input.json",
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
    "output_dir": "模型测试结果_子体ID/Gemini",  # 测试结果保存目录（区分子体ID）
    "compare_report": True,  # 是否生成对比报告
}


def test_single_model(model_config: Dict, test_case_config: Dict, output_dir: Path, debug: bool = False) -> Dict[str, Any]:
    """
    测试单个模型
    
    Args:
        model_config: 模型配置
        test_case_config: 测试用例配置
        output_dir: 输出目录
        debug: 是否显示调试信息
    
    Returns:
        测试结果统计
    """
    model_name = model_config["name"]
    test_name = test_case_config["name"]
    input_file = test_case_config["input_file"]
    
    print(f"\n{'='*80}")
    print(f"🧪 测试模型: {model_name}")
    print(f"📁 测试类别: {test_name}")
    print(f"📄 输入文件: {input_file}")
    print(f"{'='*80}\n")
    
    # 检查输入文件是否存在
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
    
    # 加载测试用例（只读，不会修改输入文件）
    try:
        test_cases = load_test_cases(str(input_path))
        print(f"✅ 成功加载 {len(test_cases)} 个测试用例（只读模式）\n")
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
    
    # 动态加载类别特定的提示词（如果存在）
    if prompt_id:
        category_prompt_path = script_dir / '数据样本' / f"{prompt_id}_prompt.txt"
        if category_prompt_path.exists():
            try:
                # 动态更新审核器模块的提示词模板
                with open(category_prompt_path, 'r', encoding='utf-8') as f:
                    auditor_module.AUDIT_PROMPT_TEMPLATE = f.read()
                if debug:
                    print(f"✅ 已加载类别特定提示词: {category_prompt_path}")
            except Exception as e:
                if debug:
                    print(f"⚠️  加载类别提示词失败，使用默认提示词: {e}")
    
    # 创建审核器
    auditor = ProductionAuditor(
        base_url=model_config["base_url"],
        api_key=model_config["api_key"],
        model=model_config["model"]
    )
    
    # 生成输出文件名（添加时间戳，格式：YYYYMMDD_HHMMSS）
    # 确保输出文件与输入文件不同（安全保护）
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    safe_model_name = model_name.replace(" ", "_").replace("-", "_")
    safe_test_name = test_name.replace(" ", "_")
    output_file = output_dir / f"{safe_test_name}_{safe_model_name}_{timestamp}_results.json"
    
    # 确保输出文件与输入文件不同（安全保护）
    if str(output_file.resolve()) == str(input_path.resolve()):
        output_file = output_dir / f"{safe_test_name}_{safe_model_name}_{timestamp}_results_backup.json"
        print(f"⚠️  警告：输出文件路径与输入文件相同，已自动重命名为: {output_file.name}\n")
    
    # 从文件名提取子体ID
    file_name = Path(input_file).stem
    sub_id = ""
    if file_name.endswith('_input'):
        sub_id = file_name.replace('_input', '')
    elif file_name.isdigit():
        sub_id = file_name
    
    # 记录开始时间
    start_time = time.time()
    
    # 执行审核
    try:
        # 注意：input_file 参数仅用于读取人工审核结果，不会修改输入文件
        # 所有结果都保存到独立的 output_file 中
        # 执行审核（批量测试时关闭详细调试信息，避免输出过多）
        results = auditor.audit_batch(
            test_cases=test_cases,
            output_file=str(output_file),  # 结果保存到这里（独立文件）
            input_file=str(input_path),     # 仅用于读取，不会修改
            sub_id=sub_id,
            debug=False  # 批量测试时不显示详细调试信息
        )
        
        # 记录结束时间
        end_time = time.time()
        elapsed_time = end_time - start_time
        
        # 统计结果
        total = len(results)
        pass_count = sum(1 for r in results if r.get("pass", False))
        fail_count = total - pass_count
        pass_rate = (pass_count / total * 100) if total > 0 else 0
        
        # 加载人工审核结果进行准确率计算
        manual_results = auditor.load_manual_audit_results(str(input_path), sub_id)
        comparison_results = auditor.compare_results(results, manual_results)
        
        # 计算准确率（AI结果与人工结果一致的比例）
        consistent_count = sum(1 for r in comparison_results if r.get("consistent", False))
        accuracy = (consistent_count / total * 100) if total > 0 else 0
        
        stats = {
            "total": total,
            "pass_count": pass_count,
            "fail_count": fail_count,
            "pass_rate": round(pass_rate, 2),
            "accuracy": round(accuracy, 2),  # AI准确率（与人工结果对比）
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
    """
    生成模型对比报告
    
    Args:
        all_results: 所有测试结果
        output_dir: 输出目录
    """
    report_file = output_dir / f"Gemini模型对比报告_子体ID_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    report_txt = output_dir / f"Gemini模型对比报告_子体ID_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    
    # 按测试类别分组
    by_test_case = {}
    for result in all_results:
        test_case = result["test_case"]
        if test_case not in by_test_case:
            by_test_case[test_case] = []
        by_test_case[test_case].append(result)
    
    # 生成JSON报告
    report_data = {
        "test_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "model_type": "Gemini",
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
    
    # 生成文本报告
    with open(report_txt, 'w', encoding='utf-8') as f:
        f.write("=" * 80 + "\n")
        f.write("📊 Gemini 模型对比测试报告（子体ID）\n")
        f.write("=" * 80 + "\n")
        f.write(f"测试时间: {report_data['test_time']}\n")
        f.write(f"测试类型: 子体ID\n")
        f.write(f"总测试数: {report_data['summary']['total_tests']}\n")
        f.write(f"成功: {report_data['summary']['successful_tests']}\n")
        f.write(f"失败: {report_data['summary']['failed_tests']}\n")
        f.write("\n" + "=" * 80 + "\n\n")
        
        # 按测试类别显示结果
        for test_case, results in by_test_case.items():
            f.write(f"\n📁 测试类别: {test_case}\n")
            f.write("-" * 80 + "\n")
            
            # 只显示成功的测试
            successful_results = [r for r in results if r["status"] == "success"]
            if not successful_results:
                f.write("❌ 没有成功的测试\n\n")
                continue
            
            # 按准确率排序
            successful_results.sort(key=lambda x: x["stats"].get("accuracy", 0), reverse=True)
            
            f.write(f"{'模型名称':<30} {'通过率':<10} {'AI准确率':<12} {'耗时(秒)':<12} {'平均耗时':<12}\n")
            f.write("-" * 80 + "\n")
            
            for result in successful_results:
                stats = result["stats"]
                model_name = result["model"]
                f.write(f"{model_name:<30} "
                       f"{stats.get('pass_rate', 0):>6.2f}%  "
                       f"{stats.get('accuracy', 0):>8.2f}%  "
                       f"{stats.get('elapsed_time', 0):>10.2f}  "
                       f"{stats.get('avg_time_per_case', 0):>10.2f}\n")
            
            # 找出最佳模型
            if successful_results:
                best_model = successful_results[0]
                f.write(f"\n🏆 最佳模型: {best_model['model']} (准确率: {best_model['stats'].get('accuracy', 0):.2f}%)\n")
            
            f.write("\n")
        
        # 总体最佳模型
        all_successful = [r for r in all_results if r["status"] == "success"]
        if all_successful:
            # 按准确率排序
            all_successful.sort(key=lambda x: x["stats"].get("accuracy", 0), reverse=True)
            
            f.write("\n" + "=" * 80 + "\n")
            f.write("🏆 总体最佳模型排名（按AI准确率）\n")
            f.write("=" * 80 + "\n")
            f.write(f"{'排名':<6} {'模型名称':<30} {'平均准确率':<15} {'平均通过率':<15}\n")
            f.write("-" * 80 + "\n")
            
            # 按模型分组计算平均准确率
            model_stats = {}
            for result in all_successful:
                model = result["model"]
                if model not in model_stats:
                    model_stats[model] = {"accuracies": [], "pass_rates": []}
                model_stats[model]["accuracies"].append(result["stats"].get("accuracy", 0))
                model_stats[model]["pass_rates"].append(result["stats"].get("pass_rate", 0))
            
            # 计算平均值并排序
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
                       f"{model_info['model']:<30} "
                       f"{model_info['avg_accuracy']:>12.2f}%  "
                       f"{model_info['avg_pass_rate']:>12.2f}%\n")
    
    print(f"\n📊 对比报告已生成:")
    print(f"   JSON: {report_file}")
    print(f"   文本: {report_txt}\n")


def main():
    """主函数"""
    print("=" * 80)
    print("🚀 Gemini 模型批量测试工具（子体ID）")
    print("=" * 80)
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    # 创建输出目录
    script_dir = Path(__file__).parent
    output_dir = script_dir / TEST_CONFIG["output_dir"]
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 筛选启用的模型和测试用例
    enabled_models = [m for m in GEMINI_MODELS if m.get("enabled", True)]
    enabled_test_cases = [t for t in TEST_CONFIG["test_cases"] if t.get("enabled", True)]
    
    print(f"📋 测试配置:")
    print(f"   模型数量: {len(enabled_models)}")
    for model in enabled_models:
        print(f"     - {model['name']} ({model['model']})")
    print(f"   测试类别数量: {len(enabled_test_cases)}")
    for test_case in enabled_test_cases:
        print(f"     - {test_case['name']} ({test_case['input_file']})")
    print(f"   总测试数: {len(enabled_models) * len(enabled_test_cases)}\n")
    
    # 确认是否继续
    if len(enabled_models) == 0:
        print("❌ 没有启用的模型，请至少启用一个模型")
        return
    
    if len(enabled_test_cases) == 0:
        print("❌ 没有启用的测试类别，请至少启用一个测试类别")
        return
    
    # 执行测试
    all_results = []
    total_tests = len(enabled_models) * len(enabled_test_cases)
    current_test = 0
    
    for model_config in enabled_models:
        for test_case_config in enabled_test_cases:
            current_test += 1
            print(f"\n[{current_test}/{total_tests}] 开始测试...")
            
            result = test_single_model(model_config, test_case_config, output_dir, debug=False)
            all_results.append(result)
            
            # 测试间隔，避免API限流
            if current_test < total_tests:
                print("⏳ 等待5秒后继续下一个测试...")
                time.sleep(5)
    
    # 生成对比报告
    if TEST_CONFIG["compare_report"]:
        generate_comparison_report(all_results, output_dir)
    
    print("\n" + "=" * 80)
    print("✅ 所有测试完成！")
    print("=" * 80)


if __name__ == "__main__":
    main()

