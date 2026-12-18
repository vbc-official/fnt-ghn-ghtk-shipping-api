---
name: fnt-ghn-ghtk-shipping-api
description: >-
  Kích hoạt khi: Website thương mại điện tử cần tính phí vận chuyển theo thời gian thực tại bước Checkout dựa trên cân nặng, kích thước và địa chỉ nhận. Xây dựng lớp tích hợp vận chuyển đa nhà vận chuyển cho Giao Hàng Nhanh (GHN) và Giao Hàng Tiết Kiệm (GHTK), bao gồm tính phí ship động, tạo vận đơn COD, in phiếu giao hàng và đồng bộ trạng thái qua webhook. Đầu ra: ShippingGateway abstraction hỗ trợ GHN và GHTK (tính phí, tạo đơn, hủy đơn, lấy nhãn in).
---

# Tích hợp API tính phí, tạo vận đơn và webhook trạng thái GHN / GHTK

> **Nhóm chuyên môn:** Tích hợp Web/App & Fintech Việt Nam | **Repository:** `vbc-official/fnt-ghn-ghtk-shipping-api`

## 1. Khi nào kích hoạt
- Website thương mại điện tử cần tính phí vận chuyển theo thời gian thực tại bước Checkout dựa trên cân nặng, kích thước và địa chỉ nhận.
- Hệ thống quản lý đơn hàng (OMS) cần đẩy vận đơn tự động sang GHN hoặc GHTK, lấy mã vận đơn (tracking code) và thu hộ COD.
- Cần đồng bộ tự động hành trình đơn hàng (đã lấy hàng, đang giao, giao thành công, hoàn hàng) về hệ thống nội bộ.

## 2. Căn cứ pháp lý & Chuẩn nghiệp vụ
- Bộ API Giao Hàng Nhanh (GHN API v2): Master Data (tỉnh/huyện/xã), Calculate Fee, Create Order, Order Detail và Webhook.
- Bộ API Giao Hàng Tiết Kiệm (GHTK Services API): /services/shipment/fee, /services/shipment/order, /services/shipment/label và Webhook.
- Quy định về cân nặng quy đổi hàng cồng kềnh trong giao nhận: (Dài x Rộng x Cao) / 5000 (hoặc 6000 tùy gói dịch vụ).

## 3. Dữ liệu đầu vào cần thu thập
| Thông tin cần có | Mô tả & Yêu cầu cụ thể |
| :--- | :--- |
| **Thông tin xác thực GHN / GHTK** | Token + ShopId (GHN) và API Token (GHTK) cho môi trường Sandbox/Staging và Production. |
| **Thông tin kho lấy hàng (Pick Address)** | Địa chỉ kho hàng, mã địa giới chuẩn theo từng hãng vận chuyển và số điện thoại người gửi. |
| **Thông số kiện hàng** | Tổng khối lượng (gram), kích thước (cm: dài, rộng, cao), giá trị khai giá (insurance_value) và số tiền thu hộ COD. |
| **Ánh xạ mã địa giới** | Bảng mapping giữa địa chỉ hệ thống nội bộ với ProvinceID/DistrictID/WardCode (GHN) và tên Tỉnh/Quận/Phường chuẩn (GHTK). |

## 4. Quy trình thực hiện từng bước
### Bước 1: Đồng bộ danh mục địa giới và thiết lập bộ quy đổi trạng thái
  - Cache danh mục địa giới của GHN (Province, District, Ward) vào Redis/DB định kỳ để tránh gọi API liên tục lúc checkout.
  - Thiết kế bảng ánh xạ trạng thái thống nhất (ví dụ: ready_to_pick, picking, delivering, delivered, return, returned, cancel) từ mã trạng thái riêng của GHN và GHTK.

### Bước 2: Tính phí vận chuyển động và chọn gói dịch vụ tối ưu
  - Tính khối lượng tính cước = max(khối lượng thực, khối lượng quy đổi thể tích) trước khi gửi API tính phí.
  - Gọi API available-services và fee (GHN) hoặc /services/shipment/fee (GHTK) với timeout ngắn (<= 2.5s) và có cơ chế fallback bảng giá cố định nếu API hãng chậm.

### Bước 3: Tạo vận đơn và xử lý lưu mã tracking
  - Kiểm tra điều kiện hợp lệ: COD không vượt quá giới hạn cho phép, thông tin người nhận đầy đủ, sản phẩm có khối lượng > 0.
  - Gửi yêu cầu tạo vận đơn kèm client_order_code / id đơn nội bộ để chống tạo trùng vận đơn khi retry; lưu order_code / label và phí ship dự kiến.

### Bước 4: In nhãn vận đơn và xử lý hủy/chỉnh sửa đơn
  - Tích hợp API lấy token in phiếu (GHN a5/80x80) hoặc tải PDF nhãn (GHTK) để kho in hàng loạt.
  - Chỉ cho phép hủy vận đơn qua API khi trạng thái còn ở giai đoạn chờ lấy hàng (ready_to_pick / chưa nhập kho).

### Bước 5: Tiếp nhận Webhook hành trình và đối soát COD
  - Xác thực webhook từ GHN/GHTK, kiểm tra thứ tự trạng thái hợp lệ (không cho phép trạng thái cũ ghi đè trạng thái mới hơn).
  - Khi nhận trạng thái Giao thành công (delivered) hoặc Đã hoàn hàng (returned), cập nhật trạng thái đơn và ghi nhận công nợ COD cần đối soát với hãng vận chuyển.

## 5. Công thức & Quy tắc kiểm soát
- Khối lượng quy đổi (gram) = Math.ceil((length_cm * width_cm * height_cm) / 5000 * 1000) đối với GHN.
- Phí vận chuyển hiển thị cho khách = Fee trả về từ hãng + Phụ phí bảo hiểm (nếu có) - Hỗ trợ phí ship (nếu shop trợ giá).
- Mỗi request tạo vận đơn phải gắn client_order_code duy nhất để tránh tạo 2 vận đơn cho 1 đơn hàng khi mạng lỗi.

## 6. Lỗi thường gặp & Checklist nghiệm thu
### Lỗi thực tế cần tránh
- [!] Không mapping đúng mã Phường/Xã của GHN dẫn đến lỗi 'WardCode invalid' hoặc tính sai tuyến giao hàng.
- [!] Gọi API tính phí của 3-4 hãng cùng lúc một cách tuần tự khiến trang Checkout bị đơ 5-8 giây.
- [!] Không xử lý trường hợp webhook giao hàng gửi lộn xộn thứ tự thời gian (out-of-order) làm đơn đã giao thành công bị nhảy ngược về đang giao.

### Checklist đầu ra bắt buộc
- [ ] ShippingGateway abstraction hỗ trợ GHN và GHTK (tính phí, tạo đơn, hủy đơn, lấy nhãn in).
- [ ] Job đồng bộ và cache danh mục địa giới hành chính GHN.
- [ ] Webhook handler cập nhật hành trình đơn hàng có kiểm tra state transition.
- [ ] Báo cáo đối soát COD dự kiến vs thực thu từ hãng vận chuyển.
