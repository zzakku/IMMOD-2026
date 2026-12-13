@echo off
setlocal
chcp 65001 >nul
pushd "%~dp0" || exit /b 1
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (
    py -3.13 -m venv .venv || goto failed
)
if not exist ".venv\ready.txt" (
    "%PY%" -m pip install --disable-pip-version-check -r requirements.txt || goto failed
    echo OK>".venv\ready.txt"
)
"%PY%" -m streamlit run app.py --server.address=127.0.0.1 --browser.serverAddress=127.0.0.1 --browser.gatherUsageStats=false || goto failed
popd
exit /b 0
:failed
echo Не удалось запустить модель. Проверьте Python 3.13 и подключение к сети. См. README.txt.
popd
pause
exit /b 1
