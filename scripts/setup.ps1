# Cài những gì còn thiếu rồi mở demo. launcher.ps1 gọi file này; cũng chạy được một mình:
#   powershell -ExecutionPolicy Bypass -File scripts\setup.ps1 -Model qwen2.5:3b [-Gpu]
#   powershell -ExecutionPolicy Bypass -File scripts\setup.ps1 -Replay      chỉ xem kết quả đã lưu, không cần model
#   powershell -ExecutionPolicy Bypass -File scripts\setup.ps1 -Stop        tắt những gì file này đã mở
# Không cần quyền quản trị. Mọi thứ nằm trong .venv, .tools, .ollama của repo, trừ model embedding (kho của Hugging Face).
param([string]$Model = "qwen2.5:3b", [switch]$Gpu, [switch]$Replay, [switch]$Stop, [string]$Log)
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
. (Join-Path $PSScriptRoot "common.ps1")
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

# Phiên bản cố định, có mã SHA-256 để phát hiện file hỏng hoặc bị thay.
$UvZip = @{ Url = "https://github.com/astral-sh/uv/releases/download/0.13.9/uv-x86_64-pc-windows-msvc.zip"
    Sha = "edd61f7f5728a56cc62455386661860bdfc7bab65872f39b0c25bdcc1d8e1beb"; Mb = 15 }
$OllamaZip = @{ Url = "https://github.com/ollama/ollama/releases/download/v0.40.16/ollama-windows-amd64.zip"
    Sha = "50fcf5ad54277f2fa5d173ebfc93bcb017adbc0c9ef2314daabc96ca9e6aa64e"; Mb = 1618 }

function Say($text) {
    # Dòng bắt đầu bằng STEP, PCT, READY, ERROR được launcher.ps1 đọc để cập nhật giao diện.
    Write-Host $text
    if ($Log) {
        for ($i = 0; $i -lt 20; $i++) {
            try { [IO.File]::AppendAllText($Log, "$text`r`n", [Text.UTF8Encoding]::new($false)); break } catch { Start-Sleep -Milliseconds 50 }
        }
    }
}

function Invoke-Tool($exe, $arguments, $name, $dir = $Root) {
    # Chạy ẩn một chương trình, ghi lại output, báo lỗi kèm vài dòng cuối nếu thất bại.
    $out = Join-Path $Tools "logs\$name"
    $p = Start-Process -FilePath $exe -ArgumentList $arguments -WorkingDirectory $dir -WindowStyle Hidden -PassThru -RedirectStandardOutput "$out.out.log" -RedirectStandardError "$out.err.log"
    $null = $p.Handle      # giữ handle, nếu không ExitCode sẽ trống
    $p.WaitForExit()
    if ($p.ExitCode) { throw "$name thất bại (mã $($p.ExitCode)).`r`n" + ((Get-Content -LiteralPath "$out.err.log" -Tail 6 -Encoding UTF8) -join "`r`n") }
}

