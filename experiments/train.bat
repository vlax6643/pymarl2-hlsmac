@echo off
chcp 65001 >nul
rem Запуск экспериментов HLSMAC из корня репозитория:
rem   experiments\train.bat smoke        пробный запуск на 20 000 шагов (около 10 минут)
rem   experiments\train.bat jdsr_iql     IQL на jdsr
rem   experiments\train.bat jdsr_vdn     VDN на jdsr
rem   experiments\train.bat jdsr_qmix    QMIX на jdsr
rem   experiments\train.bat wwjz_qmix    QMIX на wwjz без подсказки
rem   experiments\train.bat wwjz_shaping QMIX на wwjz с подсказкой в награде (c = 5)
rem   experiments\train.bat all          все пять экспериментов подряд (25-30 часов)
rem   experiments\train.bat custom <алгоритм> <карта> [параметры]
rem       любой алгоритм pymarl2 на любой из 12 карт, например:
rem       experiments\train.bat custom qmix swct_te
rem       experiments\train.bat custom qplex sdjx_te t_max=2000000
rem Параметры совпадают с запусками, описанными в отчётах (1 млн шагов, модели каждые 250 тыс.).

setlocal
set COMMON=runner=episode batch_size_run=1 buffer_size=1000 batch_size=32 t_max=1000000 save_model=True save_model_interval=250000

if "%1"=="smoke"        goto smoke
if "%1"=="jdsr_iql"     goto jdsr_iql
if "%1"=="jdsr_vdn"     goto jdsr_vdn
if "%1"=="jdsr_qmix"    goto jdsr_qmix
if "%1"=="wwjz_qmix"    goto wwjz_qmix
if "%1"=="wwjz_shaping" goto wwjz_shaping
if "%1"=="all"          goto jdsr_iql
if "%1"=="custom"       goto custom
echo Укажите эксперимент: smoke, jdsr_iql, jdsr_vdn, jdsr_qmix, wwjz_qmix, wwjz_shaping, all или custom
exit /b 1

:smoke
python src/main.py --config=qmix --env-config=hlsmac with env_args.map_name=wwjz_te runner=episode batch_size_run=1 buffer_size=1000 batch_size=32 t_max=20000 test_nepisode=8
exit /b

:jdsr_iql
python src/main.py --config=iql --env-config=hlsmac with env_args.map_name=jdsr_te %COMMON%
if not "%1"=="all" exit /b
:jdsr_vdn
python src/main.py --config=vdn --env-config=hlsmac with env_args.map_name=jdsr_te %COMMON%
if not "%1"=="all" exit /b
:jdsr_qmix
python src/main.py --config=qmix --env-config=hlsmac with env_args.map_name=jdsr_te %COMMON%
if not "%1"=="all" exit /b
:wwjz_qmix
python src/main.py --config=qmix --env-config=hlsmac with env_args.map_name=wwjz_te %COMMON%
if not "%1"=="all" exit /b
:wwjz_shaping
python src/main.py --config=qmix --env-config=hlsmac with name=qmix_shaping env_args.map_name=wwjz_te env_args.shaping_coef=5 %COMMON%
exit /b

:custom
if "%3"=="" (
  echo Использование: experiments\train.bat custom ^<алгоритм^> ^<карта^> [параметры]
  exit /b 1
)
python src/main.py --config=%2 --env-config=hlsmac with env_args.map_name=%3 %COMMON% %4 %5 %6 %7 %8 %9
exit /b
