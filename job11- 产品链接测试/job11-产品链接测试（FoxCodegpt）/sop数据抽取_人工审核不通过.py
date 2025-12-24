"""
SOP系统数据抽取脚本 - 人工审核不通过的数据
从SOP系统获取人工审核不通过的订单数据，保存到not_pass_test_cases.json供批量测试使用
"""
import json
import requests
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Any
from datetime import datetime, timedelta

# ==================== 配置区域 ====================

# SOP系统配置
SOP_BASE_URL = "http://161.189.12.212:8010"
SOP_API = {
    "list": f"{SOP_BASE_URL}/api/design/designOrderAudit/list",
    "attachment": f"{SOP_BASE_URL}/api/order/orderItem/getSysAttachmentByItemId",
    "origin": f"{SOP_BASE_URL}/api/order/orderItem/getProductImgList",
    "design": f"{SOP_BASE_URL}/api/order/orderItem/getSdsProductImageListById",
    "design_z": f"{SOP_BASE_URL}/api/order/orderItem/getZProductImageListByCode",
    "manuscripts": f"{SOP_BASE_URL}/api/order/orderItem/getManuscripts",
}

# 请求超时时间（秒）
REQUEST_TIMEOUT = 30

# 请求间隔（秒），避免请求过快
REQUEST_DELAY = 0.2

# ==================== 认证配置（从浏览器复制） ====================
SOP_TOKEN = "2628ea71-0072-4533-8146-d09f7f80ecf3"


