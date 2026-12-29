# Chạy Ollama riêng cho đồ án ở cổng 11435. Giữ cửa sổ này mở khi dùng; Ctrl+C để tắt.
# Chỉ muốn xem demo thì nhấp đúp CHAY_DEMO.bat, không cần file này.
#   start_llm.ps1        chạy bằng CPU: chậm (10-20 giây mỗi câu) nhưng đúng; mọi số trong báo cáo chạy theo cách này
#   start_llm.ps1 -Gpu   chạy bằng card đồ họa: nhanh hơn khoảng 10 lần; chỉ dùng khi chắc card không lỗi
param([switch]$Gpu)
. (Join-Path $PSScriptRoot "common.ps1")
$ollama = Find-Ollama
if (-not $ollama) { Write-Host "Chưa có Ollama. Nhấp đúp CHAY_DEMO.bat để cài, hoặc tải tại https://ollama.com"; exit 1 }
Set-LlmEnv (Get-ModelDir "qwen2.5:3b") $Gpu.IsPresent
Write-Host "Model: $env:OLLAMA_MODELS"
& $ollama serve
