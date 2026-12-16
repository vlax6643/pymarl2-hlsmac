"""Оценка сохраненных моделей по метрикам HLSMAC (без обучения).

Запускать из корня репозитория:
    python scripts/eval_metrics.py --map jdsr_te --algs qmix iql vdn

Для каждого алгоритма находит папку модели в results/models (по началу имени:
qmix_..., iql_..., vdn_...), для каждого чекпоинта проводит --episodes тестовых
игр и сохраняет метрики каждой игры в results/metrics/<карта>/<алгоритм>_<шаг>.jsonl.
В конце печатает сводную таблицу и сохраняет ее в results/metrics/<карта>/summary.csv.

Если папок модели для алгоритма несколько, укажите нужную явно:
    python scripts/eval_metrics.py --map jdsr_te --algs qmix --model-dir qmix=results/models/qmix_env=8_..._2026-12-05_...
"""
import argparse
import csv
import json
import os
import subprocess
import sys

KEYS = ["battle_won", "m_usr", "m_tpf", "m_tda", "m_ctd", "m_auf",
        "m_captures", "m_capture_steps", "m_captured_any", "m_target_captured",
        "win_if_capture", "win_if_no_capture", "ep_length"]


def find_model_dir(alg, explicit):
    if alg in explicit:
        return explicit[alg]
    root = os.path.join("results", "models")
    cands = [d for d in os.listdir(root) if d.startswith(alg + "_")] if os.path.isdir(root) else []
    if len(cands) == 1:
        return os.path.join(root, cands[0])
    if not cands:
        sys.exit(f"Не нашел папку модели для {alg} в {root}")
    sys.exit(f"Для {alg} несколько папок моделей: {cands}\n"
             f"Укажите нужную: --model-dir {alg}=results/models/<папка>")


def checkpoints(model_dir):
    return sorted(int(d) for d in os.listdir(model_dir) if d.isdigit())


def summarize(path):
    eps = [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]
    if not eps:
        return None
    row = {"games": len(eps)}
    for k in KEYS:
        if k == "win_if_capture":
            sub = [e for e in eps if e.get("m_captured_any", 0) > 0]
            row[k] = sum(e["battle_won"] for e in sub) / len(sub) if sub else None
        elif k == "win_if_no_capture":
            sub = [e for e in eps if "m_captured_any" in e and e["m_captured_any"] == 0]
            row[k] = sum(e["battle_won"] for e in sub) / len(sub) if sub else None
        else:
            vals = [e[k] for e in eps if k in e]
            row[k] = sum(vals) / len(vals) if vals else None
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", default="jdsr_te")
    ap.add_argument("--algs", nargs="+", default=["qmix", "iql", "vdn"])
    ap.add_argument("--episodes", type=int, default=32)
    ap.add_argument("--all-checkpoints", action="store_true",
                    help="оценить все сохраненные чекпоинты (по умолчанию тоже все)")
    ap.add_argument("--only-last", action="store_true", help="оценить только последний чекпоинт")
    ap.add_argument("--model-dir", nargs="*", default=[], help="alg=путь")
    ap.add_argument("--summary-only", action="store_true", help="не запускать игры, только собрать таблицу")
    args = ap.parse_args()

    explicit = dict(x.split("=", 1) for x in args.model_dir)
    out_dir = os.path.join("results", "metrics", args.map)
    os.makedirs(out_dir, exist_ok=True)
    rows = []

    for alg in args.algs:
        mdir = find_model_dir(alg, explicit)
        steps = checkpoints(mdir)
        if args.only_last:
            steps = steps[-1:]
        print(f"\n### {alg}: {mdir}, чекпоинты: {steps}")
        for st in steps:
            log = os.path.join(out_dir, f"{alg}_{st}.jsonl")
            if not args.summary_only:
                if os.path.exists(log):
                    os.remove(log)
                cmd = [sys.executable, "src/main.py", f"--config={alg}", "--env-config=hlsmac", "with",
                       f"env_args.map_name={args.map}", "runner=episode", "batch_size_run=1",
                       f"checkpoint_path={mdir}", f"load_step={max(st, 1)}", "evaluate=True",
                       f"test_nepisode={args.episodes}", f"env_args.metrics_log={log}"]
                print(f"--- {alg}, шаг {st}: запускаю {args.episodes} игр")
                subprocess.run(cmd)
            if os.path.exists(log):
                r = summarize(log)
                if r:
                    rows.append(dict(alg=alg, step=st, **r))

    if not rows:
        print("Нет результатов.")
        return
    cols = ["alg", "step", "games"] + KEYS
    with open(os.path.join(out_dir, "summary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k) for k in cols})
    shown = [c for c in cols if any(r.get(c) is not None for r in rows)]
    print("\n" + "  ".join(f"{c[:12]:>12s}" for c in shown))
    for r in rows:
        print("  ".join(f"{r[c]:>12.3f}" if isinstance(r.get(c), float) else f"{str(r.get(c)):>12s}"
                        for c in shown))
    print(f"\nТаблица сохранена: {os.path.join(out_dir, 'summary.csv')}")


if __name__ == "__main__":
    main()
