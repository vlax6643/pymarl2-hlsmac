"""Запись игр обученных моделей HLSMAC (без обучения).

Запускать из корня репозитория:
    python scripts/run_replays.py                    # все модели, по 3 игры
    python scripts/run_replays.py --episodes 5       # по 5 игр
    python scripts/run_replays.py --only wwjz_qmix_shaping jdsr_qmix

Список RUNS ниже указывает на обученные модели из архива hlsmac_pretrained.zip
(раздел Releases репозитория). Для своих моделей поправьте папку и шаг в RUNS.

Для каждой модели pymarl2 запускается в режиме оценки (evaluate=True)
с сохранением записи (save_replay=True). Все сыгранные игры попадают
в один файл .SC2Replay в папке results/replays/<имя> (или --out).
Записи открываются двойным щелчком в StarCraft II.
"""
import argparse
import os
import subprocess
import sys
import time

REPLAY_ROOT = os.path.join("results", "replays")  # по умолчанию, меняется параметром --out
PAUSE = 15      # секунд паузы между запусками, чтобы предыдущая игра успела закрыться
RETRIES = 2     # сколько раз повторять запуск, если запись не появилась


def kill_sc2():
    """Закрыть зависшие процессы StarCraft II от предыдущего запуска."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/IM", "SC2_x64.exe"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def n_replays(out_dir):
    return len([f for f in os.listdir(out_dir) if f.endswith(".SC2Replay")])

# имя, алгоритм, карта, папка модели, шаг, дополнительные параметры
RUNS = [
    ("jdsr_qmix", "qmix", "jdsr_te",
     os.path.join("results", "models", "qmix_env=8_adam_td_lambda__2026-12-05_22-58-32"), 750203, []),
    ("jdsr_vdn", "vdn", "jdsr_te",
     os.path.join("results", "models", "vdn_env=8_adam_td_lambda__2026-12-07_22-17-42"), 1000078, []),
    ("jdsr_iql", "iql", "jdsr_te",
     os.path.join("results", "models", "iql_env=8_adam__2026-12-06_23-38-43"), 750169, []),
    ("wwjz_qmix", "qmix", "wwjz_te",
     os.path.join("results", "models", "qmix_env=8_adam_td_lambda__2026-12-08_14-47-50"), 750403, []),
    ("wwjz_qmix_shaping", "qmix", "wwjz_te",
     os.path.join("results", "models", "qmix_shaping__2026-12-08_22-48-40"), 750209, ["env_args.shaping_coef=5"]),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episodes", type=int, default=3, help="сколько игр записать для каждой модели")
    ap.add_argument("--only", nargs="*", default=[], help="записать только эти модели (по имени из RUNS)")
    ap.add_argument("--out", default=REPLAY_ROOT, help="папка для записей")
    args = ap.parse_args()
    root = os.path.abspath(args.out)  # StarCraft II нужен абсолютный путь

    runs = [r for r in RUNS if not args.only or r[0] in args.only]
    if not runs:
        sys.exit("Нет моделей с такими именами. Доступны: " + ", ".join(r[0] for r in RUNS))

    for name, alg, map_name, model_dir, step, extra in runs:
        if not os.path.isdir(os.path.join(model_dir, str(step))):
            print(f"!!! {name}: нет папки {os.path.join(model_dir, str(step))}, пропускаю")
            continue
        out_dir = os.path.join(root, name)
        os.makedirs(out_dir, exist_ok=True)
        cmd = [sys.executable, "src/main.py", f"--config={alg}", "--env-config=hlsmac", "with",
               f"env_args.map_name={map_name}", "runner=episode", "batch_size_run=1",
               f"checkpoint_path={model_dir}", f"load_step={step}",
               "evaluate=True", "save_replay=True", f"test_nepisode={args.episodes}",
               f"env_args.replay_dir={out_dir}", f"env_args.replay_prefix={name}"] + extra
        before = n_replays(out_dir)
        for attempt in range(1, RETRIES + 1):
            kill_sc2()
            time.sleep(PAUSE)
            print(f"\n=== {name}: {alg} на {map_name}, шаг {step}, игр: {args.episodes}, попытка {attempt}")
            try:
                subprocess.run(cmd, timeout=900)
            except subprocess.TimeoutExpired:
                print(f"!!! {name}: запуск не завершился за 15 минут, прерываю")
            if n_replays(out_dir) > before:
                break
        ok = n_replays(out_dir) > before
        print(f"=== {name}: {'запись сохранена' if ok else 'ЗАПИСЬ НЕ ПОЛУЧЕНА'} ({out_dir})")
    kill_sc2()

    print(f"\nГотово. Записи лежат в {root}")


if __name__ == "__main__":
    main()
