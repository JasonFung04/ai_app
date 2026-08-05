@echo off
cd /d "C:\Users\jason.feng\OneDrive - DSV\Desktop\AI\dsv_ai_app"
rd /s /q __pycache__ 2>nul
echo Starting DSV AI Financial Intelligence...
echo Open browser at: http://localhost:8501
echo.
"C:\Program Files\Python310\python.exe" -m streamlit run app.py --server.port 8501
pause
