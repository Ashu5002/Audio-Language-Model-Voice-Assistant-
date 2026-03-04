@echo off
echo Clearing corrupted YAMNet cache...
rmdir /s /q "%TEMP%\tfhub_modules" 2>nul
echo Cache cleared!
echo.
echo Starting ALM...
python -m streamlit run src/main.py
pause