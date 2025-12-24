import json
import requests
import time
from typing import Dict, List, Any
from pathlib import Path
import urllib3
import base64
from io import BytesIO

# 禁用SSL警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


def url_to_base64(image_url: str, debug: bool = False) -> str:
    """
    将图片URL转换为Base64编码

    Args:
        image_url: 图片URL
        debug: 是否显示调试信息

    Returns:
        Base64编码的图片数据 URI
    """
    try:
        if debug:
            print(f"\n正在下载图片: {image_url}")
        response = requests.get(image_url, timeout=30)
        response.raise_for_status()

        # 从 URL 扩展名推断 MIME 类型
        url_path = Path(image_url)
        ext = url_path.suffix.lower()  # 如: .png, .jpg

        # MIME类型映射
        mime_map = {
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.gif': 'image/gif',
            '.webp': 'image/webp',
            '.bmp': 'image/bmp'
        }

        # 优先使用扩展名推断，其次使用响应头
        content_type = mime_map.get(ext)
        if not content_type:
            # 尝试从响应头获取
            content_type = response.headers.get('Content-Type', 'image/png')
            # 如果是 application/octet-stream，默认使用 image/png
            if 'octet-stream' in content_type:
                content_type = 'image/png'

        # 转换为Base64
        image_base64 = base64.b64encode(response.content).decode('utf-8')
        data_uri = f"data:{content_type};base64,{image_base64}"

        if debug:
            print(f"✅ 图片下载成功，大小: {len(response.content)} 字节")
            print(f"✅ MIME类型: {content_type}")
            print(f"✅ Base64编码完成，长度: {len(data_uri)} 字符\n")

        # 添加小延迟以降低并发压力
        time.sleep(0.1)

        return data_uri
    except Exception as e:
        if debug:
            print(f"\n❌ 图片转换失败: {str(e)}")
        return None


