"""
针对玻璃挂件纪念品
审核重点是稿件图是否符合设计要求并与原型图保持一致
需要发送所有图片（原型图、设计图）给API进行审核
"""
import json
import requests
import time
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from typing import Dict, List, Any
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib3

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    EXCEL_AVAILABLE = True
except ImportError:
    EXCEL_AVAILABLE = False

# 禁用SSL警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ==================== 加载配置 ====================
# 首先尝试在当前脚本目录查找配置文件
config_path = Path(__file__).resolve().parent / 'config.json'

# 如果找不到，则尝试在项目根目录查找
if not config_path.exists():
    config_path = Path(__file__).resolve().parent.parent / 'config.json'

# 如果仍然找不到，尝试在项目根目录下查找
if not config_path.exists():
    config_path = Path(__file__).resolve().parent.parent.parent / 'config.json'

with open(config_path, 'r', encoding='utf-8') as f:
    config = json.load(f)

# 使用 get 方法提供默认值，避免配置项缺失时报错
API_URL = config.get('API_URL', '')
API_KEY = config.get('API_KEY', '')
MODEL = config.get('MODEL', 'gpt-4o')
MAX_COMPLETION_TOKENS = config.get('MAX_COMPLETION_TOKENS', 4096)
REQUEST_TIMEOUT = config.get('REQUEST_TIMEOUT', 300)

# 背景色接口配置
BG_COLOR_API = {
    "host": "47.90.153.130",
    "port": 28801,
    "path": "/partner.SopService/MarkTempImage"
}

# 加载提示词模板
prompt_path = Path(__file__).resolve().parent / 'prompt.txt'
with open(prompt_path, 'r', encoding='utf-8') as f:
    AUDIT_PROMPT_TEMPLATE = f.read()


