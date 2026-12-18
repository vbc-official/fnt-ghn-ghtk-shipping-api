#!/usr/bin/env python3
"""Python runner and input validator for fnt-ghn-ghtk-shipping-api."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

SKILL_SPEC: Dict[str, Any] = json.loads(r"""{
  "id": "406",
  "slug": "fnt-ghn-ghtk-shipping-api",
  "title": "Tích hợp API tính phí, tạo vận đơn và webhook trạng thái GHN / GHTK",
  "description": "Xây dựng lớp tích hợp vận chuyển đa nhà vận chuyển cho Giao Hàng Nhanh (GHN) và Giao Hàng Tiết Kiệm (GHTK), bao gồm tính phí ship động, tạo vận đơn COD, in phiếu giao hàng và đồng bộ trạng thái qua webhook.",
  "category": "Tích hợp Web/App & Fintech Việt Nam",
  "language": "vi",
  "nd30Compliant": false,
  "inputsRequired": [
    {
      "field": "Thông tin xác thực GHN / GHTK",
      "detail": "Token + ShopId (GHN) và API Token (GHTK) cho môi trường Sandbox/Staging và Production."
    },
    {
      "field": "Thông tin kho lấy hàng (Pick Address)",
      "detail": "Địa chỉ kho hàng, mã địa giới chuẩn theo từng hãng vận chuyển và số điện thoại người gửi."
    },
    {
      "field": "Thông số kiện hàng",
      "detail": "Tổng khối lượng (gram), kích thước (cm: dài, rộng, cao), giá trị khai giá (insurance_value) và số tiền thu hộ COD."
    },
    {
      "field": "Ánh xạ mã địa giới",
      "detail": "Bảng mapping giữa địa chỉ hệ thống nội bộ với ProvinceID/DistrictID/WardCode (GHN) và tên Tỉnh/Quận/Phường chuẩn (GHTK)."
    }
  ],
  "workflowSteps": [
    {
      "stepTitle": "Đồng bộ danh mục địa giới và thiết lập bộ quy đổi trạng thái",
      "actions": [
        "Cache danh mục địa giới của GHN (Province, District, Ward) vào Redis/DB định kỳ để tránh gọi API liên tục lúc checkout.",
        "Thiết kế bảng ánh xạ trạng thái thống nhất (ví dụ: ready_to_pick, picking, delivering, delivered, return, returned, cancel) từ mã trạng thái riêng của GHN và GHTK."
      ]
    },
    {
      "stepTitle": "Tính phí vận chuyển động và chọn gói dịch vụ tối ưu",
      "actions": [
        "Tính khối lượng tính cước = max(khối lượng thực, khối lượng quy đổi thể tích) trước khi gửi API tính phí.",
        "Gọi API available-services và fee (GHN) hoặc /services/shipment/fee (GHTK) với timeout ngắn (<= 2.5s) và có cơ chế fallback bảng giá cố định nếu API hãng chậm."
      ]
    },
    {
      "stepTitle": "Tạo vận đơn và xử lý lưu mã tracking",
      "actions": [
        "Kiểm tra điều kiện hợp lệ: COD không vượt quá giới hạn cho phép, thông tin người nhận đầy đủ, sản phẩm có khối lượng > 0.",
        "Gửi yêu cầu tạo vận đơn kèm client_order_code / id đơn nội bộ để chống tạo trùng vận đơn khi retry; lưu order_code / label và phí ship dự kiến."
      ]
    },
    {
      "stepTitle": "In nhãn vận đơn và xử lý hủy/chỉnh sửa đơn",
      "actions": [
        "Tích hợp API lấy token in phiếu (GHN a5/80x80) hoặc tải PDF nhãn (GHTK) để kho in hàng loạt.",
        "Chỉ cho phép hủy vận đơn qua API khi trạng thái còn ở giai đoạn chờ lấy hàng (ready_to_pick / chưa nhập kho)."
      ]
    },
    {
      "stepTitle": "Tiếp nhận Webhook hành trình và đối soát COD",
      "actions": [
        "Xác thực webhook từ GHN/GHTK, kiểm tra thứ tự trạng thái hợp lệ (không cho phép trạng thái cũ ghi đè trạng thái mới hơn).",
        "Khi nhận trạng thái Giao thành công (delivered) hoặc Đã hoàn hàng (returned), cập nhật trạng thái đơn và ghi nhận công nợ COD cần đối soát với hãng vận chuyển."
      ]
    }
  ],
  "rules": [
    "Khối lượng quy đổi (gram) = Math.ceil((length_cm * width_cm * height_cm) / 5000 * 1000) đối với GHN.",
    "Phí vận chuyển hiển thị cho khách = Fee trả về từ hãng + Phụ phí bảo hiểm (nếu có) - Hỗ trợ phí ship (nếu shop trợ giá).",
    "Mỗi request tạo vận đơn phải gắn client_order_code duy nhất để tránh tạo 2 vận đơn cho 1 đơn hàng khi mạng lỗi."
  ],
  "pitfalls": [
    "Không mapping đúng mã Phường/Xã của GHN dẫn đến lỗi 'WardCode invalid' hoặc tính sai tuyến giao hàng.",
    "Gọi API tính phí của 3-4 hãng cùng lúc một cách tuần tự khiến trang Checkout bị đơ 5-8 giây.",
    "Không xử lý trường hợp webhook giao hàng gửi lộn xộn thứ tự thời gian (out-of-order) làm đơn đã giao thành công bị nhảy ngược về đang giao."
  ],
  "checklist": [
    "ShippingGateway abstraction hỗ trợ GHN và GHTK (tính phí, tạo đơn, hủy đơn, lấy nhãn in).",
    "Job đồng bộ và cache danh mục địa giới hành chính GHN.",
    "Webhook handler cập nhật hành trình đơn hàng có kiểm tra state transition.",
    "Báo cáo đối soát COD dự kiến vs thực thu từ hãng vận chuyển."
  ]
}""")


def build_template() -> Dict[str, str]:
    """Create starter JSON keyed by every required field."""
    return {item["field"]: "" for item in SKILL_SPEC["inputsRequired"]}


def validate_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate input JSON against required fields."""
    missing: List[str] = []
    present: List[str] = []
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        val = payload.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field)
        else:
            present.append(field)
    total = len(SKILL_SPEC["inputsRequired"])
    score = round((len(present) / total) * 100, 1) if total else 100.0
    return {
        "skill": SKILL_SPEC["slug"],
        "ready": len(missing) == 0,
        "readinessPercent": score,
        "presentFields": present,
        "missingFields": missing,
    }