# ==================== API配置 ====================
API_KEY = "sk-ant-oat01-8NOyeJe1HnHBq5jK4RegnM6Yr_65O-rdYfnbcGjPTUeCfaV_CEkWLQS5heiEP-76ZAPELkSXgcDeNouEjvCf9XC7u_uinAA"
BASE_URL = "https://code.newcli.com/gemini"
MODEL = "gemini-3-pro-preview"  # ✅ 修复：使用正确的模型名称
REASONING_EFFORT = "high"  # 可选: high, medium, low, minimal（Gemini API可能不支持，已注释）
MAX_COMPLETION_TOKENS = 2000  # 增加token限制
REQUEST_TIMEOUT = 120
MAX_CONCURRENT_IMAGES = 1  # 限制同时下载的图片数量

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

    def __init__(self, base_url: str = None, api_key: str = API_KEY, model: str = MODEL):
        self.base_url = BASE_URL if base_url is None else base_url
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
                        json_str = text[start_pos:i + 1]
                        return json.loads(json_str)
                    except json.JSONDecodeError:
                        pass

        return None

    def audit_production(self, requirement: str, product_images: List[str],
                         draft_images: List[str], output_images: List[str], use_base64: bool = True,
                         debug: bool = False) -> Dict[str, Any]:
        """
        审核出品图是否正确呈现了稿件图的设计内容，并确认是否为同一款产品

        Args:
            requirement: 备注信息
            product_images: 产品图URL列表（左上角有水印"产品图"）
            draft_images: 稿件图URL列表（左上角有水印"稿件图"）
            output_images: 出品图URL列表（左上角有水印"出品图"）
            use_base64: 是否使用Base64编码
            debug: 是否显示调试信息

        Returns:
            审核结果 {"pass": bool, "reason": []}
        """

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
        if debug:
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

        # 添加产品图（支持Base64编码）
        # 限制最多2张产品图
        if product_images:
            for img_url in product_images[:2]:  # 只取前2张
                if debug:
                    print(f"      添加产品图: {img_url}")
                # 如果需要，将URL转换为Base64
                if use_base64:
                    image_data = url_to_base64(img_url, debug)
                    if not image_data:
                        if debug:
                            print("❌ 产品图Base64转换失败，跳过该图片")
                        continue
                else:
                    image_data = img_url

                content.append({
                    "type": "image_url",
                    "image_url": {
                        "url": image_data
                    }
                })

        # 添加稿件图（支持Base64编码）
        # 限制最多1张稿件图
        if draft_images:
            for img_url in draft_images[:1]:  # 只取前1张
                if debug:
                    print(f"      添加稿件图: {img_url}")
                # 如果需要，将URL转换为Base64
                if use_base64:
                    image_data = url_to_base64(img_url, debug)
                    if not image_data:
                        if debug:
                            print("❌ 稿件图Base64转换失败，跳过该图片")
                        continue
                else:
                    image_data = img_url

                content.append({
                    "type": "image_url",
                    "image_url": {
                        "url": image_data
                    }
                })

        # 添加出品图（支持Base64编码）
        # 限制最多2张出品图
        if output_images:
            for img_url in output_images[:2]:  # 只取前2张
                if debug:
                    print(f"      添加出品图: {img_url}")
                # 如果需要，将URL转换为Base64
                if use_base64:
                    image_data = url_to_base64(img_url, debug)
                    if not image_data:
                        if debug:
                            print("❌ 出品图Base64转换失败，跳过该图片")
                        continue
                else:
                    image_data = img_url

                content.append({
                    "type": "image_url",
                    "image_url": {
                        "url": image_data
                    }
                })

        if len(content) == 1:  # 只有文字，没有图片
            return {"pass": False, "reason": ["没有可用的图片"]}

        try:
            # 构建请求
            # ✅ 修复：Gemini API 使用 OpenAI 兼容格式，端点为 /v1/chat/completions
            url = f"{self.base_url}/v1/chat/completions"
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}"
            }

            payload = {
                "model": self.model,
                "messages": [
                    {
                        "role": "user",
                        "content": content
                    }
                ],
                "max_tokens": MAX_COMPLETION_TOKENS,
                "temperature": 0.7,
                "stream": False  # 不使用流式响应
            }

            # ✅ 修复：Gemini API 可能不支持 reasoning_effort 参数，已注释
            # 如果API支持，可以取消注释
            # payload["reasoning_effort"] = REASONING_EFFORT

            # 调用API（有重试机制和速率限制处理）
            max_retries = 5  # 增加重试次数
            retry_delay = 1  # 初始重试延迟

            response = None
            for attempt in range(max_retries):
                try:
                    if debug:
                        print(f"      发送API请求... (尝试 {attempt + 1}/{max_retries})")
                    response = requests.post(
                        url,
                        headers=headers,
                        json=payload,
                        timeout=REQUEST_TIMEOUT,
                        verify=False
                    )

                    # 如果是429错误，增加延迟并重试
                    if response.status_code == 429:
                        delay = retry_delay * (2 ** attempt)  # 指数退避
                        if debug:
                            print(f"      API速率限制，等待 {delay} 秒后重试... (尝试 {attempt + 1}/{max_retries})")
                        time.sleep(delay)
                        continue

                    break  # 成功或非429错误，退出重试循环
                except (requests.exceptions.Timeout, requests.exceptions.ConnectionError,
                        requests.exceptions.RequestException) as e:
                    if attempt < max_retries - 1:
                        delay = retry_delay * (2 ** attempt)  # 指数退避
                        if debug:
                            print(
                                f"      API连接失败，{delay}秒后重试... (尝试 {attempt + 1}/{max_retries}, 错误: {str(e)[:50]})")
                        time.sleep(delay)
                        continue  # 重试
                    else:
                        return {"pass": False, "reason": [f"API连接失败（重试{max_retries}次失败）: {str(e)[:80]}"]}

            if response is None:
                return {"pass": False, "reason": ["无法建立API连接"]}

            if debug:
                print(f"      API响应状态码: {response.status_code}")

            if response.status_code == 200:
                # 检查是否是流式响应
                content_type = response.headers.get('Content-Type', '')
                if 'text/event-stream' in content_type or response.text.startswith('data:'):
                    # 处理流式响应
                    full_response = ""
                    for line in response.iter_lines():
                        if line:
                            line_text = line.decode('utf-8')
                            if line_text.startswith('data: '):
                                data_str = line_text[6:]  # 移除 "data: " 前缀
                                if data_str != '[DONE]':
                                    try:
                                        chunk = json.loads(data_str)
                                        if 'choices' in chunk and len(chunk['choices']) > 0:
                                            delta = chunk['choices'][0].get('delta', {})
                                            content = delta.get('content', '')
                                            if content:
                                                full_response += content
                                    except json.JSONDecodeError:
                                        continue

                    # 构造类似非流式响应的结果
                    result = {
                        "choices": [
                            {
                                "message": {
                                    "content": full_response
                                }
                            }
                        ]
                    }
                else:
                    # 非流式响应
                    try:
                        result = response.json()
                        if debug:
                            print(f"      API响应解析成功")
                    except json.JSONDecodeError:
                        # 打印响应内容以便调试
                        if debug:
                            print(f"❌ API响应不是JSON格式，响应内容: {response.text[:200]}...")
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
                        if debug:
                            print(f"      JSON解析成功: {audit_result}")
                        return audit_result
                    except json.JSONDecodeError:
                        # 尝试提取第一个JSON对象
                        json_obj = self._extract_first_json(content_clean)
                        if json_obj is not None:
                            if debug:
                                print(f"      提取JSON对象成功: {json_obj}")
                            return json_obj
                        # 按行提取JSON
                        for line in content_clean.split('\n'):
                            if line.strip().startswith('{'):
                                try:
                                    result = json.loads(line.strip())
                                    if debug:
                                        print(f"      按行解析JSON成功: {result}")
                                    return result
                                except:
                                    pass
                        # 如果所有方法都失败，返回更友好的错误信息
                        if debug:
                            print(f"❌ JSON解析失败，原始内容: {content_clean[:200]}...")
                        return {"pass": False, "reason": [f"JSON解析失败: {content_clean[:100]}..."]}
            else:
                error_msg = f"API错误 HTTP{response.status_code}"
                if response.status_code == 429:
                    error_msg = "API速率限制 (HTTP429)，请稍后重试"
                elif response.text:
                    error_msg += f" - {response.text[:150]}"
                if debug:
                    print(f"❌ {error_msg}")
                return {"pass": False, "reason": [error_msg]}

        except requests.exceptions.Timeout:
            if debug:
                print("❌ API请求超时")
            return {"pass": False, "reason": ["API请求超时"]}
        except requests.exceptions.ConnectionError as e:
            if debug:
                print(f"❌ API连接错误: {str(e)[:80]}")
            return {"pass": False, "reason": [f"API连接错误: {str(e)[:80]}"]}
        except requests.exceptions.RequestException as e:
            if debug:
                print(f"❌ API请求失败: {str(e)[:80]}")
            return {"pass": False, "reason": [f"API请求失败: {str(e)[:80]}"]}
        except Exception as e:
            if debug:
                print(f"❌ 审核失败: {str(e)[:100]}")
            return {"pass": False, "reason": [f"审核失败: {str(e)[:100]}"]}

    def load_manual_audit_results(self, input_file: str, sub_id: str = "") -> Dict[str, Dict]:
        """
        从输入文件中加载人工审核结果
        人工审核通过的数据在auditStatus=1的API中获取，这里我们假设输入文件中的数据都是人工审核通过的
        返回包含人工审核结果和子体ID的字典
        """
        manual_results = {}
        try:
            with open(input_file, 'r', encoding='utf-8') as f:
                test_cases = json.load(f)
                # 假设输入文件中的所有数据都是人工审核通过的（因为数据是从auditStatus=1的API获取的）
                for case in test_cases:
                    case_id = case.get("produceCode")
                    # 如果case中没有子体ID，则使用传入的sub_id
                    case_sub_id = case.get("子体ID", sub_id)
                    if case_id:
                        manual_results[case_id] = {
                            "pass": True,  # 人工审核通过
                            "sub_id": case_sub_id  # 子体ID
                        }
        except Exception as e:
            print(f"⚠️ 无法加载人工审核结果: {e}")
        return manual_results

    def compare_results(self, ai_results: List[Dict], manual_results: Dict[str, Dict]) -> List[Dict]:
        """
        比较AI审核结果和人工审核结果
        """
        comparison_results = []
        for ai_result in ai_results:
            case_id = ai_result.get("id")
            ai_pass = ai_result.get("pass", False)
            # 获取人工审核结果和子体ID
            manual_info = manual_results.get(case_id, {"pass": False, "sub_id": ""})
            manual_pass = manual_info["pass"]
            sub_id = manual_info["sub_id"]

            comparison_results.append({
                "id": case_id,
                "sub_id": sub_id,
                "ai_pass": ai_pass,
                "manual_pass": manual_pass,
                "consistent": ai_pass == manual_pass
            })
        return comparison_results

    def print_comparison_results(self, comparison_results: List[Dict], total: int):
        """
        打印比较结果，格式为 [序号/总数] 生产单号-子体ID - 人工:结果 AI:结果
        """
        for i, result in enumerate(comparison_results, 1):
            case_id = result.get("id", "")
            sub_id = result.get("sub_id", "")
            manual_pass = result.get("manual_pass", False)
            ai_pass = result.get("ai_pass", False)

            manual_str = "True" if manual_pass else "False"
            ai_str = "True" if ai_pass else "False"

            print(f"[{i}/{total}] {case_id}-{sub_id} - 人工:{manual_str} AI:{ai_str}")

    def audit_batch(self, test_cases: List[Dict[str, Any]],
                    output_file: str = "audit_results.json", input_file: str = None, sub_id: str = "",
                    debug: bool = False) -> List[Dict[str, Any]]:
        """
        批量审核测试用例

        Args:
            test_cases: 测试用例列表
            output_file: 结果输出文件
            input_file: 输入文件路径，用于加载人工审核结果
            sub_id: 子体ID
            debug: 是否显示调试信息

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
            audit_result = self.audit_production(requirement, product_images, draft_images, output_images,
                                                 use_base64=True, debug=debug)
            ai_pass = audit_result.get("pass", False)

            result = {
                "id": case_id,  # 使用produceCode作为ID
                "pass": ai_pass,
                "reason": audit_result.get("reason", [])
            }

            status_icon = "✅" if ai_pass else "❌"
            print(f"  [{i}/{total}] {case_id} - {status_icon} {'通过' if ai_pass else '不通过'}")

            results.append(result)

            # 添加延迟以降低处理速度，避免过于频繁的请求
            if i < total:  # 最后一个用例不需要延迟
                time.sleep(1)  # 每个用例之间间隔1秒

        # 加载人工审核结果并进行比较
        if input_file:
            print("\n🔄 正在加载人工审核结果并进行比较...")
            manual_results = self.load_manual_audit_results(input_file, sub_id)
            comparison_results = self.compare_results(results, manual_results)
            self.print_comparison_results(comparison_results, total)

        # 统计结果
        pass_count = sum(1 for r in results if r["pass"])
        fail_count = total - pass_count
        pass_rate = (pass_count / total * 100) if total > 0 else 0

        print(f"\n{'=' * 80}")
        print(f"📊 审核统计")
        print(f"{'=' * 80}")
        print(f"总数: {total}")
        print(f"通过: {pass_count}")
        print(f"不通过: {fail_count}")
        print(f"通过率: {pass_rate:.1f}%")
        print(f"{'=' * 80}\n")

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
    default_input_name = '585_input.json'
    default_input = data_sample_dir / default_input_name
    if not default_input.exists():
        default_input = script_dir / default_input_name

    # ✅ 修复：将默认输出文件设置在数据样本目录下，使用正确的文件名格式
    if default_input_name.endswith('_input.json'):
        default_output_name = default_input_name.replace('_input.json', '_results.json')
    else:
        default_output_name = '390_results.json'  # 默认输出文件名
    default_output = data_sample_dir / default_output_name

    parser = argparse.ArgumentParser(description='生产审核拍照 - 出品图审核模块')
    parser.add_argument('-f', '--file', default=str(default_input),
                        help='测试用例文件路径')
    parser.add_argument('-o', '--output', default=str(default_output),
                        help='结果输出文件路径')
    parser.add_argument('--debug', action='store_true',
                        help='是否显示调试信息')
    args = parser.parse_args()

    print("=" * 60)
    print("🚀 生产审核拍照 - 出品图审核")
    print("=" * 60)
    print(f"\n加载测试用例: {args.file}")

    # 从文件名中提取子体ID（如果文件名包含数字）
    sub_id = ""
    file_name = Path(args.file).stem
    if file_name.endswith('_input'):
        sub_id = file_name.replace('_input', '')
    elif file_name.isdigit():
        sub_id = file_name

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
    auditor = ProductionAuditor(base_url=BASE_URL, api_key=API_KEY)

    # 批量审核
    results = auditor.audit_batch(test_cases, output_file=args.output, input_file=args.file, sub_id=sub_id,
                                  debug=args.debug)

    return results


if __name__ == '__main__':
    main()