class SOPDataExtractor:
    """SOP系统数据抽取器 - 人工审核不通过"""
    
    def __init__(self, base_url: str = SOP_BASE_URL, token: str = SOP_TOKEN):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            "token": token,
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36",
            "Accept": "*/*",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Connection": "keep-alive",
            "Referer": f"{base_url}/"
        })
    
    def get_order_list(self, 
                       start_date: str = None, 
                       end_date: str = None,
                       status: int = 2,
                       page: int = 1,
                       page_size: int = 50) -> Dict[str, Any]:
        """
        获取人工审核不通过的订单列表
        
        Args:
            start_date: 开始日期
            end_date: 结束日期
            status: 状态，2=人工审核不通过
            page: 页码
            page_size: 每页条数
            
        Returns:
            订单列表数据
        """
        if not end_date:
            end_date = datetime.now().strftime("%Y-%m-%d 23:59:59")
        if not start_date:
            start_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d 00:00:00")
        
        params = {
            "createStartDate": start_date,
            "createEndDate": end_date,
            "current": page,
            "pageSize": page_size,
            "status": status  # 2 = 人工审核不通过
        }
        
        try:
            response = self.session.get(
                SOP_API["list"],
                params=params,
                timeout=REQUEST_TIMEOUT
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            print(f"获取订单列表失败: {e}")
            if response.status_code == 401:
                print("\n提示: 请更新 SOP_TOKEN 变量中的token值")
            return {"code": -1, "data": [], "total": 0, "msg": str(e)}
        except Exception as e:
            print(f"获取订单列表失败: {e}")
            return {"code": -1, "data": [], "total": 0}
    
    def get_attachment_images(self, order_item_id: int) -> List[str]:
        """获取附件图"""
        try:
            response = self.session.get(
                SOP_API["attachment"],
                params={"orderItemId": order_item_id},
                timeout=REQUEST_TIMEOUT
            )
            response.raise_for_status()
            data = response.json()
            
            if data.get("code") == 0 and data.get("data"):
                return [
                    item["fileUrl"] 
                    for item in data["data"] 
                    if item.get("fileUrl") and item.get("fileType", "").startswith("image")
                ]
            return []
        except Exception as e:
            print(f"  获取附件图失败 (orderItemId={order_item_id}): {e}")
            return []
    
    def get_origin_images(self, order_item_id: int, product_links: str) -> List[str]:
        """获取原型图（限制前8张）"""
        if not product_links:
            return []
        
        try:
            url = f"{SOP_API['origin']}/{order_item_id}"
            response = self.session.get(
                url,
                params={"productLinks": product_links},
                timeout=REQUEST_TIMEOUT
            )
            response.raise_for_status()
            data = response.json()
            
            if isinstance(data.get("imgUrl"), list):
                return data["imgUrl"][:8]  # 只取前8张
            return []
        except Exception as e:
            print(f"  获取原型图失败 (orderItemId={order_item_id}): {e}")
            return []
    
    def get_design_images(self, sds_id: str, order_item_id: int = None) -> List[str]:
        """获取稿件图（设计图，限制前5张）"""
        if sds_id:
            try:
                response = self.session.get(
                    SOP_API["design"],
                    params={"sdsId": sds_id},
                    timeout=REQUEST_TIMEOUT
                )
                response.raise_for_status()
                data = response.json()
                
                if data.get("code") == 0 and data.get("data"):
                    urls = [item["url"] for item in data["data"] if item.get("url")]
                    if urls:
                        return urls[:5]  # 只取前5张
            except:
                pass
            
            try:
                response = self.session.get(
                    SOP_API["design_z"],
                    params={"sdsId": sds_id},
                    timeout=REQUEST_TIMEOUT
                )
                response.raise_for_status()
                data = response.json()
                
                if data.get("code") == 0 and data.get("data"):
                    urls = [item["url"] for item in data["data"] if item.get("url")]
                    if urls:
                        return urls[:5]  # 只取前5张
            except:
                pass
        
        if order_item_id:
            try:
                response = self.session.get(
                    SOP_API["manuscripts"],
                    params={"type": 0, "orderItemId": order_item_id},
                    timeout=REQUEST_TIMEOUT
                )
                response.raise_for_status()
                data = response.json()
                
                if data.get("code") == 0 and data.get("data"):
                    urls = [item["thumbnailUrl"] for item in data["data"] if item.get("thumbnailUrl")]
                    if urls:
                        return urls[:5]  # 只取前5张
            except Exception as e:
                print(f"  获取稿件图失败 (orderItemId={order_item_id}): {e}")
        
        return []
    
    def extract_order_data(self, order: Dict[str, Any]) -> Dict[str, Any]:
        """抽取单个订单的完整数据"""
        order_item_id = order.get("orderItemId")
        sds_id = order.get("sdsId", "")
        product_links = order.get("productLinks", "")
        order_remark = order.get("orderRemark", "")
        business_order_id = order.get("businessOrderId", "")
        
        print(f"  抽取订单 {business_order_id} (orderItemId={order_item_id})...")
        
        time.sleep(REQUEST_DELAY)
        attachment_images = self.get_attachment_images(order_item_id)
        
        time.sleep(REQUEST_DELAY)
        origin_images = self.get_origin_images(order_item_id, product_links)
        
        time.sleep(REQUEST_DELAY)
        design_images = self.get_design_images(sds_id, order_item_id)
        
        return {
            "id": str(order.get("id", order_item_id)),
            "business_order_id": business_order_id,
            "order_item_id": order_item_id,
            "origin_images": " ".join(origin_images),
            "attachment_images": " ".join(attachment_images),
            "design_images": " ".join(design_images),
            "requirement": order_remark,
            "audit_status": "不通过",  # 人工审核状态
            "extra": {
                "sds_id": sds_id,
                "product_links": product_links,
                "product_name": order.get("productName", ""),
                "operator_name": order.get("operatorName", ""),
                "create_date": order.get("createDate", "")
            }
        }
    
    def extract_batch(self,
                      start_date: str = None,
                      end_date: str = None,
                      max_count: int = 50,
                      output_file: str = "not_pass_test_cases.json") -> List[Dict[str, Any]]:
        """批量抽取人工审核不通过的订单数据"""
        print("=" * 60)
        print("SOP数据抽取 - 人工审核不通过")
        print(f"日期范围: {start_date or '最近30天'} ~ {end_date or '今天'}")
        print(f"最大数量: {max_count}")
        print("=" * 60)
        
        print("\n[1/2] 获取人工审核不通过的订单列表...")
        
        # 分页获取所有数据
        all_orders = []
        page = 1
        page_size = 100  # 每页最大100条
        
        while len(all_orders) < max_count:
            result = self.get_order_list(
                start_date=start_date,
                end_date=end_date,
                status=2,  # 2 = 人工审核不通过
                page=page,
                page_size=page_size
            )
            
            if result.get("code") != 0:
                print(f"获取订单列表失败: {result.get('msg', '未知错误')}")
                break
            
            orders = result.get("data", [])
            total = result.get("total", 0)
            
            if page == 1:
                print(f"共 {total} 条人工审核不通过的订单")
            
            if not orders:
                break
            
            all_orders.extend(orders)
            print(f"  已获取第 {page} 页，当前共 {len(all_orders)} 条")
            
            # 检查是否还有更多数据
            if len(orders) < page_size or len(all_orders) >= total:
                break
            
            page += 1
            time.sleep(REQUEST_DELAY)
        
        # 截取所需数量
        orders = all_orders[:max_count]
        print(f"本次抽取 {len(orders)} 条")
        
        if not orders:
            print("没有找到人工审核不通过的订单")
            return []
        
        print(f"\n[2/2] 并行抽取订单详情 (5线程)...")
        test_cases = []
        
        def extract_with_index(args):
            i, order = args
            case = self.extract_order_data(order)
            return (i, case)
        
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(extract_with_index, (i, order)) for i, order in enumerate(orders, 1)]
            for future in as_completed(futures):
                i, case = future.result()
                test_cases.append(case)
                print(f"  ✓ 完成 {i}/{len(orders)}: {case.get('business_order_id', '')}")
        
        test_cases.sort(key=lambda x: x.get('id', ''))
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(test_cases, f, ensure_ascii=False, indent=2)
        
        print("\n" + "=" * 60)
        print(f"抽取完成！共 {len(test_cases)} 条人工审核不通过的数据")
        print(f"已保存到: {output_file}")
        print("=" * 60)
        
        return test_cases


def main():
    """主函数"""
    extractor = SOPDataExtractor()
    
    test_cases = extractor.extract_batch(
        start_date="2025-11-09 00:00:00",
        end_date="2025-12-09 23:59:59",
        max_count=200,
        output_file="../not_pass_test_cases.json"
    )
    
    return test_cases


if __name__ == '__main__':
    main()
