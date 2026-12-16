# pymarl2-hlsmac: эксперименты MARL в среде HLSMAC

Репозиторий содержит всё, что нужно для запуска среды HLSMAC и повторения экспериментов
с алгоритмами IQL, VDN и QMIX в сценариях jdsr и wwjz:

- библиотеку [pymarl2](https://github.com/hijkzzz/pymarl2) (Hu и др., лицензия Apache 2.0)
  с исправлениями для Windows и Python 3.10;
- адаптер среды HLSMAC для pymarl2, модуль метрик HLSMAC и подсказку в функции вознаграждения;
- скрипты установки среды, проверки, оценки обученных моделей и записи игр;
- команды запуска всех экспериментов.

Среда HLSMAC описана в статье: Hong X., Wang Y., Jin D. и др. *HLSMAC: A New StarCraft
Multi-Agent Challenge for High-Level Strategic Decision-Making* // AAMAS 2026.
Код среды и карты принадлежат авторам статьи и находятся в их репозитории
[yungongWang/sc2te_env](https://github.com/yungongWang/sc2te_env). В этот репозиторий они
не входят (лицензия у репозитория авторов не указана): скрипт установки скачивает их
с проверенного коммита `c422ed9`.

Что изменено и добавлено относительно pymarl2 — в [CHANGES.md](CHANGES.md).
Исходное описание pymarl2 — в [README_pymarl2.md](README_pymarl2.md).

## Требования

| Компонент | Версия, на которой проверено |
|---|---|
| ОС | Windows 10/11 (64-бит) |
| StarCraft II | 5.0.17, сборка 98745 (бесплатная версия из Battle.net) |
| Python | 3.10 (окружение conda) |
| Видеокарта | NVIDIA с CUDA 12.6 — необязательно, обучение идёт и на процессоре |
| Место на диске | несколько десятков ГБ для игры и несколько ГБ для окружения Python |

Один запуск обучения на 1 млн шагов занимает 4,5–6 часов (43–51 шаг среды в секунду
на ноутбуке с Intel Core i5-11400H и RTX 3050). Основное время уходит на саму игру.

## Установка

### 1. StarCraft II

Установите игру через [Battle.net](https://battle.net) и войдите в неё один раз.
По умолчанию игра ставится в `C:\Program Files (x86)\StarCraft II`. Если папка другая,
задайте переменную окружения `SC2PATH` с путём к ней.

### 2. Окружение Python

```bat
conda create -n hlsmac python=3.10 -y
conda activate hlsmac
git clone https://github.com/<ваш-аккаунт>/pymarl2-hlsmac.git
cd pymarl2-hlsmac
pip install -r requirements.txt
```

Без видеокарты NVIDIA перед установкой замените в `requirements.txt` строку
`torch==2.14.1+cu126` на `torch==2.14.1`. Точная копия использованного окружения —
`requirements-freeze.txt`.

### 3. Код среды и карты HLSMAC

```bat
python scripts/install_sc2te.py
```

Скрипт скачивает репозиторий авторов, копирует пакет `sc2_tactics` в установленную
библиотеку SMAC (`site-packages\smac\env\sc2_tactics`), раскладывает 12 карт в
`<папка игры>\Maps\Tactics_Maps` и проверяет импорт. Если игра стоит не в папке
по умолчанию, добавьте `--sc2 "D:\Games\StarCraft II"`. Если репозиторий авторов уже
скачан, укажите его: `--src C:\путь\к\sc2te_env`.

Обратите внимание: скрипт заменяет файлы `smac\env\__init__.py` и `smac\env\multiagentenv.py`
версиями из репозитория авторов — так требует их код.

### 4. Проверка

```bat
python scripts/run_random.py
```

Скрипт запускает игру на карте wwjz, играет 3 эпизода случайными действиями и выводит
параметры среды. Для wwjz должно быть `obs_shape: 192`, `state_shape: 322`, `n_actions: 21`,
`n_agents: 8`. Запись игр сохраняется в `results\replays\random`.

Затем пробный запуск обучения QMIX на wwjz на 20 000 шагов (около 10 минут):

```bat
python src/main.py --config=qmix --env-config=hlsmac with env_args.map_name=wwjz_te runner=episode batch_size_run=1 buffer_size=1000 batch_size=32 t_max=20000 test_nepisode=8
```

## Эксперименты

Обучение запускается из корня репозитория программой `src/main.py` библиотеки pymarl2:

```
python src/main.py --config=<алгоритм> --env-config=hlsmac with <параметр>=<значение> ...
```

| Параметр | Значение |
|---|---|
| `--config=<алгоритм>` | файл алгоритма из `src/config/algs` без `.yaml`: `iql`, `vdn`, `qmix`, `qplex`, `qatten`, `cw_qmix`, `ow_qmix`, `qtran`, `coma`, `dop`, `lica`, `riit`, `vmix`, `ippo` и др. |
| `--env-config=hlsmac` | среда HLSMAC, настройки в `src/config/envs/hlsmac.yaml` |
| `env_args.map_name=<карта>` | одна из 12 карт, например `jdsr_te` (список ниже) |
| `runner=episode batch_size_run=1` | одна игра за раз. В конфигурациях pymarl2 по умолчанию 8 параллельных игр (`runner: parallel`), что слишком тяжело для обычного компьютера |
| `t_max=1000000` | длительность обучения в шагах среды (в конфигурациях pymarl2 по умолчанию около 10 млн) |
| `save_model=True save_model_interval=250000` | сохранять веса модели каждые 250 000 шагов |
| `buffer_size=1000 batch_size=32` | размер буфера воспроизведения и мини-пакета в эпизодах; так обучались IQL, VDN и QMIX в этой работе |

После `with` можно переопределить любой параметр из файлов конфигурации, например
`env_args.shaping_coef=5` (подсказка в награде) или `env_args.obs_terrain_height=True`
(высота рельефа в наблюдении).

### Эксперименты этой работы

```bat
:: IQL, VDN и QMIX на jdsr
python src/main.py --config=iql --env-config=hlsmac with env_args.map_name=jdsr_te runner=episode batch_size_run=1 buffer_size=1000 batch_size=32 t_max=1000000 save_model=True save_model_interval=250000
python src/main.py --config=vdn --env-config=hlsmac with env_args.map_name=jdsr_te runner=episode batch_size_run=1 buffer_size=1000 batch_size=32 t_max=1000000 save_model=True save_model_interval=250000
python src/main.py --config=qmix --env-config=hlsmac with env_args.map_name=jdsr_te runner=episode batch_size_run=1 buffer_size=1000 batch_size=32 t_max=1000000 save_model=True save_model_interval=250000

:: QMIX на wwjz без подсказки и с подсказкой в награде (c = 5)
python src/main.py --config=qmix --env-config=hlsmac with env_args.map_name=wwjz_te runner=episode batch_size_run=1 buffer_size=1000 batch_size=32 t_max=1000000 save_model=True save_model_interval=250000
python src/main.py --config=qmix --env-config=hlsmac with name=qmix_shaping env_args.map_name=wwjz_te env_args.shaping_coef=5 runner=episode batch_size_run=1 buffer_size=1000 batch_size=32 t_max=1000000 save_model=True save_model_interval=250000
```

Остальные параметры (скорость обучения, график ε, обновление целевой сети, проверка по 32 играм
каждые 10 000 шагов) берутся из `src/config/algs/<алгоритм>.yaml` и `src/config/envs/hlsmac.yaml`.

### Другие алгоритмы и карты

Для другого алгоритма или карты меняются `--config` и `env_args.map_name`, например:

```bat
python src/main.py --config=qplex --env-config=hlsmac with env_args.map_name=sdjx_te runner=episode batch_size_run=1 t_max=1000000 save_model=True save_model_interval=250000
```

Параметры `buffer_size` и `batch_size` для другого алгоритма лучше не задавать и оставить
значения из его конфигурации. Особенно это важно для алгоритмов, которые учатся только на
свежих эпизодах и держат маленький буфер: `dop`, `ippo`, `lica`, `riit`, `vmix`.

В этой работе проверены только IQL, VDN и QMIX на jdsr и wwjz. Остальные алгоритмы и карты
запускаются той же командой, но в этом репозитории не проверялись.

### Результаты запуска

| Каталог | Содержимое |
|---|---|
| `results/sacred/<карта>/<имя>/<номер>/` | `config.json` — конфигурация, `info.json` — все значения журнала (доля побед, награда, метрики), `cout.txt` — вывод консоли |
| `results/models/<имя>__<дата>/<шаг>/` | веса сети агента `agent.th`, миксера `mixer.th`, оптимизатора `opt.th` |

Основные показатели в `info.json`: `test_battle_won_mean` — доля побед в тестовых играх,
`test_return_mean` — награда, `test_m_tpf_mean`, `test_m_tda_mean`, `test_m_auf_mean`,
`test_m_ctd_mean`, `test_m_usr_mean` — метрики HLSMAC.

### Карты HLSMAC

| Карта | Стратагема | Союзники | Противник | Лимит шагов |
|---|---|---|---|---|
| `adcc_te` | «Тайно пройти в Чэньцан» | 16 Zergling, Hatchery | 4 Hellbat, Command Center | 200 |
| `dhls_te` | «Выманить тигра с горы» | 9 Zergling, 4 Roach, Hatchery, Nydus Network, Nydus Worm | 8 Marine, 2 Siege Tank, Command Center | 200 |
| `fkwz_te` | «Превратиться из гостя в хозяина» | 2 Warp Gate, 2 Pylon, Warp Prism | Stalker, Gateway, 2 Pylon, 3 Photon Cannon | 300 |
| `gmzz_te` | «Закрыть дверь, чтобы поймать вора» | 5 Marine, 3 Supply Depot | 8 Zergling, 3 Spine Crawler | 200 |
| `jctq_te` | «Золотая цикада сбрасывает кожу» | 4 Roach | 2 Sentry, 6 Stalker, Observer | 45 |
| `jdsr_te` | «Убить чужим мечом» | 4 Roach, Infestor | 3 Stalker, Colossus | 200 |
| `sdjx_te` | «Шуметь на востоке, нападать на западе» | 14 Marine, 4 Medivac | 5 Zealot, 4 Stalker, 3 Colossus, 2 Nexus, 2 Assimilator, Pylon | 150 |
| `swct_te` | «Заманить на крышу и убрать лестницу» | 4 Sentry, Warp Prism | 10 Zergling, Hatchery | 200 |
| `tlhz_te` | «Подменить балки гнилыми опорами» | Drone, 3 Larva | Photon Cannon, Pylon | 300 |
| `wwjz_te` | «Осадить Вэй, чтобы спасти Чжао» | 7 Zealot, Nexus | 8 Hellion, 6 Marine, Command Center | 200 |
| `wzsy_te` | «Создать нечто из ничего» | 2 Stalker, 4 Sentry | 3 Immortal, 5 Zealot, Nexus, Pylon | 300 |
| `yqgz_te` | «Чтобы поймать, сначала отпусти» | 24 Zergling | 6 Marine, 2 Siege Tank | 200 |

Состав сторон — по таблице 1 статьи, лимит шагов — по реестру карт в коде авторов.

Метрики HLSMAC считаются на всех картах. Ключевые цели и особые способности для каждой
карты заданы в словаре `MAP_METRICS` в `src/envs/hlsmac.py`. Цели взяты из условий победы
в коде авторов. Исключения: для jdsr ключевая цель — Colossus, для gmzz — Zergling,
а у jctq и yqgz ключевых целей нет. На картах, где боевые юниты появляются только
по ходу игры (fkwz, tlhz), не считаются TPF и TDA; на jctq и yqgz не считаются TPF, TDA и CTD.

Подсказку в награде (`env_args.shaping_coef`) можно включить на любой карте с ключевой
целью, но проверена она только на wwjz.

### Полученные результаты

| Сценарий | Алгоритм | Доля побед (последние проверки) |
|---|---|---|
| jdsr | IQL | 0,27 ± 0,15 |
| jdsr | VDN | 0,92 ± 0,08 |
| jdsr | QMIX | 0,99 ± 0,03 |
| wwjz | QMIX | 0 |
| wwjz | QMIX с подсказкой в награде | 1,00 |

## Обученные модели

Архив `hlsmac_pretrained.zip` в разделе Releases содержит веса пяти моделей и журналы
их обучения. Распакуйте его в корень репозитория (появится папка `results`). После этого
можно сразу оценивать модели и записывать игры, не обучая их заново.

### Оценка по метрикам HLSMAC

```bat
python scripts/eval_metrics.py --map jdsr_te --algs iql vdn qmix --model-dir qmix=results/models/qmix_env=8_adam_td_lambda__2026-12-05_22-58-32
```

Для каждой сохранённой контрольной точки скрипт проводит 32 тестовые игры, записывает
метрики каждой игры в `results/metrics/<карта>/<алгоритм>_<шаг>.jsonl` и сводную таблицу
в `summary.csv`. Если для алгоритма найдено несколько папок моделей, нужную указывают
параметром `--model-dir алгоритм=путь`. Параметр `--only-last` оценивает только
последнюю контрольную точку.

### Запись игр

```bat
python scripts/run_replays.py
python scripts/run_replays.py --only jdsr_qmix wwjz_qmix_shaping --episodes 5
```

Записи сохраняются в `results/replays/<имя>/`. Чтобы открыть запись в игре, скопируйте файл
`.SC2Replay` в папку `Документы\StarCraft II\Accounts\<номер>\<номер>\Replays\Multiplayer`
и выберите его в разделе «Повторы». Для своих моделей поправьте папки и шаги в списке
`RUNS` в начале скрипта.

## Структура репозитория

```
src/envs/hlsmac.py           адаптер HLSMACEnv: выбор сценария, награда, метрики, подсказка
src/config/envs/hlsmac.yaml  настройки среды (как в приложении к статье)
src/envs/__init__.py         регистрация среды hlsmac в pymarl2
scripts/install_sc2te.py     установка кода и карт HLSMAC
scripts/run_random.py        проверка среды случайными агентами
scripts/eval_metrics.py      оценка сохранённых моделей по метрикам HLSMAC
scripts/run_replays.py       запись игр обученных моделей
```

Остальные файлы — библиотека pymarl2 без изменений, кроме перечисленных в CHANGES.md.
Скрипты pymarl2 для Linux (`clean.sh`, `install_*.sh`, `run.sh`) из репозитория убраны:
они ставят устаревшие версии библиотек и для этого проекта не нужны.

## Частые проблемы

- **Игра не запускается, ошибка подключения к SC2.** Закройте зависшие процессы
  `SC2_x64.exe` в диспетчере задач и запустите снова. Игру не нужно открывать вручную —
  её запускает PySC2.
- **`Map parameters for '...' not found` или карта не найдена.** Проверьте, что карты
  лежат в `<папка игры>\Maps\Tactics_Maps`, и запустите `install_sc2te.py` ещё раз.
- **sacred падает при импорте.** sacred 0.8.7 несовместим с setuptools 81 и новее: установите `pip install "setuptools<81"`.
- **Запись игры не сохраняется.** Путь `replay_dir` должен быть абсолютным; скрипты
  в `scripts/` делают это сами.

## Ссылки

- HLSMAC (статья): Hong X. и др., AAMAS 2026; код среды — https://github.com/yungongWang/sc2te_env
- pymarl2: Hu J. и др. *Rethinking the Implementation Tricks and Monotonicity Constraint in
  Cooperative Multi-Agent Reinforcement Learning*, arXiv:2102.03479 — https://github.com/hijkzzz/pymarl2
- SMAC: Samvelyan M. и др. *The StarCraft Multi-Agent Challenge*, arXiv:1902.04043 — https://github.com/oxwhirl/smac
