@echo off
cd /d C:\Users\pisko\Downloads\goldaura-python11\goldaura-python

start cmd /k python app.py

timeout /t 5 >nul

start cmd /k ngrok http 5000