@echo off
:: Science Atlas – Pioneer Portrait Downloader launcher
:: Tries system Python first, then Anaconda fallbacks.

cd /d "%~dp0"

echo.
echo ========================================
echo  Science Atlas Portrait Downloader
echo  Started: %date% %time%
echo ========================================
echo.

:: Try Anaconda in user profile FIRST (avoids Windows Store python alias)
if exist "%USERPROFILE%\anaconda3\python.exe" (
    set PYTHON=%USERPROFILE%\anaconda3\python.exe
    goto :found
)
if exist "%USERPROFILE%\Anaconda3\python.exe" (
    set PYTHON=%USERPROFILE%\Anaconda3\python.exe
    goto :found
)

:: Try system python (skip if it's the Windows Store alias)
where python >nul 2>&1
if %errorlevel% == 0 (
    set PYTHON=python
    goto :found
)

:: Try Anaconda in ProgramData
if exist "C:\ProgramData\anaconda3\python.exe" (
    set PYTHON=C:\ProgramData\anaconda3\python.exe
    goto :found
)
if exist "C:\ProgramData\Anaconda3\python.exe" (
    set PYTHON=C:\ProgramData\Anaconda3\python.exe
    goto :found
)

:: Try conda run as last resort
where conda >nul 2>&1
if %errorlevel% == 0 (
    echo Using conda run...
    conda run -n base python "%~dp0download_pioneers.py"
    goto :done
)

echo ERROR: Python not found. Please install Python or ensure Anaconda is installed.
goto :done

:found
echo Using Python: %PYTHON%
"%PYTHON%" -m pip install Pillow requests --quiet 2>nul
"%PYTHON%" "%~dp0download_pioneers.py"

:done
echo.
echo ========================================
echo  Finished: %date% %time%
echo ========================================
echo.
pause
