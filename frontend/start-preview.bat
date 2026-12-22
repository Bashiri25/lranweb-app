@echo off
setlocal
cd /d "%~dp0"

where node >nul 2>nul
if errorlevel 1 (
  echo Node.js is not installed.
  echo Install Node.js 20.x from https://nodejs.org/ then run this file again.
  pause
  exit /b 1
)

where npm >nul 2>nul
if errorlevel 1 (
  echo npm was not found. Reinstall Node.js and ensure npm is added to PATH.
  pause
  exit /b 1
)

if not exist "node_modules" (
  echo Installing Create React App dependencies...
  call npm install --legacy-peer-deps
  if errorlevel 1 (
    echo Dependency installation failed.
    pause
    exit /b 1
  )
)

echo.
echo Starting the IdeaFarin React application with Create React App.
echo Open http://localhost:3000/
echo Keep this window open while viewing the preview.
echo Press Ctrl+C to stop the server.
echo.
call npm start
