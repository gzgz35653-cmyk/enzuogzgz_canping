"""
生产审核拍照 - 出品图审核模块
通过对比产品图、出品图和稿件图，判断出品图是否正确呈现了稿件图的设计内容，并确认是否为同一款产品
"""
import json
import requests
import time
from typing import Dict, List, Any
from pathlib import Path
import urllib3
import base64
from io import BytesIO

# 不再需要导入水印模块
# from 水印 import batch_add_watermark

# 禁用SSL警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ==================== API配置 ====================
API_URL = "https://api.bltcy.ai/v1/chat/completions"
API_KEY = "sk-bFbE6BpDnJyx1SgYskJhppISbwRInnK3IyJKIkQICr7o8Bp5"
MODEL = "gpt-5.1"
MAX_COMPLETION_TOKENS = 1000
REQUEST_TIMEOUT = 120

# 加载提示词模板
script_dir = Path(__file__).resolve().parent
prompt_filename = 'prompt.txt'
# 首先尝试从数据样本目录加载
prompt_path = script_dir / '数据样本' / prompt_filename
if not prompt_path.exists():
    # 如果数据样本目录中没有，则从主目录加载
    prompt_path = script_dir / prompt_filename

with open(prompt_path, 'r', encoding='utf-8') as f:
    AUDIT_PROMPT_TEMPLATE = f.read()


