@echo off
echo ===================================================
echo   STARTING SKRIPSI DASHBOARD SYSTEM
echo   (Flask Backend + Streamlit Frontend)
echo ===================================================

echo.
echo [1/2] Starting Flask Backend (SQLite + Ollama Connection)...
start cmd /k "python backend/server.py"

echo.
echo [2/2] Starting Streamlit Dashboard...
streamlit run app.py

pause