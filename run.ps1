Write-Host "Starting AI Music Generator setup..." -ForegroundColor Cyan

# Check Python
if (Get-Command python -ErrorAction SilentlyContinue) {
    Write-Host "Python found!" -ForegroundColor Green
} else {
    Write-Host "Python was not found. Please ensure Python is installed and added to PATH." -ForegroundColor Red
    Exit
}

# Install dependencies
Write-Host "Installing backend dependencies..." -ForegroundColor Yellow
.\venv\Scripts\python -m pip install -r backend/requirements.txt

# Start Flask Backend
Write-Host "Starting Flask API Backend on http://127.0.0.1:5000..." -ForegroundColor Yellow
$BackendProc = Start-Process -FilePath ".\venv\Scripts\python.exe" -ArgumentList "backend/app.py" -WindowStyle Minimized -PassThru

# Start Frontend Static Server
Write-Host "Starting Python Frontend Server on http://localhost:3000..." -ForegroundColor Yellow
$FrontendProc = Start-Process -FilePath ".\venv\Scripts\python.exe" -ArgumentList "-m http.server -d frontend 3000" -WindowStyle Minimized -PassThru

# Open Browser
Start-Sleep -Seconds 2
Start-Process "http://localhost:3000"

Write-Host "AI Music Generator is now running!" -ForegroundColor Green
Write-Host "Backend Process ID: $($BackendProc.Id)" -ForegroundColor Cyan
Write-Host "Frontend Process ID: $($FrontendProc.Id)" -ForegroundColor Cyan
