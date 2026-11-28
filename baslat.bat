@echo off
rem Siber Saldiri Siniflandirma - tek tikla demo (cift tiklayarak calistirin)
rem Sanal ortami etkinlestirir, model dosyalarini kontrol eder, Streamlit uygulamasini acar.
chcp 65001 >nul
cd /d "%~dp0"

if not exist ".venv\Scripts\activate.bat" (
    echo [HATA] Sanal ortam bulunamadı: .venv
    echo Önce kurulum yapın:  python -m venv .venv  ve  .venv\Scripts\pip install -r requirements.txt
    pause
    exit /b 1
)
call ".venv\Scripts\activate.bat"

set EKSIK=
for %%F in (model_config.json features.json random_forest_model.pkl scaler.pkl) do (
    if not exist "artifacts\%%F" set EKSIK=1
)
if defined EKSIK (
    echo [HATA] Model dosyaları bulunamadı ^(artifacts\ klasörü eksik veya tamamlanmamış^).
    echo Önce modeli eğitin:  python run_pipeline.py
    echo ^(Veri: data\raw\ içinde CICIDS2017 CSV dosyaları gerekir; ayrıntı README.md^)
    pause
    exit /b 1
)

echo Uygulama açılıyor... Tarayıcı açılmazsa adres: http://localhost:8501
echo Kapatmak için bu pencerede Ctrl+C'ye basın veya pencereyi kapatın.
python -m streamlit run app.py
if errorlevel 1 pause
