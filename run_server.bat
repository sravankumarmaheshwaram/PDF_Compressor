@echo off
cd /d %~dp0
call venv\Scripts\activate
uvicorn pdfCompressor:app --port 9543 --reload