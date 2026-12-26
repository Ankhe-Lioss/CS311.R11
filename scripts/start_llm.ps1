# Chạy Ollama riêng cho đồ án ở cổng 11435. Giữ cửa sổ này mở khi dùng; Ctrl+C để tắt.
# Model nằm trong thư mục .ollama: tìm ở repo trước, rồi tới các thư mục cha (để không phải tải lại).
$root = Split-Path $PSScriptRoot
$dir = $root
while ($dir -and -not (Test-Path (Join-Path $dir ".ollama"))) { $dir = Split-Path $dir }
if (-not $dir) { $dir = $root }
$env:OLLAMA_MODELS = Join-Path $dir ".ollama"
$env:OLLAMA_HOST = "127.0.0.1:11435"
$env:OLLAMA_CONTEXT_LENGTH = "8192"
Write-Host "Model: $env:OLLAMA_MODELS"
ollama serve
