import fs from "node:fs";
import path from "node:path";

export interface SkillInputSpec {
  field: string;
  detail: string;
}

export interface WorkflowStepSpec {
  stepTitle: string;
  actions: string[];
}

export interface SkillSpecification {
  id: string;
  slug: string;
  title: string;
  description: string;
  category: string;
  language: string;
  inputsRequired: SkillInputSpec[];
  workflowSteps: WorkflowStepSpec[];
  rules: string[];
  pitfalls: string[];
  checklist: string[];
}

export interface ValidationSummary {
  slug: string;
  ready: boolean;
  readinessPercent: number;
  presentFields: string[];
  missingFields: string[];
}

export const SKILL_SPEC: SkillSpecification = {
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
};

export function createInputTemplate(): Record<string, string> {
  const template: Record<string, string> = {};
  for (const item of SKILL_SPEC.inputsRequired) {
    template[item.field] = "";
  }
  return template;
}

export function validateSkillInput(payload: Record<string, unknown>): ValidationSummary {
  const presentFields: string[] = [];
  const missingFields: string[] = [];
  for (const item of SKILL_SPEC.inputsRequired) {
    const raw = payload[item.field];
    const hasValue = raw !== undefined && raw !== null && String(raw).trim().length > 0;
    if (hasValue) presentFields.push(item.field);
    else missingFields.push(item.field);
  }
  const total = SKILL_SPEC.inputsRequired.length;
  const readinessPercent = total > 0 ? Math.round((presentFields.length / total) * 1000) / 10 : 100;
  return { slug: SKILL_SPEC.slug, ready: missingFields.length === 0, readinessPercent, presentFields, missingFields };
}

function runCli(): void {
  const args = process.argv.slice(2);
  if (args.includes("--checklist")) {
    console.log(SKILL_SPEC.checklist.map((item, idx) => `${idx + 1}. [ ] ${item}`).join("\n"));
    return;
  }
  const tplIdx = args.indexOf("--template");
  if (tplIdx !== -1 && args[tplIdx + 1]) {
    const outPath = path.resolve(args[tplIdx + 1]);
    fs.writeFileSync(outPath, JSON.stringify(createInputTemplate(), null, 2) + "\n", "utf8");
    console.log("Wrote template:", outPath);
    return;
  }
  const valIdx = args.indexOf("--validate");
  if (valIdx !== -1 && args[valIdx + 1]) {
    const parsed = JSON.parse(fs.readFileSync(path.resolve(args[valIdx + 1]), "utf8")) as Record<string, unknown>;
    const result = validateSkillInput(parsed);
    console.log(JSON.stringify(result, null, 2));
    if (!result.ready) process.exitCode = 2;
    return;
  }
  console.log(JSON.stringify({
    id: SKILL_SPEC.id,
    slug: SKILL_SPEC.slug,
    title: SKILL_SPEC.title,
    category: SKILL_SPEC.category,
    inputs: SKILL_SPEC.inputsRequired.map((x) => x.field),
  }, null, 2));
}

if (process.argv[1] && process.argv[1].endsWith("skill_runner.ts")) {
  runCli();
}