function Get-Zip($pkg, $name) {
    # Tải (nối tiếp được nếu lần trước đứt mạng), kiểm mã SHA-256, giải nén vào .tools\<name>.
    $zip = Join-Path $Tools "$name.zip"
    $size = $pkg.Mb
    $have = { (Test-Path -LiteralPath $zip) -and (Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -eq $pkg.Sha }
    if (-not (& $have)) {
        $p = Start-Process -FilePath "$env:SystemRoot\System32\curl.exe" -ArgumentList "-fsSL --retry 5 --retry-delay 3 -C - -o $name.zip $($pkg.Url)" -WorkingDirectory $Tools -WindowStyle Hidden -PassThru
        $null = $p.Handle
        while (-not $p.WaitForExit(700)) {
            if (Test-Path -LiteralPath $zip) {
                $mb = [int]((Get-Item -LiteralPath $zip).Length / 1MB * 1.048576)
                Say ("PCT {0} Đang tải {1}: {2} / {3} MB" -f [math]::Min(99, [int](100 * $mb / $size)), $name, $mb, $size)
            }
        }
        if (-not (& $have)) {
            if ($p.ExitCode) { throw "Tải $name bị ngắt (curl mã $($p.ExitCode)). Kiểm tra mạng rồi bấm lại, phần đã tải được giữ lại." }
            Remove-Item -LiteralPath $zip -Force
            throw "File $name tải về không đúng mã kiểm tra nên đã bị xóa. Hãy bấm lại."
        }
    }
    Say "PCT -1 Đang giải nén $name"
    $dir = Join-Path $Tools $name
    if (Test-Path -LiteralPath $dir) { Remove-Item -LiteralPath $dir -Recurse -Force }
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [IO.Compression.ZipFile]::ExtractToDirectory($zip, "$dir.tmp")
    Move-Item -LiteralPath "$dir.tmp" -Destination $dir
    Remove-Item -LiteralPath $zip -Force
}

function Test-Python($exe, $modules) {
    if (-not (Test-Path -LiteralPath $exe)) { return $false }
    $code = "import sys,importlib.util as u;sys.exit(sys.version_info<(3,10) or any(u.find_spec(m) is None for m in '$modules'.split()))"
    $p = Start-Process -FilePath $exe -ArgumentList "-c `"$code`"" -WindowStyle Hidden -PassThru
    $null = $p.Handle
    $p.WaitForExit()
    $p.ExitCode -eq 0
}

function Get-Python($modules) {
    # Dùng .venv có sẵn ở repo hoặc thư mục cha nếu đủ thư viện; không thì tạo .venv trong repo.
    $found = Find-Up ".venv"
    if ($found -and (Test-Python (Join-Path $found "Scripts\python.exe") $modules)) { return (Join-Path $found "Scripts\python.exe") }
    $longPaths = (Get-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem" -ErrorAction SilentlyContinue).LongPathsEnabled
    if ($Root.Length -gt 105 -and $longPaths -ne 1) { throw "Đường dẫn thư mục quá dài ($($Root.Length) ký tự). Chuyển thư mục về chỗ ngắn hơn, ví dụ C:\CS311, rồi chạy lại." }
    $uv = (Get-Command uv.exe -ErrorAction SilentlyContinue).Source
    if (-not $uv) {
        $uv = Join-Path $Tools "uv\uv.exe"
        if (-not (Test-Path -LiteralPath $uv)) { Get-Zip $UvZip "uv" }
    }
    $py = Join-Path $Root ".venv\Scripts\python.exe"
    if (-not (Test-Python $py "")) {
        Say "PCT -1 Đang chuẩn bị Python 3.12"
        Invoke-Tool $uv "venv --clear --python 3.12 .venv" "python"
    }
    if ($modules) {
        Say "PCT -1 Đang tải thư viện Python (khoảng 300 MB, có thể tới 5 phút)"
        Invoke-Tool $uv "pip install --python .venv\Scripts\python.exe -r requirements.lock.txt" "thu-vien"
    }
    $py
}

function Get-LlmModel {
    # Tải model qua API của Ollama. Ollama tự nối tiếp phần đã tải.
    $body = [Text.Encoding]::UTF8.GetBytes((ConvertTo-Json @{ model = $Model }))
    for ($try = 1; ; $try++) {
        try {
            $r = [Net.WebRequest]::Create("http://$LlmHost/api/pull")
            $r.Proxy = $null; $r.Method = "POST"; $r.ContentType = "application/json"; $r.Timeout = 60000; $r.ReadWriteTimeout = 300000
            $s = $r.GetRequestStream(); $s.Write($body, 0, $body.Length); $s.Close()
            $reader = [IO.StreamReader]::new($r.GetResponse().GetResponseStream())
            $done = @{}; $total = @{}; $last = [datetime]::MinValue; $ok = $false
            while ($null -ne ($line = $reader.ReadLine())) {
                $m = $line | ConvertFrom-Json
                if ($m.error) { throw $m.error }
                if ($m.status -eq "success") { $ok = $true }
                if ($m.total) {
                    $total[$m.digest] = $m.total; $done[$m.digest] = [long]$m.completed
                    if (([datetime]::Now - $last).TotalMilliseconds -gt 700) {
                        $last = [datetime]::Now
                        $d = ($done.Values | Measure-Object -Sum).Sum; $t = ($total.Values | Measure-Object -Sum).Sum
                        Say ("PCT {0} Đang tải {1}: {2:N0} / {3:N0} MB" -f [math]::Min(99, [int](100 * $d / $t)), $Model, ($d / 1e6), ($t / 1e6))
                    }
                }
            }
            $reader.Close()
            if ($ok) { return }
            throw "kết nối bị ngắt"
        } catch {
            if ($try -ge 4) { throw "Không tải được model $Model`: $($_.Exception.Message). Kiểm tra mạng rồi bấm lại, phần đã tải được giữ lại." }
            Say "PCT -1 Mạng lỗi, thử lại lần $try"
            Start-Sleep -Seconds 5
        }
    }
}

function Wait-Url($url, $process, $seconds, $what, $logName) {
    $end = [datetime]::Now.AddSeconds($seconds)
    while (-not (Test-Url $url)) {
        if ($process.HasExited -or [datetime]::Now -gt $end) {
            $tail = (Get-Content -LiteralPath (Join-Path $Tools "logs\$logName.err.log") -Tail 6 -Encoding UTF8 -ErrorAction SilentlyContinue) -join "`r`n"
            throw "$what không khởi động được.`r`n$tail"
        }
        Start-Sleep -Milliseconds 500
    }
}

function Start-Hidden($exe, $arguments, $name) {
    $out = Join-Path $Tools "logs\$name"
    $p = Start-Process -FilePath $exe -ArgumentList $arguments -WorkingDirectory $Root -WindowStyle Hidden -PassThru -RedirectStandardOutput "$out.out.log" -RedirectStandardError "$out.err.log"
    $null = $p.Handle
    Save-Run $p
    $p
}

