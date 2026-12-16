# Изменения относительно pymarl2

Основа — репозиторий [hijkzzz/pymarl2](https://github.com/hijkzzz/pymarl2), коммит
`8ccac7c` (18.05.2024), лицензия Apache 2.0 (файл LICENSE). Изменённые строки помечены
в коде комментарием `# HLSMAC`.

## Изменённые файлы pymarl2 (совместимость с Windows и Python 3.10)

| Файл | Изменение | Причина |
|---|---|---|
| `src/main.py` | `yaml.load(f)` → `yaml.load(f, Loader=yaml.FullLoader)` (2 места) | PyYAML 6 требует явный загрузчик |
| `src/main.py` | `collections.Mapping` → `collections.abc.Mapping`, добавлен `import collections.abc` | `collections.Mapping` удалён в Python 3.10 |
| `src/main.py` | `SETTINGS['CAPTURE_MODE'] = "fd"` → `"no"` | перехват вывода sacred не работает в консоли Windows |
| `src/run/run.py`, `dop_run.py`, `on_off_run.py`, `per_run.py` | `os._exit(os.EX_OK)` → `os._exit(0)` | `os.EX_OK` нет в Windows |
| `src/envs/__init__.py` | импорт `HLSMACEnv` и запись `REGISTRY["hlsmac"]` | регистрация среды HLSMAC |
| `.gitignore` | добавлены `third_party/`, `*.SC2Replay`, `/*.sh` | скачанный код авторов, записи игр, скрипты Linux |
| `clean.sh`, `install_dependencies.sh`, `install_gfootball.sh`, `install_sc2.sh`, `run.sh` | удалены из репозитория | скрипты для Linux со старыми версиями библиотек; установка описана в README |
| `README.md` | исходный перенесён в `README_pymarl2.md`, написан новый | описание этого репозитория |

## Добавленные файлы

| Файл | Назначение |
|---|---|
| `src/envs/hlsmac.py` | адаптер `HLSMACEnv` между pymarl2 и средой авторов: выбор класса сценария по имени карты, преобразование награды-кортежа в число, метрики HLSMAC (TPF, TDA, AUF, CTD, USR и показатели захвата) для всех 12 карт, потенциальная подсказка в функции вознаграждения |
| `src/config/envs/hlsmac.yaml` | настройки среды по приложению к статье и параметры метрик и подсказки |
| `scripts/install_sc2te.py` | скачивание кода авторов (коммит `c422ed9`), установка в SMAC, копирование карт |
| `scripts/run_random.py` | проверка среды случайными агентами |
| `scripts/eval_metrics.py` | оценка сохранённых моделей по метрикам HLSMAC |
| `scripts/run_replays.py` | запись игр обученных моделей |
| `experiments/train.bat`, `train.sh` | команды запуска экспериментов, а также любого алгоритма на любой карте (режим `custom`) |
| `requirements.txt`, `requirements-freeze.txt` | версии пакетов |
| `CHANGES.md` | этот файл |

Код среды HLSMAC (`yungongWang/sc2te_env`) не изменялся и в репозиторий не входит.
