@echo off
setlocal
cd /d "%~dp0"

where node >nul 2>nul
if errorlevel 1 (
  echo Node.js is not installed.
  echo Install Node.js 20 LTS from https://nodejs.org/ then run this file again.
  pause
  exit /b 1
)

where npm >nul 2>nul
if errorlevel 1 (
  echo npm was not found. Reinstall Node.js 20 LTS and ensure npm is added to PATH.
  pause
  exit /b 1
)

if not exist "node_modules" (
  echo Installing frontend dependencies for the first run...
  call npm install
  if errorlevel 1 (
    echo Dependency installation failed.
    pause
    exit /b 1
  )
)

echo.
echo Starting the React preview.
echo Open http://localhost:5173/react-preview.html
echo Keep this window open while viewing the preview.
echo Press Ctrl+C to stop the server.
echo.
call npm run dev