class GlassMemorialAuditor:
    """玻璃挂件纪念品审核器：针对无附件、无文字、有款式的产品进行审核"""
    
    # 创建会话对象用于连接复用
    _session = None
    _bg_session = None  # 添加背景色处理会话
    
    def __init__(self, api_url: str = API_URL, api_key: str = API_KEY, model: str = MODEL):
        self.api_url = api_url
        self.api_key = api_key
        self.model = model
    
    @classmethod
    def get_session(cls):
        """获取或创建会话对象（带自动重试机制）"""
        if cls._session is None:
            cls._session = requests.Session()
            
            # 配置重试策略（增强重试次数和退避时间）
            retry_strategy = Retry(
                total=5,  # 增加重试次数
                backoff_factor=3,  # 增加退避因子（3秒、9秒、27秒...）
                status_forcelist=[429, 500, 502, 503, 504],
                allowed_methods=["POST", "GET"],
                raise_on_status=False
            )
            
            adapter = HTTPAdapter(max_retries=retry_strategy)
            cls._session.mount("https://", adapter)
            cls._session.mount("http://", adapter)
        
        return cls._session
    
    @classmethod
    def get_bg_session(cls):
        """获取或创建背景色处理会话对象"""
        if cls._bg_session is None:
            cls._bg_session = requests.Session()
            
            # 配置重试策略
            retry_strategy = Retry(
                total=1,  # 减少重试次数
                backoff_factor=0.5,
                status_forcelist=[429, 500, 502, 503, 504],
                allowed_methods=["POST"]
            )
            
            adapter = HTTPAdapter(max_retries=retry_strategy)
            cls._bg_session.mount("http://", adapter)
        
        return cls._bg_session
    
    def process_image_bgcolor(self, image_url: str, note: str = "稿件图") -> str:
        """
        通过背景色接口处理图片（添加水印）
        
        Args:
            image_url: 原始图片URL
            note: 水印文字（稿件图/原型图/款式图）
            
        Returns:
            处理后的图片URL，如果失败则返回原始URL
        """
        try:
            # 使用会话复用而不是每次新建连接
            session = self.get_bg_session()
            
            payload = {
                "imageUrl": image_url,
                "note": note
            }
            
            headers = {
                'Content-Type': 'application/json',
                'Accept': '*/*'
            }
            
            response = session.post(
                f"http://{BG_COLOR_API['host']}:{BG_COLOR_API['port']}{BG_COLOR_API['path']}",
                json=payload,
                headers=headers,
                timeout=10  # 减少超时时间
            )

            if response.status_code == 200:
                data = response.json()

                # 解析返回结果
                if isinstance(data, dict):
                    if data.get("markedUrl"):
                        return data["markedUrl"]
                    elif data.get("url"):
                        return data["url"]

            return image_url
        except Exception:
            # 忽略背景色处理的错误，不输出任何信息
            return image_url

    def process_design_images_bgcolor(self, design_images: List[str]) -> List[str]:
        """批量处理稿件图水印（并行处理）"""
        if not design_images:
            return []

        processed = {}
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = {executor.submit(self.process_image_bgcolor, url, "稿件图"): url for url in design_images}
            for future in as_completed(futures):
                original_url = futures[future]
                try:
                    processed_url = future.result(timeout=10)
                    processed[original_url] = processed_url
                except Exception:
                    processed[original_url] = original_url

        return [processed.get(url, url) for url in design_images]

    def process_style_images_bgcolor(self, style_images: List[str]) -> List[str]:
        """批量处理款式图水印（并行处理）"""
        if not style_images:
            return []

        processed = {}
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = {executor.submit(self.process_image_bgcolor, url, "款式图"): url for url in style_images}
            for future in as_completed(futures):
                original_url = futures[future]
                try:
                    processed_url = future.result(timeout=10)
                    processed[original_url] = processed_url
                except Exception:
                    processed[original_url] = original_url

        return [processed.get(url, url) for url in style_images]

    def process_attachment_images_bgcolor(self, attachment_images: List[str]) -> List[str]:
        """批量处理附件图水印（并行处理）"""
        if not attachment_images:
            return []

        processed = {}
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = {executor.submit(self.process_image_bgcolor, url, "附件图"): url for url in attachment_images}
            for future in as_completed(futures):
                original_url = futures[future]
                try:
                    processed_url = future.result(timeout=10)
                    processed[original_url] = processed_url
                except Exception:
                    processed[original_url] = original_url

        return [processed.get(url, url) for url in attachment_images]

    def process_origin_images_bgcolor(self, origin_images: List[str]) -> List[str]:
        """批量处理原型图水印（并行处理）"""
        if not origin_images:
            return []

        processed = {}
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = {executor.submit(self.process_image_bgcolor, url, "原型图"): url for url in origin_images}
            for future in as_completed(futures):
                original_url = futures[future]
                try:
                    processed_url = future.result(timeout=10)
                    processed[original_url] = processed_url
                except Exception:
                    processed[original_url] = original_url

        return [processed.get(url, url) for url in origin_images]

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

    def audit_images(self, requirement: str, design_images: List[str],
                    origin_images: List[str], attachment_images: List[str]) -> Dict[str, Any]:
        """
        审核玻璃挂件纪念品设计

        Args:
            requirement: 设计要求
            design_images: 设计图URL列表（稿件图）
            origin_images: 原型图URL列表
            attachment_images: 附件图URL列表（本产品无附件，该参数为空）

        Returns:
            审核结果 {"pass": bool, "reason": []}
        """
        if not requirement:
            return {"pass": False, "reason": ["设计要求为空"]}

        # 固定款式图（根据要求修改为指定图片）
        style_images = [
            "https://i.etsystatic.com/47469921/r/il/cd663c/7461552693/il_75x75.7461552693_76pf.jpg"
        ]

        # 固定产品效果图（根据要求修改为指定图片）
        fixed_origin_images = [
            "https://i.etsystatic.com/47469921/r/il/92fbaa/7461547169/il_794xN.7461547169_buue.jpg",
            "https://i.etsystatic.com/47469921/r/il/023960/7413631438/il_794xN.7413631438_1442.jpg"
        ]

        # 计算实际发送的图片数量
        design_count = min(len(design_images), 5) if design_images else 0
        attachment_count = min(len(attachment_images), 5) if attachment_images else 0
        style_count = len(style_images)
        origin_count = len(fixed_origin_images)

        # 构建图片顺序说明
        image_order_info = "\n\n---\n\n## 图片顺序说明\n\n以下图片按顺序提供：\n"
        current_pos = 1

        if design_count > 0:
            if design_count == 1:
                image_order_info += f"- 第 {current_pos} 张：稿件图（设计图）\n"
            else:
                image_order_info += f"- 第 {current_pos}-{current_pos + design_count - 1} 张：稿件图（设计图，共 {design_count} 张）\n"
            current_pos += design_count

        # 添加附件图说明（根据要求，这里不需要附件图）
        if attachment_count > 0:
            if attachment_count == 1:
                image_order_info += f"- 第 {current_pos} 张：附件图\n"
            else:
                image_order_info += f"- 第 {current_pos}-{current_pos + attachment_count - 1} 张：附件图（共 {attachment_count} 张）\n"
            current_pos += attachment_count

        # 添加款式图说明
        if style_count > 0:
            if style_count == 1:
                image_order_info += f"- 第 {current_pos} 张：款式图\n"
            else:
                image_order_info += f"- 第 {current_pos}-{current_pos + style_count - 1} 张：款式图（共 {style_count} 张）\n"
            current_pos += style_count

        if origin_count > 0:
            if origin_count == 1:
                image_order_info += f"- 第 {current_pos} 张：产品效果图\n"
            else:
                image_order_info += f"- 第 {current_pos}-{current_pos + origin_count - 1} 张：产品效果图（共 {origin_count} 张）\n"

        # 构建完整的提示词
        full_prompt = AUDIT_PROMPT_TEMPLATE.replace("${requirement}", requirement) + image_order_info

        # 构建图片内容列表
        content = [
            {
                "type": "text",
                "text": full_prompt
            }
        ]

        # 添加设计图（优先，稿件图）- 先进行水印处理
        if design_images:
            processed_design_images = self.process_design_images_bgcolor(design_images[:5])
            for img_url in processed_design_images:
                content.append({
                    "type": "image_url",
                    "image_url": {"url": img_url}
                })

        # 添加附件图（根据要求，这里不需要附件图）
        if attachment_images:
            processed_attachment_images = self.process_attachment_images_bgcolor(attachment_images[:5])
            for img_url in processed_attachment_images:
                content.append({
                    "type": "image_url",
                    "image_url": {"url": img_url}
                })

        # 添加款式图（进行水印处理）
        processed_style_images = self.process_style_images_bgcolor(style_images)
        for img_url in processed_style_images:
            content.append({
                "type": "image_url",
                "image_url": {"url": img_url}
            })

        # 添加固定的原型图（作为参考）- 进行水印处理
        processed_origin_images = self.process_origin_images_bgcolor(fixed_origin_images)
        for img_url in processed_origin_images:
            content.append({
                "type": "image_url",
                "image_url": {"url": img_url}
            })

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
                "max_completion_tokens": MAX_COMPLETION_TOKENS,
                "temperature": 0.1,
                "stream": False  # 禁用流式响应，使用标准响应
            }

            # 调用API（使用会话对象，自动重试）
            session = self.get_session()
            
            # 添加速率限制保护：重试最多3次
            max_retries = 3
            retry_delay = 5  # 初始重试延迟（秒）
            
            for attempt in range(max_retries):
                try:
                    response = session.post(
                        self.api_url,
                        headers=headers,
                        json=payload,
                        timeout=(30, min(REQUEST_TIMEOUT, 120)),  # (连接超时, 读取超时)
                        verify=False
                    )
                    
                    # 如果遇到429错误，等待后重试
                    if response.status_code == 429:
                        if attempt < max_retries - 1:
                            wait_time = retry_delay * (2 ** attempt)  # 指数退避
                            # print(f"    ⚠️ 遇到速率限制，等待 {wait_time} 秒后重试...")
                            time.sleep(wait_time)
                            continue
                        else:
                            return {"pass": False, "reason": [f"API速率限制(已重试{max_retries}次)"]}
                    
                    # 成功或其他错误，跳出重试循环
                    break
                    
                except requests.exceptions.RequestException as e:
                    if attempt < max_retries - 1:
                        wait_time = retry_delay * (2 ** attempt)
                        # print(f"    ⚠️ 请求异常，等待 {wait_time} 秒后重试 ({attempt + 1}/{max_retries}): {str(e)[:50]}")
                        time.sleep(wait_time)
                        continue
                    else:
                        return {"pass": False, "reason": [f"请求异常(已重试{max_retries}次)", f"错误: {str(e)[:100]}"]}

            if response.status_code == 200:
                # 检查响应内容是否为空
                if not response.text or not response.text.strip():
                    return {"pass": False, "reason": ["API返回空响应", f"状态码: {response.status_code}"]}

                # 检测响应格式：流式(SSE) 或 标准JSON
                response_text = response.text.strip()
                
                # 如果是流式响应（以 data: 开头）
                if response_text.startswith('data:'):
                    # print(f"    🔄 检测到流式响应格式，开始解析...")
                    
                    # 解析流式响应
                    content_parts = []
                    for line in response_text.split('\n'):
                        line = line.strip()
                        if not line or not line.startswith('data:'):
                            continue
                        
                        # 提取JSON数据
                        json_str = line[5:].strip()  # 移除 "data:" 前缀
                        
                        # 跳过结束标记
                        if json_str == '[DONE]':
                            break
                        
                        try:
                            chunk = json.loads(json_str)
                            if "choices" in chunk and len(chunk["choices"]) > 0:
                                delta = chunk["choices"][0].get("delta", {})
                                if "content" in delta:
                                    content_parts.append(delta["content"])
                        except json.JSONDecodeError:
                            continue
                    
                    # 拼接完整内容
                    content = "".join(content_parts)
                    # print(f"    ✅ 流式解析完成，内容长度: {len(content)}")
                    
                else:
                    # 标准JSON响应
                    # print(f"    📝 检测到标准JSON响应格式")
                    try:
                        result = response.json()
                        if "choices" in result and len(result["choices"]) > 0:
                            message = result["choices"][0].get("message", {})
                            content = message.get("content", "")
                        else:
                            return {"pass": False, "reason": ["API返回格式异常", f"响应: {str(result)[:200]}"]}
                    except json.JSONDecodeError as e:
                        print(f"    ❌ JSON解析失败: {response_text[:300]}")
                        return {"pass": False, "reason": [f"响应JSON解析失败: {str(e)[:50]}", f"响应: {response_text[:200]}"]}
                
                # 检查content是否为空
                if not content or not content.strip():
                    return {"pass": False, "reason": ["API返回空内容", f"原始响应: {response_text[:200]}"]}
                
                # print(f"    📥 AI返回内容: {content[:100]}...")
                
                # 解析审核结果JSON
                try:
                    # 清理代码块标记
                    content_clean = content.strip()
                    if content_clean.startswith("```json"):
                        content_clean = content_clean.replace("```json", "", 1).strip()
                    elif content_clean.startswith("```"):
                        content_clean = content_clean.replace("```", "", 1).strip()
                    
                    if content_clean.endswith("```"):
                        content_clean = content_clean[:content_clean.rfind("```")].strip()
                    
                    # 再次检查清理后是否为空
                    if not content_clean:
                        return {"pass": False, "reason": ["API返回无效JSON", f"原始内容: {content[:100]}"]}
                    
                    # 尝试直接解析
                    try:
                        audit_result = json.loads(content_clean)
                        return audit_result
                    except json.JSONDecodeError:
                        # 如果失败，尝试提取第一个JSON对象
                        json_obj = self._extract_first_json(content_clean)
                        if json_obj is not None:
                            return json_obj
                        raise
                except json.JSONDecodeError as e:
                    return {"pass": False, "reason": [f"JSON解析失败: {str(e)[:50]}", f"响应内容: {content[:200]}"]}
            else:
                # 获取详细错误信息
                error_detail = ""
                error_text = ""
                try:
                    error_data = response.json()
                    error_detail = str(error_data)[:300]
                except:
                    error_text = response.text[:300] if response.text else "无响应内容"
                
                # 打印错误响应用于调试
                # print(f"    ❌ HTTP {response.status_code} 错误响应:")
                if error_detail:
                    # print(f"    {error_detail}")
                    pass
                if error_text:
                    # print(f"    {error_text}")
                    pass
                
                return {"pass": False, "reason": [f"API错误 (HTTP {response.status_code})", f"详情: {error_detail or error_text}"]}

        except requests.exceptions.Timeout as e:
            # print(f"    ⏱️ 请求超时: {str(e)[:100]}")
            return {"pass": False, "reason": [f"API请求超时: {str(e)[:100]}"]}
        except requests.exceptions.ConnectionError as e:
            # print(f"    🔌 连接失败: {str(e)[:100]}")
            return {"pass": False, "reason": [f"连接失败(服务器不可达): {str(e)[:100]}"]}
        except requests.exceptions.SSLError as e:
            # print(f"    🔒 SSL错误: {str(e)[:100]}")
            return {"pass": False, "reason": [f"SSL错误: {str(e)[:100]}"]}
        except Exception as e:
            # print(f"    ❌ 未知错误: {type(e).__name__}: {str(e)[:100]}")
            return {"pass": False, "reason": [f"审核失败: {type(e).__name__}: {str(e)[:100]}"]}

    def audit_batch(self, test_cases: List[Dict[str, Any]],
                   output_file: str = None,
                   max_workers: int = 2,
                   manual_pass: bool = True) -> List[Dict[str, Any]]:
        """
        批量审核测试用例

        Args:
            test_cases: 测试用例列表
            output_file: 结果输出文件
            max_workers: 并行工作线程数
            manual_pass: 人工审核结果（True=通过，False=不通过）

        Returns:
            审核结果列表
        """
        import datetime
        import os
        
        # 如果未指定输出文件，则使用默认路径和时间戳命名
        if output_file is None:
            # 确保结果目录存在
            result_dir = Path(__file__).parent / "结果"
            result_dir.mkdir(exist_ok=True)
            
            # 生成带时间戳的文件名
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = result_dir / f"4407693602_result_{timestamp}.json"
        else:
            # 确保指定的输出文件目录存在
            Path(output_file).parent.mkdir(parents=True, exist_ok=True)
        
        results = []
        total = len(test_cases)
        processed = [0]

        lock = __import__('threading').Lock()

        def audit_case(item):
            i, test_case = item
            case_id = test_case.get("business_order_id", test_case.get("id", f"case_{i}"))

            requirement = test_case.get("requirement", "")
            design_images = test_case.get("design_images", "").strip().split() if test_case.get("design_images") else []
            origin_images = test_case.get("origin_images", "").strip().split() if test_case.get("origin_images") else []
            attachment_images = test_case.get("attachment_images", "").strip().split() if test_case.get("attachment_images") else []
            
            # 调用审核
            audit_result = self.audit_images(requirement, design_images, origin_images, attachment_images)
            ai_pass = audit_result.get("pass", False)

            # 判断一致性
            is_consistent = (ai_pass == manual_pass)
            status = "一致✅" if is_consistent else "不一致❌"

            result = {
                "business_order_id": test_case.get("business_order_id", ""),
                "manual_pass": manual_pass,
                "ai_pass": ai_pass,
                "reason": audit_result.get("reason", []),
                "status": status
            }

            with lock:
                processed[0] += 1
                # 修改输出格式，只显示简单的结果
                print(f"[{processed[0]}/{total}] {case_id} - 人工:{manual_pass} AI:{ai_pass} {status}")

            return result

        # 并行审核（降低并发数避免触发限制）
        print(f"\n🔍 开始审核 {total} 个用例...人工审核结果: {'通过' if manual_pass else '不通过'}\n")

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(audit_case, (i, test_case)) for i, test_case in enumerate(test_cases, 1)]

            for future in as_completed(futures):
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    # print(f"    ❌ 审核出错: {str(e)[:100]}")
                    pass  # 忽略错误，不输出任何信息

        # 保存结果到JSON文件
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)

        print(f"✅ JSON结果已保存到: {output_file}\n")

        return results

    def save_to_excel(self, results: List[Dict[str, Any]], excel_file: str,
                      total: int, consistent_count: int, inconsistent_count: int, consistency_rate: float):
        """保存结果到Excel文件"""
        if not EXCEL_AVAILABLE:
            print("⚠️ 未安装openpyxl，跳过Excel输出。安装命令: pip install openpyxl")
            return

        wb = Workbook()

        # ===== Sheet1: 全部结果 =====
        ws_all = wb.active
        ws_all.title = "全部结果"

        # 表头
        headers = ["business_order_id", "人工审核", "AI审核", "一致性", "原因"]
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF")

        for col, header in enumerate(headers, 1):
            cell = ws_all.cell(row=1, column=col, value=header)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")

        # 数据行
        for row, r in enumerate(results, 2):
            ws_all.cell(row=row, column=1, value=r["business_order_id"])
            ws_all.cell(row=row, column=2, value="通过" if r["manual_pass"] else "不通过")
            ws_all.cell(row=row, column=3, value="通过" if r["ai_pass"] else "不通过")

            status_cell = ws_all.cell(row=row, column=4, value=r["status"])
            if r["status"] == "不一致":
                status_cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
                status_cell.font = Font(color="9C0006")
            else:
                status_cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
                status_cell.font = Font(color="006100")

            reason_str = "; ".join(r["reason"]) if r["reason"] else "-"
            ws_all.cell(row=row, column=5, value=reason_str)

        # 调整列宽
        ws_all.column_dimensions['A'].width = 20
        ws_all.column_dimensions['B'].width = 12
        ws_all.column_dimensions['C'].width = 12
        ws_all.column_dimensions['D'].width = 12
        ws_all.column_dimensions['E'].width = 80

        # ===== Sheet2: 不一致结果 =====
        ws_inconsistent = wb.create_sheet("不一致结果")
        inconsistent_results = [r for r in results if r["status"] == "不一致"]

        for col, header in enumerate(headers, 1):
            cell = ws_inconsistent.cell(row=1, column=col, value=header)
            cell.fill = PatternFill(start_color="C00000", end_color="C00000", fill_type="solid")
            cell.font = Font(bold=True, color="FFFFFF")
            cell.alignment = Alignment(horizontal="center")

        for row, r in enumerate(inconsistent_results, 2):
            ws_inconsistent.cell(row=row, column=1, value=r["business_order_id"])
            ws_inconsistent.cell(row=row, column=2, value="通过" if r["manual_pass"] else "不通过")
            ws_inconsistent.cell(row=row, column=3, value="通过" if r["ai_pass"] else "不通过")
            ws_inconsistent.cell(row=row, column=4, value=r["status"])
            reason_str = "; ".join(r["reason"]) if r["reason"] else "-"
            ws_inconsistent.cell(row=row, column=5, value=reason_str)

        ws_inconsistent.column_dimensions['A'].width = 20
        ws_inconsistent.column_dimensions['B'].width = 12
        ws_inconsistent.column_dimensions['C'].width = 12
        ws_inconsistent.column_dimensions['D'].width = 12
        ws_inconsistent.column_dimensions['E'].width = 80

        # ===== Sheet3: 统计摘要 =====
        ws_summary = wb.create_sheet("统计摘要")
        summary_data = [
            ["指标", "数值"],
            ["总数", total],
            ["一致", consistent_count],
            ["不一致", inconsistent_count],
            ["一致率", f"{consistency_rate:.1f}%"]
        ]

        for row, data in enumerate(summary_data, 1):
            for col, value in enumerate(data, 1):
                cell = ws_summary.cell(row=row, column=col, value=value)
                if row == 1:
                    cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
                    cell.font = Font(bold=True, color="FFFFFF")

        ws_summary.column_dimensions['A'].width = 15
        ws_summary.column_dimensions['B'].width = 15

        # 保存
        wb.save(excel_file)
        print(f"✅ Excel结果已保存到: {excel_file}\n")


