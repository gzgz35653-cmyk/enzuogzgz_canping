#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试修复后的生产审核拍照功能
"""

import json
from pathlib import Path
from 生产审核拍照 import ProductionAuditor

def test_single_case():
    """测试单个案例"""
    # 创建审核器
    auditor = ProductionAuditor()
    
    # 测试用例数据
    requirement = "长方形夜灯12.5x17cm U形底座\n\n\n 定制内容:MUM==\nMUM中间名字：Amy== Zoe == May ===\n文本 We love you"
    
    product_images = [
        "https://i.etsystatic.com/45374674/r/il/0e5d65/6380644303/il_794xN.6380644303_krhp.jpg"
    ]
    
    draft_images = [
        "https://s3.cn-north-1.amazonaws.com.cn/s3.diyway.com/design/17b052f3b385efc1f613dfa29739e0ac.png"
    ]
    
    output_images = [
        "https://s3.cn-north-1.amazonaws.com.cn/s3.diyway.com/producePhoto/67e6123ce4b0a46f2deafdb2.jpeg"
    ]
    
    print("开始测试单个案例...")
    print(f"备注信息: {requirement}")
    print(f"产品图数量: {len(product_images)}")
    print(f"稿件图数量: {len(draft_images)}")
    print(f"出品图数量: {len(output_images)}")
    
    # 调用审核
    result = auditor.audit_production(
        requirement=requirement,
        product_images=product_images,
        draft_images=draft_images,
        output_images=output_images,
        use_base64=True
    )
    
    print("\n审核结果:")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    
    return result

def test_batch_cases():
    """测试批量案例"""
    # 加载测试数据
    test_file = Path(__file__).parent / "12623_input.json"
    
    if not test_file.exists():
        print(f"测试文件不存在: {test_file}")
        return
    
    with open(test_file, 'r', encoding='utf-8') as f:
        test_cases = json.load(f)
    
    print(f"加载了 {len(test_cases)} 个测试用例")
    
    # 只测试前3个案例
    test_cases = test_cases[:3]
    
    # 创建审核器
    auditor = ProductionAuditor()
    
    # 批量审核
    results = auditor.audit_batch(test_cases, output_file="test_results.json")
    
    print("\n批量测试完成")
    print(f"通过: {sum(1 for r in results if r['pass'])}")
    print(f"失败: {sum(1 for r in results if not r['pass'])}")

if __name__ == "__main__":
    print("=== 测试修复后的生产审核拍照功能 ===\n")
    
    # 测试单个案例
    test_single_case()
    
    print("\n" + "="*50 + "\n")
    
    # 测试批量案例
    test_batch_cases()