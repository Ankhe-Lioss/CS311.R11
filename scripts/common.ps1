# Hàm dùng chung cho start_llm.ps1, setup.ps1 và launcher.ps1 (Windows PowerShell 5.1).
$Root = Split-Path $PSScriptRoot
$Tools = Join-Path $Root ".tools"          # mọi thứ trình cài đặt tải về; xóa thư mục này là gỡ sạch
$RunFile = Join-Path $Tools "run.json"     # các tiến trình do trình cài đặt mở, để tắt đúng cái của mình
$LlmHost = "127.0.0.1:11435"
$DemoUrl = "http://127.0.0.1:8311"

# Dung lượng tải (GB) lấy từ registry của Ollama. Ram: mức RAM máy nên có.
$Models = @(
    [pscustomobject]@{ Id = "qwen2.5:3b";   Size = 1.9; Ram = 8;  Note = "khuyên dùng, model chính của báo cáo" }
    [pscustomobject]@{ Id = "llama3.2:3b";  Size = 2.0; Ram = 8;  Note = "model thứ hai của báo cáo" }
    [pscustomobject]@{ Id = "qwen2.5:1.5b"; Size = 1.0; Ram = 6;  Note = "nhẹ, cho máy yếu; không bị lừa ở nút 2" }
    [pscustomobject]@{ Id = "qwen2.5:7b";   Size = 4.7; Ram = 16; Note = "nặng và chậm; không có trong báo cáo" }
)

function Find-Up($name) {
    # Tìm $name ở repo rồi tới các thư mục cha, để không phải cài hay tải lại.
    $dir = $Root
    while ($dir) {
        $p = Join-Path $dir $name
        if (Test-Path -LiteralPath $p) { return $p }
        $dir = Split-Path $dir
    }
}

function Get-ModelDirs {
    # Các kho model có thể đã có trên máy. Thư mục .ollama trong hồ sơ người dùng để model ở thư mục con 'models'.
    $all = @($env:OLLAMA_MODELS, (Find-Up ".ollama"), (Join-Path $env:USERPROFILE ".ollama")) | Where-Object { $_ }
    foreach ($d in $all) {
        $sub = Join-Path $d "models"
        if (Test-Path -LiteralPath $sub) { $sub } elseif (Test-Path -LiteralPath (Join-Path $d "manifests")) { $d }
    }
}

function Get-ModelDir($model) {
    # Kho đã có sẵn $model; nếu chưa kho nào có thì dùng thư mục .ollama của repo.
    $rel = "manifests\registry.ollama.ai\library\" + $model.Replace(":", "\")
    foreach ($d in Get-ModelDirs) { if (Test-Path -LiteralPath (Join-Path $d $rel)) { return $d } }
    Join-Path $Root ".ollama"
}

function Test-Model($model) {
    Test-Path -LiteralPath (Join-Path (Get-ModelDir $model) ("manifests\registry.ollama.ai\library\" + $model.Replace(":", "\")))
}

function Find-Ollama {
    $c = Get-Command ollama.exe -ErrorAction SilentlyContinue
    $all = @((Join-Path $Tools "ollama\ollama.exe"), (Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"))
    if ($c) { $all = @($c.Source) + $all }
    $all | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
}

function Set-LlmEnv($dir, [bool]$gpu) {
    $env:OLLAMA_MODELS = $dir
    $env:OLLAMA_HOST = $LlmHost
    $env:OLLAMA_CONTEXT_LENGTH = "5120"     # prompt dài nhất của thí nghiệm khoảng 4.300 token, câu trả lời tối đa 400
    $env:OLLAMA_FLASH_ATTENTION = "1"
    $env:OLLAMA_KEEP_ALIVE = "2h"           # mặc định 5 phút là gỡ model, câu hỏi sau đó phải chờ nạp lại
    $env:OLLAMA_NOPRUNE = "1"               # không dọn kho model dùng chung với Ollama có sẵn trên máy
    $env:LLAMA_ARG_CACHE_RAM = "256"        # mặc định 8 GB, làm máy 16 GB cạn bộ nhớ khi chạy lâu
    if ($gpu) {
        Remove-Item Env:OLLAMA_LLM_LIBRARY, Env:CUDA_VISIBLE_DEVICES -ErrorAction SilentlyContinue
    } else {
        # Ngày 27/12/2026 card đồ họa của máy chạy thí nghiệm bị lỗi, cho ra câu trả lời vô nghĩa mà không báo gì.
        $env:OLLAMA_LLM_LIBRARY = "cpu"
        $env:CUDA_VISIBLE_DEVICES = "-1"
    }
}

function Test-Url($url) {
    try { $r = [Net.WebRequest]::Create($url); $r.Proxy = $null; $r.Timeout = 2000; $r.GetResponse().Close(); $true } catch { $false }
}

function Save-Run($process) {
    $list = @(Read-Run) + [pscustomobject]@{ id = $process.Id; start = $process.StartTime.ToFileTimeUtc() }
    ConvertTo-Json @($list | Where-Object { $_ }) | Set-Content -LiteralPath $RunFile -Encoding UTF8
}

function Read-Run {
    if (Test-Path -LiteralPath $RunFile) { (Get-Content -LiteralPath $RunFile -Raw -Encoding UTF8 | ConvertFrom-Json) | ForEach-Object { $_ } }
}

function Stop-Run {
    # So cả giờ khởi động: Windows có thể cấp lại số hiệu cũ cho chương trình khác.
    foreach ($r in @(Read-Run)) {
        $p = Get-Process -Id $r.id -ErrorAction SilentlyContinue
        if ($p -and $p.StartTime.ToFileTimeUtc() -eq $r.start) { taskkill.exe /PID $r.id /T /F | Out-Null }
    }
    if (Test-Path -LiteralPath $RunFile) { Remove-Item -LiteralPath $RunFile -Force }
}
