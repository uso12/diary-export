@echo off
cd /d "%~dp0"

echo [1/4] Creating clean virtual environment...
python -m venv .build_env

echo [2/4] Installing dependencies (minimal)...
.build_env\Scripts\pip install --quiet pyinstaller requests tqdm pycryptodome markdown

echo [3/4] Building executable...
.build_env\Scripts\pyinstaller --onefile --add-data "html;html" --hidden-import=Crypto --hidden-import=Crypto.Cipher --hidden-import=Crypto.Cipher.AES --hidden-import=markdown.extensions.fenced_code --hidden-import=markdown.extensions.tables --hidden-import=markdown.extensions.nl2br --name "diary-export" main.py

echo [4/4] Cleaning up build environment...
rmdir /s /q .build_env
rmdir /s /q build
del /q diary-export.spec 2>nul

echo.
if exist "dist\diary-export.exe" (
    echo Build successful!
    echo File: dist\diary-export.exe
) else (
    echo Build failed. Check errors above.
)
pause