def render_runbook(payload: Dict[str, Any]) -> str:
    """Render structured Markdown runbook from supplied inputs."""
    lines = [
        f"# Runbook: [{SKILL_SPEC['id']}] {SKILL_SPEC['title']}",
        f"- Category: {SKILL_SPEC['category']}",
        "",
        "## Provided Inputs",
    ]
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        lines.append(f"- **{field}**: {payload.get(field, '<missing>')}")
    lines.append("")
    lines.append("## Workflow Steps")
    for idx, step in enumerate(SKILL_SPEC["workflowSteps"], start=1):
        lines.append(f"{idx}. **{step['stepTitle']}**")
        for act in step["actions"]:
            lines.append(f"   - {act}")
    lines.append("")
    lines.append("## Checklist")
    for chk in SKILL_SPEC["checklist"]:
        lines.append(f"- [ ] {chk}")
    return "\n".join(lines)


def export_markdown_report(payload: Dict[str, Any], out_path: Path) -> None:
    """Write a complete Markdown audit and checklist report to disk."""
    validation = validate_payload(payload)
    sections = [
        render_runbook(payload),
        "",
        "## Readiness Assessment",
        f"- Ready: {validation['ready']}",
        f"- Readiness Score: {validation['readinessPercent']}%",
        f"- Missing Fields: {', '.join(validation['missingFields']) or 'None'}",
        "",
        "## Key Rules & Guardrails",
    ]
    for rule in SKILL_SPEC["rules"]:
        sections.append(f"- {rule}")
    sections.append("")
    sections.append("## Common Pitfalls")
    for pitfall in SKILL_SPEC["pitfalls"]:
        sections.append(f"- {pitfall}")
    out_path.write_text("\n".join(sections) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=f"Runner for {SKILL_SPEC['slug']}")
    parser.add_argument("--info", action="store_true")
    parser.add_argument("--checklist", action="store_true")
    parser.add_argument("--template", metavar="FILE")
    parser.add_argument("--validate", metavar="FILE")
    parser.add_argument("--runbook", metavar="FILE")
    args = parser.parse_args()

    if args.template:
        out_path = Path(args.template)
        out_path.write_text(json.dumps(build_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote starter input template to {out_path}")
        return 0
    if args.validate:
        data = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        report = validate_payload(data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ready"] else 2
    if args.runbook:
        data = json.loads(Path(args.runbook).read_text(encoding="utf-8"))
        print(render_runbook(data))
        return 0
    if args.checklist:
        for idx, chk in enumerate(SKILL_SPEC["checklist"], start=1):
            print(f"{idx}. [ ] {chk}")
        return 0

    print(json.dumps({
        "id": SKILL_SPEC["id"],
        "slug": SKILL_SPEC["slug"],
        "title": SKILL_SPEC["title"],
        "category": SKILL_SPEC["category"],
        "requiredInputCount": len(SKILL_SPEC["inputsRequired"]),
        "workflowStepCount": len(SKILL_SPEC["workflowSteps"]),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