try {
    New-Item -ItemType Directory -Force (Join-Path $Tools "logs") | Out-Null
    Stop-Run
    if ($Stop) { Say "Đã tắt."; exit 0 }
    if (-not [Environment]::Is64BitOperatingSystem) { throw "Cần Windows 64-bit." }
    if (Test-Url $DemoUrl) { throw "Cổng 8311 đang được dùng, có lẽ demo đã mở ở cửa sổ khác. Đóng cửa sổ đó rồi bấm lại." }

    if ($Replay) {
        Say "STEP 1/2 Chuẩn bị Python"
        $py = Get-Python ""
        Say "STEP 2/2 Mở demo"
        $p = Start-Hidden $py "app/server.py --replay" "demo"
        Wait-Url $DemoUrl $p 60 "Trang demo" "demo"
        Say "READY Kết quả đã lưu, không dùng model"
        exit 0
    }

    # Kiểm tra dung lượng trước, để không tải dở rồi mới báo đầy ổ.
    $info = $Models | Where-Object Id -eq $Model
    $need = 2
    if (-not (Test-Model $Model)) { $need += $(if ($info) { $info.Size } else { 3 }) }
    if (-not (Find-Ollama)) { $need += 5 }
    if (-not (Find-Up ".venv")) { $need += 2 }
    $free = [IO.DriveInfo]::new([IO.Path]::GetPathRoot($Root)).AvailableFreeSpace / 1e9
    if ($free -lt $need) { throw ("Ổ đĩa còn trống {0:N1} GB, cần khoảng {1:N1} GB." -f $free, $need) }

    Say "STEP 1/5 Python và thư viện"
    $py = Get-Python "numpy rank_bm25 sentence_transformers torch pypdfium2 openai keyring sklearn"

    Say "STEP 2/5 Ollama (chương trình chạy model)"
    $ollama = Find-Ollama
    if (-not $ollama) { Get-Zip $OllamaZip "ollama"; $ollama = Find-Ollama }
    $device = if ($Gpu) { "GPU" } else { "CPU" }
    if (Test-Url "http://$LlmHost/api/version") {
        Say "Dùng máy chủ model đang chạy sẵn ở cổng 11435; lựa chọn CPU/GPU ở đây không có tác dụng."
    } else {
        $dir = Get-ModelDir $Model
        New-Item -ItemType Directory -Force $dir | Out-Null
        Set-LlmEnv $dir $Gpu.IsPresent
        $p = Start-Hidden $ollama "serve" "ollama"
        Wait-Url "http://$LlmHost/api/version" $p 60 "Ollama" "ollama"
    }

    Say "STEP 3/5 Model $Model"
    $tags = Invoke-RestMethod "http://$LlmHost/api/tags"
    if ($tags.models.name -notcontains $Model) { Get-LlmModel }

    Say "STEP 4/5 Nạp model vào bộ nhớ"
    try {
        $null = Invoke-RestMethod "http://$LlmHost/api/generate" -Method Post -ContentType "application/json" -Body (ConvertTo-Json @{ model = $Model }) -TimeoutSec 300
    } catch { throw "Không nạp được $Model, thường do thiếu RAM. Đóng bớt chương trình hoặc chọn model nhẹ hơn.`r`n$($_.Exception.Message)" }
    $ps = (Invoke-RestMethod "http://$LlmHost/api/ps").models | Where-Object name -eq $Model | Select-Object -First 1
    if ($ps) {
        $share = [int](100 * $ps.size_vram / $ps.size)
        $device = if ($share -ge 99) { "GPU" } elseif ($share -gt 0) { "GPU $share%, còn lại CPU" } else { "CPU" }
        if ($Gpu -and $share -eq 0) { Say "Ollama không dùng được card đồ họa nên đang chạy bằng CPU." }
    }

    Say "STEP 5/5 Mở demo"
    $hub = if ($env:HF_HUB_CACHE) { $env:HF_HUB_CACHE } elseif ($env:HF_HOME) { Join-Path $env:HF_HOME "hub" } else { Join-Path $env:USERPROFILE ".cache\huggingface\hub" }
    if (Test-Path (Join-Path $hub "models--intfloat--multilingual-e5-small\snapshots\*\model.safetensors")) {
        $env:HF_HUB_OFFLINE = "1"      # đã có model embedding: không phụ thuộc mạng khi trình bày
    } else { Say "PCT -1 Lần đầu: đang tải model embedding (khoảng 0,5 GB) và lập chỉ mục" }
    $env:RAG_PROVIDER = "local"; $env:RAG_MODEL = $Model; $env:PYTHONIOENCODING = "utf-8"
    $p = Start-Hidden $py "app/server.py" "demo"
    Wait-Url $DemoUrl $p 1800 "Trang demo" "demo"
    Say "READY $Model · $device"
} catch {
    Stop-Run
    Say "ERROR $($_.Exception.Message)"
    exit 1
}