class ProductionAuditor:
    """生产审核器：对出品图进行生产审核"""

    def __init__(self, api_url: str = API_URL, api_key: str = API_KEY, model: str = MODEL):
        self.api_url = api_url
        self.api_key = api_key
        self.model = model

    def _extract_first_json(self, text: str) -> Dict[str, Any]:
        """
        从文本中提取第一个有效的JSON对象
        处理API返回多个JSON或包含额外文本的情况
        """
        text = text.strip()
        depth = 0
        start_pos = -1

        for i, char in enumerate(text):
            if char == '{':
                if depth == 0:
                    start_pos = i
                depth += 1
            elif char == '}':
                depth -= 1
                if depth == 0 and start_pos != -1:
                    try:
                        json_str = text[start_pos:i+1]
                        return json.loads(json_str)
                    except json.JSONDecodeError:
                        pass

        return None

    def audit_production(self, requirement: str, product_images: List[str],
                        draft_images: List[str], output_images: List[str]) -> Dict[str, Any]:
        """
        审核出品图是否正确呈现了稿件图的设计内容，并确认是否为同一款产品

        Args:
            requirement: 备注信息
            product_images: 产品图URL列表（左上角有水印"产品图"）
            draft_images: 稿件图URL列表（左上角有水印"稿件图"）
            output_images: 出品图URL列表（左上角有水印"出品图"）

        Returns:
            审核结果 {"pass": bool, "reason": []}
        """
        if not product_images:
            return {"pass": False, "reason": ["没有产品图"]}

        if not draft_images:
            return {"pass": False, "reason": ["没有稿件图"]}

        if not output_images:
            return {"pass": False, "reason": ["没有出品图"]}

        # 构建图片顺序说明
        product_count = min(len(product_images), 10) if product_images else 0
        draft_count = min(len(draft_images), 10) if draft_images else 0
        output_count = min(len(output_images), 10) if output_images else 0

        image_order_info = "\n\n---\n\n## 图片顺序说明\n\n以下图片按顺序提供：\n"
        current_pos = 1

        if product_count > 0:
            if product_count == 1:
                image_order_info += f"- 第 {current_pos} 张：产品图（参考原型）\n"
            else:
                image_order_info += f"- 第 {current_pos}-{current_pos + product_count - 1} 张：产品图（参考原型，共 {product_count} 张）\n"
            current_pos += product_count

        if draft_count > 0:
            if draft_count == 1:
                image_order_info += f"- 第 {current_pos} 张：稿件图（设计稿）\n"
            else:
                image_order_info += f"- 第 {current_pos}-{current_pos + draft_count - 1} 张：稿件图（设计稿，共 {draft_count} 张）\n"
            current_pos += draft_count

        if output_count > 0:
            if output_count == 1:
                image_order_info += f"- 第 {current_pos} 张：出品图（生产最终产品）\n"
            else:
                image_order_info += f"- 第 {current_pos}-{current_pos + output_count - 1} 张：出品图（生产最终产品，共 {output_count} 张）\n"

        # 调试信息
        print(f"      调试信息：产品图数量={product_count}, 稿件图数量={draft_count}, 出品图数量={output_count}")

        # 构建完整的提示词
        full_prompt = AUDIT_PROMPT_TEMPLATE.replace("${requirement}", requirement or "") + image_order_info

        # 构建图片内容列表
        content = [
            {
                "type": "text",
                "text": full_prompt
            }
        ]

        # 添加产品图（不打水印，下载并转换为base64）
        # 限制最多2张产品图
        if product_images:
            for img_url in product_images[:2]:  # 只取前2张
                print(f"      添加产品图: {img_url}")
                try:
                    response = requests.get(img_url, timeout=30, verify=False)
                    if response.status_code == 200:
                        # 检查图片格式并设置正确的MIME类型
                        content_type = response.headers.get('content-type', 'image/jpeg')
                        if 'png' in content_type:
                            mime_type = 'image/png'
                        elif 'gif' in content_type:
                            mime_type = 'image/gif'
                        else:
                            mime_type = 'image/jpeg'
                        img_base64 = base64.b64encode(response.content).decode('utf-8')
                        content.append({
                            "type": "image_url",
                            "image_url": {"url": f"data:{mime_type};base64,{img_base64}"}
                        })
                    else:
                        print(f"      警告：无法下载产品图，状态码: {response.status_code}")
                except Exception as e:
                    print(f"      警告：下载产品图时出错: {str(e)}")

        # 添加稿件图（不打水印，下载并转换为base64）
        # 限制最多1张稿件图
        if draft_images:
            for img_url in draft_images[:1]:  # 只取前1张
                print(f"      添加稿件图: {img_url}")
                try:
                    response = requests.get(img_url, timeout=30, verify=False)
                    if response.status_code == 200:
                        # 检查图片格式并设置正确的MIME类型
                        content_type = response.headers.get('content-type', 'image/jpeg')
                        if 'png' in content_type:
                            mime_type = 'image/png'
                        elif 'gif' in content_type:
                            mime_type = 'image/gif'
                        else:
                            mime_type = 'image/jpeg'
                        img_base64 = base64.b64encode(response.content).decode('utf-8')
                        content.append({
                            "type": "image_url",
                            "image_url": {"url": f"data:{mime_type};base64,{img_base64}"}
                        })
                    else:
                        print(f"      警告：无法下载稿件图，状态码: {response.status_code}")
                except Exception as e:
                    print(f"      警告：下载稿件图时出错: {str(e)}")

        # 添加出品图（不打水印，下载并转换为base64）
        # 限制最多2张出品图
        if output_images:
            for img_url in output_images[:2]:  # 只取前2张
                print(f"      添加出品图: {img_url}")
                try:
                    response = requests.get(img_url, timeout=30, verify=False)
                    if response.status_code == 200:
                        # 检查图片格式并设置正确的MIME类型
                        content_type = response.headers.get('content-type', 'image/jpeg')
                        if 'png' in content_type:
                            mime_type = 'image/png'
                        elif 'gif' in content_type:
                            mime_type = 'image/gif'
                        else:
                            mime_type = 'image/jpeg'
                        img_base64 = base64.b64encode(response.content).decode('utf-8')
                        content.append({
                            "type": "image_url",
                            "image_url": {"url": f"data:{mime_type};base64,{img_base64}"}
                        })
                    else:
                        print(f"      警告：无法下载出品图，状态码: {response.status_code}")
                except Exception as e:
                    print(f"      警告：下载出品图时出错: {str(e)}")

        if len(content) == 1:  # 只有文字，没有图片
            return {"pass": False, "reason": ["没有可用的图片"]}

        try:
            # 构建请求
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "Prefer": "wait"
            }

            payload = {
                "model": self.model,
                "messages": [
                    {
                        "role": "user",
                        "content": content
                    }
                ],
                "max_completion_tokens": MAX_COMPLETION_TOKENS
            }

            # 调用API（有重试机制）
            max_retries = 3
            response = None
            for attempt in range(max_retries):
                try:
                    response = requests.post(
                        self.api_url,
                        headers=headers,
                        json=payload,
                        timeout=REQUEST_TIMEOUT,
                        verify=False
                    )
                    break  # 成功，退出重试循环
                except (requests.exceptions.Timeout, requests.exceptions.ConnectionError, requests.exceptions.RequestException) as e:
                    if attempt < max_retries - 1:
                        print(f"      API连接失败，{attempt + 1}秒后重试... (错误: {str(e)[:50]})")
                        time.sleep(attempt + 1)  # 递增延迟
                        continue  # 重试
                    else:
                        return {"pass": False, "reason": [f"API连接失败（重试{max_retries}次失败）: {str(e)[:80]}"]}

            if response is None:
                return {"pass": False, "reason": ["无法建立API连接"]}

            if response.status_code == 200:
                try:
                    result = response.json()
                except json.JSONDecodeError:
                    return {"pass": False, "reason": ["API响应不是JSON"]}

                # 提取响应内容
                if "choices" in result and len(result["choices"]) > 0:
                    message = result["choices"][0].get("message", {})
                    content = message.get("content", "")

                    # 解析JSON
                    if not content or not content.strip():
                        return {"pass": False, "reason": ["API返回空内容"]}

                    # 清理代码块标记
                    content_clean = content.strip()
                    if content_clean.startswith("```json"):
                        content_clean = content_clean.replace("```json", "", 1).strip()
                    elif content_clean.startswith("```"):
                        content_clean = content_clean.replace("```", "", 1).strip()

                    if content_clean.endswith("```"):
                        idx = content_clean.rfind("```")
                        if idx >= 0:
                            content_clean = content_clean[:idx].strip()

                    # 直接解析JSON
                    try:
                        audit_result = json.loads(content_clean)
                        return audit_result
                    except json.JSONDecodeError:
                        # 尝试提取第一个JSON对象
                        json_obj = self._extract_first_json(content_clean)
                        if json_obj is not None:
                            return json_obj
                        # 按行提取JSON
                        for line in content_clean.split('\n'):
                            if line.strip().startswith('{'):
                                try:
                                    return json.loads(line.strip())
                                except:
                                    pass
                        return {"pass": False, "reason": ["JSON解析失败"]}
            else:
                return {"pass": False, "reason": [f"API错误 HTTP{response.status_code}"]}

        except requests.exceptions.Timeout:
            return {"pass": False, "reason": ["API请求超时"]}
        except requests.exceptions.ConnectionError as e:
            return {"pass": False, "reason": [f"API连接错误: {str(e)[:80]}"]}
        except requests.exceptions.RequestException as e:
            return {"pass": False, "reason": [f"API请求失败: {str(e)[:80]}"]}
        except Exception as e:
            return {"pass": False, "reason": [f"审核失败: {str(e)[:100]}"]}

    def audit_batch(self, test_cases: List[Dict[str, Any]],
                   output_file: str = "audit_results.json") -> List[Dict[str, Any]]:
        """
        批量审核测试用例

        Args:
            test_cases: 测试用例列表
            output_file: 结果输出文件

        Returns:
            审核结果列表
        """
        results = []
        total = len(test_cases)

        print(f"\n🔍 开始审核 {total} 个用例...\n")

        for i, test_case in enumerate(test_cases, 1):
            # 使用produceCode作为case_id
            case_id = test_case.get("produceCode", f"case_{i}")

            requirement = test_case.get("备注", "")
            product_images = test_case.get("产品图", "").strip().split() if test_case.get("产品图") else []
            draft_images = test_case.get("稿件图", "").strip().split() if test_case.get("稿件图") else []
            output_images = test_case.get("出品图", "").strip().split() if test_case.get("出品图") else []

            # 调用审核
            print(f"  [{i}/{total}] {case_id} - 处理中...")
            audit_result = self.audit_production(requirement, product_images, draft_images, output_images)
            ai_pass = audit_result.get("pass", False)

            result = {
                "id": case_id,  # 使用produceCode作为ID
                "pass": ai_pass,
                "reason": audit_result.get("reason", [])
            }

            status_icon = "✅" if ai_pass else "❌"
            print(f"  [{i}/{total}] {case_id} - {status_icon} {'通过' if ai_pass else '不通过'}")

            results.append(result)

        # 统计结果
        pass_count = sum(1 for r in results if r["pass"])
        fail_count = total - pass_count
        pass_rate = (pass_count / total * 100) if total > 0 else 0

        print(f"\n{'='*80}")
        print(f"📊 审核统计")
        print(f"{'='*80}")
        print(f"总数: {total}")
        print(f"通过: {pass_count}")
        print(f"不通过: {fail_count}")
        print(f"通过率: {pass_rate:.1f}%")
        print(f"{'='*80}\n")

        # 保存结果
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)

        print(f"✅ 审核结果已保存到: {output_file}\n")

        return results


