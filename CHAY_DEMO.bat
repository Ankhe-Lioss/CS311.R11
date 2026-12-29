@echo off
rem Nhap dup file nay de mo hop thoai cai dat va chay demo.
if not exist "%~dp0scripts\launcher.ps1" (
  echo Khong thay thu muc scripts. Hay giai nen toan bo file zip roi chay lai.
  pause
  exit /b 1
)
start "" powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -WindowStyle Hidden -File "%~dp0scripts\launcher.ps1"
