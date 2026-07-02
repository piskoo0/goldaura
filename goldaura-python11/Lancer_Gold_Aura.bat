@echo off
title GOLD Aura Server

echo ==========================================
echo          GOLD Aura Starting...
echo ==========================================

:: Aller dans le projet
cd /d C:\Users\pisko\Downloads\goldaura-python11\goldaura-python

:: Activer le venv
call ..\.venv\Scripts\activate.bat

:: Variables Flask
set FLASK_APP=app.py
set FLASK_ENV=development

:: Lancer Flask dans une nouvelle fenêtre
start "Gold Aura Server" cmd /k "python app.py"

:: Attendre que Flask démarre
timeout /t 6 >nul

:: Ouvrir le navigateur
start http://127.0.0.1:5000

:: Lancer ngrok
start "Ngrok" cmd /k "ngrok http 5000"

exit
