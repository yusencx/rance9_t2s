@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo ============================================
echo  ランス9 简体中文化补丁 - 卸载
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

set "SRC=%TARGET%\backup_hans"
if not exist "%SRC%\Rance9.ain.orig" (
  echo [错误] 未找到备份 %SRC%\Rance9.ain.orig
  echo 将使用补丁自带的 backup\ 目录还原。
  set "SRC=%~dp0backup"
)
if not exist "%SRC%\Rance9.ain.orig" (
  echo [错误] 补丁自带备份也不存在, 无法还原。
  pause
  exit /b 1
)

echo 还原 Rance9.ain ...
copy /y "%SRC%\Rance9.ain.orig" "%TARGET%\Rance9.ain" >nul
if exist "%SRC%\Rance9.ex.orig" (
  echo 还原 Rance9.ex ...
  copy /y "%SRC%\Rance9.ex.orig" "%TARGET%\Rance9.ex" >nul
) else (
  echo [跳过] 未找到 Rance9.ex.orig 备份
)
echo 还原 Rance9Font.fnl ...
copy /y "%SRC%\Rance9Font.fnl.orig" "%TARGET%\Rance9Font.fnl" >nul

echo.
echo 已还原为原版。备份保留在 %SRC%
pause
