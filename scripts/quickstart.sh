#!/usr/bin/env bash
set -euo pipefail

SKILL_ID="406"
SKILL_SLUG="fnt-ghn-ghtk-shipping-api"
REPO_URL="https://github.com/vbc-official/fnt-ghn-ghtk-shipping-api.git"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

show_help() {
  cat <<EOF
Usage: bash scripts/quickstart.sh [--info | --inputs | --checklist | --template FILE | --validate FILE | --install DIR]
Skill: [${SKILL_ID}] ${SKILL_SLUG}
EOF
}

show_info() {
  printf 'Skill ID: %s\n' "${SKILL_ID}"
  printf 'Slug:     %s\n' "${SKILL_SLUG}"
  printf 'Repo:     %s\n' "${REPO_URL}"
}

show_inputs() {
  printf 'Required inputs for %s:\n' "${SKILL_SLUG}"
  printf '  - %s: %s\n' "Thông tin xác thực GHN / GHTK" "Token + ShopId (GHN) và API Token (GHTK) cho môi trường Sandbox/Staging và Production."
  printf '  - %s: %s\n' "Thông tin kho lấy hàng (Pick Address)" "Địa chỉ kho hàng, mã địa giới chuẩn theo từng hãng vận chuyển và số điện thoại người gửi."
  printf '  - %s: %s\n' "Thông số kiện hàng" "Tổng khối lượng (gram), kích thước (cm: dài, rộng, cao), giá trị khai giá (insurance_value) và số tiền thu hộ COD."
  printf '  - %s: %s\n' "Ánh xạ mã địa giới" "Bảng mapping giữa địa chỉ hệ thống nội bộ với ProvinceID/DistrictID/WardCode (GHN) và tên Tỉnh/Quận/Phường chuẩn (GHTK)."
}

show_checklist() {
  printf 'Verification checklist for %s:\n' "${SKILL_SLUG}"
  printf '%s\n' "1. [ ] ShippingGateway abstraction hỗ trợ GHN và GHTK (tính phí, tạo đơn, hủy đơn, lấy nhãn in)."
  printf '%s\n' "2. [ ] Job đồng bộ và cache danh mục địa giới hành chính GHN."
  printf '%s\n' "3. [ ] Webhook handler cập nhật hành trình đơn hàng có kiểm tra state transition."
  printf '%s\n' "4. [ ] Báo cáo đối soát COD dự kiến vs thực thu từ hãng vận chuyển."
}

MODE="${1:---info}"
case "${MODE}" in
  --help|-h) show_help ;;
  --info) show_info ;;
  --inputs) show_inputs ;;
  --checklist) show_checklist ;;
  --template)
    OUT_FILE="${2:-input-template.json}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --template "${OUT_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --template "${OUT_FILE}"; fi
    ;;
  --validate)
    IN_FILE="${2:?Missing input JSON file path}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --validate "${IN_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --validate "${IN_FILE}"; fi
    ;;
  --install)
    TARGET_DIR="${2:-.agents/skills/${SKILL_SLUG}}"
    git clone "${REPO_URL}" "${TARGET_DIR}"
    ;;
  *)
    show_help
    exit 1
    ;;
esac
