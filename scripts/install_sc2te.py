"""Установка кода среды HLSMAC (репозиторий авторов sc2te_env) в библиотеку SMAC.

Запускать из корня репозитория в активированном окружении Python:
    python scripts/install_sc2te.py
    python scripts/install_sc2te.py --src C:\\путь\\к\\sc2te_env   # если репозиторий авторов уже скачан
    python scripts/install_sc2te.py --sc2 "D:\\Games\\StarCraft II" # если игра установлена не в папку по умолчанию

Что делает скрипт:
1. Если не указан --src, скачивает архив репозитория авторов
   https://github.com/yungongWang/sc2te_env на проверенном коммите SC2TE_COMMIT
   и распаковывает его в third_party/sc2te_env.
2. Копирует пакеты sc2_tactics и pettingzoo, а также файлы __init__.py и
   multiagentenv.py в каталог smac/env установленной библиотеки SMAC
   (файлы __init__.py и multiagentenv.py библиотеки SMAC заменяются версиями авторов).
3. Распаковывает 12 карт из 12maps.zip в <папка игры>/Maps/Tactics_Maps.
4. Проверяет, что класс сценария wwjz импортируется.

Код авторов в этот репозиторий не входит: у репозитория авторов не указана лицензия.
"""
import argparse
import io
import os
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path

SC2TE_REPO = "https://github.com/yungongWang/sc2te_env"
SC2TE_COMMIT = "c422ed9b892e27d17ae822e57373cafb809f2ef5"  # 29.06.2025, на нём проводились эксперименты
DEFAULT_SC2 = r"C:\Program Files (x86)\StarCraft II"

ROOT = Path(__file__).resolve().parent.parent


def download(dst):
    url = f"https://codeload.github.com/yungongWang/sc2te_env/zip/{SC2TE_COMMIT}"
    print("Скачиваю код авторов:", url)
    data = urllib.request.urlopen(url, timeout=120).read()
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        top = z.namelist()[0].split("/")[0]
        z.extractall(dst.parent)
    if dst.exists():
        shutil.rmtree(dst)
    (dst.parent / top).rename(dst)
    return dst


def find_src(path):
    """Каталог, в котором лежат sc2_tactics, pettingzoo, __init__.py, multiagentenv.py."""
    found = [p.parent for p in Path(path).rglob("sc2_tactics_env.py") if p.parent.name == "sc2_tactics"]
    if not found:
        sys.exit(f"В {path} не найден пакет sc2_tactics")
    return found[0].parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", help="папка со скачанным репозиторием авторов (по умолчанию скачать)")
    ap.add_argument("--sc2", default=os.environ.get("SC2PATH", DEFAULT_SC2),
                    help="папка игры StarCraft II (по умолчанию SC2PATH или %(default)s)")
    args = ap.parse_args()

    if args.src:
        src = find_src(args.src)
    else:
        dst = ROOT / "third_party" / "sc2te_env"
        dst.parent.mkdir(exist_ok=True)
        src = find_src(download(dst))
    print("Код авторов:", src)

    import smac
    env_dir = Path(smac.__file__).parent / "env"
    for name in ("sc2_tactics", "pettingzoo"):
        shutil.copytree(src / name, env_dir / name, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for name in ("__init__.py", "multiagentenv.py"):
        shutil.copyfile(src / name, env_dir / name)
    print("Скопировано в", env_dir)

    maps_zip = src / "12maps.zip"
    maps_dir = Path(args.sc2) / "Maps" / "Tactics_Maps"
    if not Path(args.sc2).is_dir():
        print(f"!!! Папка игры {args.sc2} не найдена. Укажите её параметром --sc2 или переменной SC2PATH")
        print(f"    и разложите карты из {maps_zip} в <папка игры>\\Maps\\Tactics_Maps вручную.")
    else:
        maps_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(maps_zip) as z:
            n = 0
            for item in z.namelist():
                if item.endswith(".SC2Map"):
                    (maps_dir / Path(item).name).write_bytes(z.read(item))
                    n += 1
        print(f"Карты ({n} шт.) скопированы в {maps_dir}")

    from smac.env.sc2_tactics.star36env_wwjz import SC2TacticsWWJZEnv  # noqa: F401
    print("Импорт smac.env.sc2_tactics работает")


if __name__ == "__main__":
    main()