def load_test_cases(file_path: str) -> List[Dict[str, Any]]:
    """加载测试用例文件"""
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def main():
    """主函数"""
    import argparse

    # 获取当前脚本所在目录
    script_dir = Path(__file__).parent
    # 设置数据样本目录
    data_sample_dir = script_dir / '数据样本'
    
    # 确保数据样本目录存在
    data_sample_dir.mkdir(exist_ok=True)
    
    # 首先尝试从数据样本目录加载文件，如果不存在则从主目录加载
    default_input_name = '生产审核拍照_input.json'
    default_input = data_sample_dir / default_input_name
    if not default_input.exists():
        default_input = script_dir / default_input_name
        
    default_output_name = '生产审核拍照_results.json'
    default_output = data_sample_dir / default_output_name

    parser = argparse.ArgumentParser(description='生产审核拍照 - 出品图审核模块')
    parser.add_argument('-f', '--file', default=str(default_input),
                        help='测试用例文件路径')
    parser.add_argument('-o', '--output', default=str(default_output),
                        help='结果输出文件路径')

    args = parser.parse_args()

    print("=" * 60)
    print("🚀 生产审核拍照 - 出品图审核")
    print("=" * 60)
    print(f"\n加载测试用例: {args.file}")

    # 加载测试用例
    try:
        test_cases = load_test_cases(args.file)
        print(f"✅ 成功加载 {len(test_cases)} 个测试用例\n")
    except FileNotFoundError:
        print(f"❌ 文件不存在: {args.file}")
        return
    except json.JSONDecodeError:
        print(f"❌ 文件格式错误: {args.file}")
        return

    # 创建审核器
    auditor = ProductionAuditor(api_key=API_KEY)

    # 批量审核
    results = auditor.audit_batch(test_cases, output_file=args.output)

    return results


if __name__ == '__main__':
    main()