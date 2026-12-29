# Hộp thoại chọn model, chọn CPU/GPU, cài đặt và mở demo. Nhấp đúp CHAY_DEMO.bat để chạy.
# Việc cài đặt do setup.ps1 làm ở tiến trình riêng, nên cửa sổ này không bị treo.
param([string]$Shot)      # chỉ để kiểm tra giao diện: chụp cửa sổ ra file rồi thoát
. (Join-Path $PSScriptRoot "common.ps1")
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
$log = Join-Path $Tools "logs\setup.log"
$state = @{ Worker = $null; Pos = 0; Began = $null; Text = "" }

$ram = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB)
$card = (Get-CimInstance Win32_VideoController | Where-Object Name -match "NVIDIA" | Select-Object -First 1).Name

$form = New-Object Windows.Forms.Form -Property @{ Text = "ViRAG Shield - Cài đặt và chạy demo"; ClientSize = "600,590"; StartPosition = "CenterScreen"
    FormBorderStyle = "FixedSingle"; MaximizeBox = $false; Font = New-Object Drawing.Font("Segoe UI", 10); BackColor = "White" }
$form.SuspendLayout()

function Add-Control($parent, $type, $x, $y, $w, $h, $text) {
    $c = New-Object "Windows.Forms.$type" -Property @{ Left = $x; Top = $y; Width = $w; Height = $h; Text = $text }
    $parent.Controls.Add($c)
    $c
}

$gModel = Add-Control $form GroupBox 16 10 568 192 "1. Chọn model (máy này có $ram GB RAM)"
$radios = @(); $y = 28
foreach ($m in $Models) {
    $r = Add-Control $gModel RadioButton 14 $y 545 22 ""
    $r.Tag = $m
    $radios += $r
    $y += 38
}
$radios[0].Checked = $true

function Update-Models {
    foreach ($r in $radios) {
        $m = $r.Tag
        $have = if (Test-Model $m.Id) { "đã có trên máy" } else { "tải {0:N1} GB" -f $m.Size }
        $warn = if ($ram -lt $m.Ram - 1) { " (cần $($m.Ram) GB RAM)" } else { "" }
        $r.Text = "$($m.Id)  -  $have$warn  -  $($m.Note)"
    }
}
Update-Models

$gDevice = Add-Control $form GroupBox 16 210 568 118 "2. Chạy bằng"
$cpu = Add-Control $gDevice RadioButton 14 26 545 22 "CPU  -  máy nào cũng chạy được, khoảng 15-30 giây mỗi câu (khuyên dùng)"
$gpuText = if ($card) { "GPU  -  $card, nhanh hơn, cần khoảng 3 GB VRAM cho model 3B" } else { "GPU  -  không tìm thấy card NVIDIA trên máy này" }
$gpu = Add-Control $gDevice RadioButton 14 52 545 22 $gpuText
$gpu.Enabled = [bool]$card
$cpu.Checked = $true
$hint = Add-Control $gDevice Label 32 76 527 36 "Card cũ hoặc lỗi có thể cho câu trả lời vô nghĩa mà không báo lỗi. Số liệu trong báo cáo đều đo bằng CPU."
$hint.ForeColor = "DimGray"; $hint.Font = New-Object Drawing.Font("Segoe UI", 9)

$go = Add-Control $form Button 16 340 200 38 "Cài đặt và chạy"
$go.BackColor = [Drawing.Color]::FromArgb(11, 92, 173); $go.ForeColor = "White"; $go.FlatStyle = "Flat"
$replay = Add-Control $form Button 224 340 236 38 "Xem kết quả đã lưu (tải ít)"
$stop = Add-Control $form Button 468 340 116 38 "Dừng"
$stop.Enabled = $false
$tip = New-Object Windows.Forms.ToolTip
$tip.SetToolTip($replay, "Phát lại bốn bước demo đã chạy sẵn. Không cần Ollama, model hay GPU.")

$status = Add-Control $form Label 16 390 568 24 "Bấm Cài đặt và chạy. Phần nào đã có trên máy sẽ được dùng lại."
$bar = Add-Control $form ProgressBar 16 416 568 14 ""
$box = Add-Control $form TextBox 16 440 568 104 ""
$box.Multiline = $true; $box.ReadOnly = $true; $box.ScrollBars = "Vertical"; $box.Font = New-Object Drawing.Font("Consolas", 9); $box.BackColor = "WhiteSmoke"
$open = Add-Control $form LinkLabel 16 554 300 22 "Mở lại trang demo"
$open.Visible = $false
$open.Add_LinkClicked({ Start-Process $DemoUrl })

function Set-Busy($busy, $running) {
    foreach ($c in $gModel, $gDevice, $go, $replay) { $c.Enabled = -not ($busy -or $running) }
    $stop.Enabled = $busy -or $running
    $open.Visible = $running
    if (-not $busy) { $bar.Style = "Continuous"; $bar.Value = if ($running) { 100 } else { 0 }; $state.Began = $null }
}

