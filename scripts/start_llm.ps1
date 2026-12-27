# Chạy Ollama riêng cho đồ án ở cổng 11435. Giữ cửa sổ này mở khi dùng; Ctrl+C để tắt.
#   start_llm.ps1        chạy bằng CPU: chậm (10-20 giây mỗi câu) nhưng đúng; mọi số trong báo cáo chạy theo cách này
#   start_llm.ps1 -Gpu   chạy bằng card đồ họa: nhanh hơn khoảng 10 lần; chỉ dùng khi chắc card không lỗi
param([switch]$Gpu)
# Model nằm trong thư mục .ollama: tìm ở repo trước, rồi tới các thư mục cha (để không phải tải lại).
$root = Split-Path $PSScriptRoot
$dir = $root
while ($dir -and -not (Test-Path (Join-Path $dir ".ollama"))) { $dir = Split-Path $dir }
if (-not $dir) { $dir = $root }
$env:OLLAMA_MODELS = Join-Path $dir ".ollama"
$env:OLLAMA_HOST = "127.0.0.1:11435"
$env:OLLAMA_CONTEXT_LENGTH = "5120"     # prompt dài nhất của thí nghiệm khoảng 4.300 token, câu trả lời tối đa 400
$env:OLLAMA_FLASH_ATTENTION = "1"
$env:LLAMA_ARG_CACHE_RAM = "256"       # mặc định 8 GB, làm máy 16 GB cạn bộ nhớ khi chạy lâu
if (-not $Gpu) {
    # Ngày 27/12/2026 card đồ họa của máy chạy thí nghiệm bị lỗi, cho ra câu trả lời vô nghĩa mà không báo gì.
    $env:OLLAMA_LLM_LIBRARY = "cpu"
    $env:CUDA_VISIBLE_DEVICES = "-1"
}
Write-Host "Model: $env:OLLAMA_MODELS"
ollama serve
