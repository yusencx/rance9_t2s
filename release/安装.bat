@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo ============================================
echo  ランス9 简体中文化补丁 - 安装
echo ============================================
echo.

set "TARGET="
if not "%~1"=="" set "TARGET=%~1"
if "%TARGET%"=="" (
  set /p TARGET=请输入游戏安装目录(含 Rance9.exe 的文件夹):
)
if not exist "%TARGET%\Rance9.exe" (
  echo [错误] 该目录下没有找到 Rance9.exe: "%TARGET%"
  pause
  exit /b 1
)

echo 目标目录: %TARGET%
echo.

if not exist "%TARGET%\backup_hans" mkdir "%TARGET%\backup_hans"

if not exist "%TARGET%\backup_hans\Rance9.ain.orig" (
  echo 备份 Rance9.ain ...
  copy /y "%TARGET%\Rance9.ain" "%TARGET%\backup_hans\Rance9.ain.orig" >nul
) else (
  echo 已存在 Rance9.ain 备份, 跳过
)
if not exist "%TARGET%\backup_hans\Rance9.ex.orig" (
  echo 备份 Rance9.ex ...
  copy /y "%TARGET%\Rance9.ex" "%TARGET%\backup_hans\Rance9.ex.orig" >nul
) else (
  echo 已存在 Rance9.ex 备份, 跳过
)
if not exist "%TARGET%\backup_hans\Rance9Font.fnl.orig" (
  echo 备份 Rance9Font.fnl ...
  copy /y "%TARGET%\Rance9Font.fnl" "%TARGET%\backup_hans\Rance9Font.fnl.orig" >nul
) else (
  echo 已存在 Rance9Font.fnl 备份, 跳过
)

echo 写入 Rance9.ain ...
copy /y "Rance9.ain" "%TARGET%\Rance9.ain" >nul
echo 写入 Rance9.ex ...
copy /y "Rance9.ex" "%TARGET%\Rance9.ex" >nul
echo 写入 Rance9Font.fnl ...
copy /y "Rance9Font.fnl" "%TARGET%\Rance9Font.fnl" >nul

echo.
echo 安装完成。请启动游戏确认。
echo 如需还原, 运行 卸载.bat。
pause
