<#
.SYNOPSIS
PowerShell runner for standalone skill repository fnt-ghn-ghtk-shipping-api.
#>
[CmdletBinding()]
param(
    [ValidateSet('Info', 'Checklist', 'Template', 'Validate', 'InstallLocal')]
    [string]$Mode = 'Info',
    [string]$Path = '',
    [string]$TargetDir = '.agents/skills/fnt-ghn-ghtk-shipping-api'
)

$ErrorActionPreference = 'Stop'
$SkillId = '406'
$SkillSlug = 'fnt-ghn-ghtk-shipping-api'
$RepoUrl = 'https://github.com/vbc-official/fnt-ghn-ghtk-shipping-api.git'

$RequiredInputs = @(
    @{ Field = 'Thông tin xác thực GHN / GHTK'; Detail = 'Token + ShopId (GHN) và API Token (GHTK) cho môi trường Sandbox/Staging và Production.' },
    @{ Field = 'Thông tin kho lấy hàng (Pick Address)'; Detail = 'Địa chỉ kho hàng, mã địa giới chuẩn theo từng hãng vận chuyển và số điện thoại người gửi.' },
    @{ Field = 'Thông số kiện hàng'; Detail = 'Tổng khối lượng (gram), kích thước (cm: dài, rộng, cao), giá trị khai giá (insurance_value) và số tiền thu hộ COD.' },
    @{ Field = 'Ánh xạ mã địa giới'; Detail = 'Bảng mapping giữa địa chỉ hệ thống nội bộ với ProvinceID/DistrictID/WardCode (GHN) và tên Tỉnh/Quận/Phường chuẩn (GHTK).' }
)
$Checklist = @(
    'ShippingGateway abstraction hỗ trợ GHN và GHTK (tính phí, tạo đơn, hủy đơn, lấy nhãn in).',
    'Job đồng bộ và cache danh mục địa giới hành chính GHN.',
    'Webhook handler cập nhật hành trình đơn hàng có kiểm tra state transition.',
    'Báo cáo đối soát COD dự kiến vs thực thu từ hãng vận chuyển.'
)

switch ($Mode) {
    'Info' {
        [PSCustomObject]@{
            Id = $SkillId
            Slug = $SkillSlug
            Title = 'Tích hợp API tính phí, tạo vận đơn và webhook trạng thái GHN / GHTK'
            Category = 'Tích hợp Web/App & Fintech Việt Nam'
            RequiredInputs = $RequiredInputs.Count
            ChecklistItems = $Checklist.Count
            CloneCommand = "git clone $RepoUrl $TargetDir"
        } | Format-List
    }
    'Checklist' {
        for ($i = 0; $i -lt $Checklist.Count; $i++) {
            Write-Output ("{0}. [ ] {1}" -f ($i + 1), $Checklist[$i])
        }
    }
    'Template' {
        $outPath = if ($Path) { $Path } else { "$SkillSlug-input.json" }
        $tpl = [ordered]@{}
        foreach ($item in $RequiredInputs) { $tpl[$item.Field] = '' }
        $tpl | ConvertTo-Json -Depth 4 | Set-Content -Path $outPath -Encoding UTF8
        Write-Output "Created template at $outPath"
    }
    'Validate' {
        if (-not $Path -or -not (Test-Path $Path)) { throw "Provide an existing JSON file via -Path." }
        $payload = Get-Content -Path $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        $missing = @()
        $present = @()
        foreach ($item in $RequiredInputs) {
            $f = $item.Field
            $val = $payload.$f
            if ($null -eq $val -or [string]::IsNullOrWhiteSpace([string]$val)) { $missing += $f } else { $present += $f }
        }
        [PSCustomObject]@{ Skill = $SkillSlug; Ready = ($missing.Count -eq 0); Present = $present; Missing = $missing } | ConvertTo-Json -Depth 4
        if ($missing.Count -gt 0) { exit 2 }
    }
    'InstallLocal' {
        git clone $RepoUrl $TargetDir
    }
}
