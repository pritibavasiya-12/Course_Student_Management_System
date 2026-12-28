# Start FastAPI backend (port 8002) and Streamlit UI (port 8501)
$ApiJob = Start-Process -FilePath ".\venv\Scripts\python.exe" -ArgumentList "-m", "uvicorn", "app.main:app", "--reload", "--port", "8002" -PassThru
Start-Sleep -Seconds 2
Write-Host "FastAPI Swagger Docs: http://127.0.0.1:8002/docs"
Write-Host "Streamlit UI:         http://127.0.0.1:8501"
.\venv\Scripts\python.exe -m streamlit run streamlit_app.py
if ($ApiJob -and -not $ApiJob.HasExited) {
    Stop-Process -Id $ApiJob.Id -Force
}