function Stop-All {
    if ($state.Worker -and -not $state.Worker.HasExited) { taskkill.exe /PID $state.Worker.Id /T /F | Out-Null }
    $state.Worker = $null
    Stop-Run
}

function Start-Work($extra) {
    New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
    [IO.File]::WriteAllText($log, "")
    $state.Pos = 0; $state.Began = [datetime]::Now; $state.Text = "Đang chuẩn bị"
    $box.Clear(); $status.ForeColor = "Black"
    Set-Busy $true $false
    $bar.Style = "Marquee"
    $state.Worker = Start-Process powershell.exe -WindowStyle Hidden -PassThru -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSScriptRoot\setup.ps1`" -Log `"$log`" $extra"
    $null = $state.Worker.Handle
}

function Read-Log {
    $fs = [IO.File]::Open($log, "Open", "Read", "ReadWrite")
    try {
        $null = $fs.Seek($state.Pos, "Begin")
        $text = [IO.StreamReader]::new($fs, [Text.Encoding]::UTF8).ReadToEnd()
    } finally { $fs.Dispose() }
    $end = $text.LastIndexOf("`n") + 1          # chỉ xử lý dòng đã ghi xong
    if (-not $end) { return }
    $text = $text.Substring(0, $end)
    $state.Pos += [Text.Encoding]::UTF8.GetByteCount($text)
    foreach ($line in $text -split "`r?`n" | Where-Object { $_ }) {
        if ($line -match "^PCT (-?\d+) (.*)") {
            $state.Text = $Matches[2]
            if ([int]$Matches[1] -lt 0) { $bar.Style = "Marquee" } else { $bar.Style = "Continuous"; $bar.Value = [int]$Matches[1] }
        } elseif ($line -match "^STEP (\S+) (.*)") {
            $state.Text = "Bước $($Matches[1]): $($Matches[2])"; $bar.Style = "Marquee"
            $box.AppendText("$($state.Text)`r`n")
        } elseif ($line -match "^READY (.*)") {
            Set-Busy $false $true
            Update-Models
            $status.ForeColor = "DarkGreen"
            $status.Text = "Đang chạy: $($Matches[1]). Giữ cửa sổ này mở."
            $box.AppendText("Đã mở $DemoUrl`r`nTrên trang: bấm nút 1-4 để điền nội dung, rồi bấm Hỏi.`r`n")
            Start-Process $DemoUrl
        } elseif ($line -match "^ERROR (.*)") {
            Set-Busy $false $false
            $status.ForeColor = "Firebrick"; $status.Text = "Chưa chạy được. Xem lý do bên dưới."
            $box.AppendText("$($Matches[1])`r`n")
        } else { $box.AppendText("$line`r`n") }
    }
}

$timer = New-Object Windows.Forms.Timer -Property @{ Interval = 400 }
$timer.Add_Tick({
    if (-not $state.Worker) { return }
    $dead = $state.Worker.HasExited             # đọc trước khi đọc log, để không bỏ sót dòng cuối
    try { Read-Log } catch { return }
    if ($state.Began) {
        $status.Text = "$($state.Text)  ({0:mm\:ss})" -f ([datetime]::Now - $state.Began)
        if ($dead) {
            Set-Busy $false $false
            $status.ForeColor = "Firebrick"; $status.Text = "Trình cài đặt dừng đột ngột. Bấm lại để tiếp tục."
        }
    }
    if ($dead) { $state.Worker = $null }
})
$timer.Start()

$go.Add_Click({
    $m = ($radios | Where-Object Checked).Tag
    if ($gpu.Checked) {
        $answer = [Windows.Forms.MessageBox]::Show("Chạy bằng card đồ họa? Nếu câu trả lời vô nghĩa, hãy bấm Dừng rồi chọn CPU.", "Dùng GPU", "OKCancel", "Warning")
        if ($answer -ne "OK") { return }
        Start-Work "-Model $($m.Id) -Gpu"
    } else { Start-Work "-Model $($m.Id)" }
})
$replay.Add_Click({ Start-Work "-Replay" })
$stop.Add_Click({
    Stop-All
    Set-Busy $false $false
    Update-Models
    $status.ForeColor = "Black"; $status.Text = "Đã dừng. Phần đã tải được giữ lại."
})
$form.Add_FormClosing({ $timer.Stop(); Stop-All })
if ($Shot) {
    $form.Add_Shown({
        $form.Refresh()
        $b = New-Object Drawing.Bitmap $form.Width, $form.Height
        $form.DrawToBitmap($b, (New-Object Drawing.Rectangle 0, 0, $form.Width, $form.Height))
        $b.Save($Shot); $form.Close()
    })
}
$form.ResumeLayout()
$null = $form.ShowDialog()
