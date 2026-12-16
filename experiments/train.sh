#!/bin/bash
# Запуск экспериментов HLSMAC из корня репозитория (Linux / Git Bash):
#   bash experiments/train.sh smoke|jdsr_iql|jdsr_vdn|jdsr_qmix|wwjz_qmix|wwjz_shaping|all
#   bash experiments/train.sh custom <алгоритм> <карта> [параметры]   (любая из 12 карт)
# Параметры совпадают с запусками, описанными в отчётах.
set -e
COMMON="runner=episode batch_size_run=1 buffer_size=1000 batch_size=32 t_max=1000000 save_model=True save_model_interval=250000"
run() { echo ">>> $*"; python src/main.py "$@"; }
case "$1" in
  smoke)        run --config=qmix --env-config=hlsmac with env_args.map_name=wwjz_te runner=episode batch_size_run=1 buffer_size=1000 batch_size=32 t_max=20000 test_nepisode=8 ;;
  jdsr_iql)     run --config=iql  --env-config=hlsmac with env_args.map_name=jdsr_te $COMMON ;;
  jdsr_vdn)     run --config=vdn  --env-config=hlsmac with env_args.map_name=jdsr_te $COMMON ;;
  jdsr_qmix)    run --config=qmix --env-config=hlsmac with env_args.map_name=jdsr_te $COMMON ;;
  wwjz_qmix)    run --config=qmix --env-config=hlsmac with env_args.map_name=wwjz_te $COMMON ;;
  wwjz_shaping) run --config=qmix --env-config=hlsmac with name=qmix_shaping env_args.map_name=wwjz_te env_args.shaping_coef=5 $COMMON ;;
  custom)       [ -n "$3" ] || { echo "Использование: train.sh custom <алгоритм> <карта> [параметры]"; exit 1; }
                alg=$2; map=$3; shift 3; run --config=$alg --env-config=hlsmac with env_args.map_name=$map $COMMON "$@" ;;
  all) for e in jdsr_iql jdsr_vdn jdsr_qmix wwjz_qmix wwjz_shaping; do bash "$0" "$e"; done ;;
  *) echo "Укажите эксперимент: smoke, jdsr_iql, jdsr_vdn, jdsr_qmix, wwjz_qmix, wwjz_shaping all или custom"; exit 1 ;;
esac
