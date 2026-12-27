# Xem/lọc log của hệ thống quiz (quy mô BTL).
#
#   .\tools\logs.ps1                      # tail cả server.log + gui.log (realtime)
#   .\tools\logs.ps1 -Side server         # chỉ server
#   .\tools\logs.ps1 -Side gui            # chỉ GUI
#   .\tools\logs.ps1 -User student01      # lọc theo user (server)
#   .\tools\logs.ps1 -Pattern "WARN|ERROR" # lọc theo regex (cả hai phía)
#   .\tools\logs.ps1 -Fd 8                # theo dõi 1 kết nối TCP của server
#   .\tools\logs.ps1 -Tail 50 -NoFollow   # chỉ in 50 dòng cuối, không follow
#
# Khóa đối chiếu: fd= (1 kết nối TCP), user= (sau khi login), room=/rid.
# Mỗi "SEND ..." trong gui.log khớp "cmd=..." trong server.log theo timestamp.

param(
    [ValidateSet("server", "gui", "both")]
    [string]$Side = "both",
    [string]$User = "",
    [string]$Pattern = "",
    [int]$Fd = 0,
    [int]$Tail = 30,
    [switch]$NoFollow
)

$root = Split-Path -Parent $PSScriptRoot
$files = @()
if ($Side -ne "gui") { $files += Join-Path $root "logs\server.log" }
if ($Side -ne "server") { $files += Join-Path $root "logs\gui.log" }

if ($User) { $Pattern = "user=$User" }
elseif ($Fd -gt 0) { $Pattern = "fd=$Fd\b" }

foreach ($f in $files) {
    if (-not (Test-Path $f)) { Write-Warning "chưa có $f"; continue }
    Write-Host "`n===== $f =====" -ForegroundColor Cyan
    $content = Get-Content $f -Tail $Tail
    if ($Pattern) { $content = $content | Select-String -Pattern $Pattern | ForEach-Object { $_.Line } }
    $content
}

if (-not $NoFollow -and $files.Count -gt 0) {
    Write-Host "`n--- follow (Ctrl+C để dừng) ---" -ForegroundColor DarkGray
    Get-Content $files[0] -Wait -Tail 0
}
