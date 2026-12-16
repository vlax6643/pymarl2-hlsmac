"""Проверка среды HLSMAC случайными агентами (без pymarl2 и без обучения).

Запускать из корня репозитория после scripts/install_sc2te.py:
    python scripts/run_random.py
    python scripts/run_random.py --map jdsr_te --episodes 5

Скрипт создаёт объект класса сценария из кода авторов напрямую, играет несколько
эпизодов со случайными допустимыми действиями и сохраняет запись игр
в results/replays/random. Если вывод содержит параметры среды и итог каждой игры,
среда, игра и карты установлены правильно.
"""
import argparse
import importlib
import os

import numpy as np


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", default="wwjz_te", help="карта, например wwjz_te или jdsr_te")
    ap.add_argument("--episodes", type=int, default=3)
    ap.add_argument("--replay-dir", default=os.path.join("results", "replays", "random"))
    args = ap.parse_args()

    key = args.map.split("_")[0].lower()
    module = importlib.import_module(f"smac.env.sc2_tactics.star36env_{key}")
    env_cls = getattr(module, f"SC2Tactics{key.upper()}Env")
    replay_dir = os.path.abspath(args.replay_dir)
    os.makedirs(replay_dir, exist_ok=True)
    env = env_cls(map_name=args.map, replay_dir=replay_dir)

    info = env.get_env_info()
    n_agents = info["n_agents"]
    print("Параметры среды:", info)

    for ep in range(args.episodes):
        env.reset()
        terminated, total = False, 0.0
        while not terminated:
            actions = []
            for a in range(n_agents):
                avail = env.get_avail_agent_actions(a)
                actions.append(np.random.choice(np.nonzero(avail)[0]))
            reward, terminated, step_info = env.step(actions)
            total += reward[0]  # среда авторов возвращает кортеж (r, delta_enemy, delta_deaths, delta_ally)
        print(f"Игра {ep}: награда {total:.1f}, победа: {step_info.get('battle_won')}")

    env.save_replay()
    env.close()
    print("Запись игр сохранена в", replay_dir)


if __name__ == "__main__":
    main()