def load_test_cases(file_path: str) -> List[Dict[str, Any]]:
    """加载测试用例文件"""
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def main():
    """主函数"""
    import argparse

    # 获取当前脚本所在目录
    script_dir = Path(__file__).parent
    default_input = script_dir / 'www_etsy_com_listing_4407693602_listing.json'
    # 默认输出文件为None，让audit_batch方法自动处理
    default_output = None

    parser = argparse.ArgumentParser(description='4407693602_玻璃挂件纪念品检测')
    parser.add_argument('-f', '--file', default=str(default_input),
                        help='测试用例文件路径')
    parser.add_argument('-o', '--output', default=str(default_output),
                        help='结果输出文件路径')
    parser.add_argument('-w', '--workers', type=int, default=2,
                        help='并行工作线程数 (默认: 2)')
    parser.add_argument('-m', '--manual', type=str, default='pass',
                        choices=['pass', 'not_pass'],
                        help='人工审核结果: pass(通过) 或 not_pass(不通过)，默认: pass')
    
    args = parser.parse_args()
    
    # 解析人工审核结果
    manual_pass = (args.manual == 'pass')
    
    print("=" * 60)
    print("🚀 无附件 无文字 有款式 - 玻璃挂件纪念品审核")
    print("=" * 60)
    print(f"\n加载测试用例: {args.file}")
    print(f"人工审核结果: {'通过' if manual_pass else '不通过'}")
    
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
    auditor = GlassMemorialAuditor(api_key=API_KEY)
    
    # 批量审核
    results = auditor.audit_batch(test_cases, output_file=args.output if args.output != "None" else None, max_workers=args.workers, manual_pass=manual_pass)
    
    return results


if __name__ == '__main__':
    main()