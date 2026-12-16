"""Адаптер HLSMAC (код авторов sc2te_env) для PyMARL.

1. По имени карты (например, "wwjz_te") находит класс среды авторов
   (smac.env.sc2_tactics.star36env_wwjz.SC2TacticsWWJZEnv).
2. Среда авторов возвращает награду кортежем
   (reward, delta_enemy, delta_deaths, delta_ally). PyMARL ждёт одно число,
   поэтому отдаём reward, а составляющие суммируем за эпизод и кладём в info
   (ep_delta_*), PyMARL запишет их в логи.
3. Счётчики метрик HLSMAC (раздел 5.2 статьи), считаются онлайн по ходу игры,
   а не по записям игр, как у авторов. На награду НЕ влияют.
   Ключи в info (в логах PyMARL получат суффикс _mean, в тестовых играх - префикс test_):
     m_usr   - Unit Survival Rate: доля выживших исходных союзных юнитов (формула 5)
     m_tpf   - Target Proximity Frequency: доля боевых юнитов, хоть раз подошедших
               к ключевой цели ближе L клеток (формула 1)
     m_tda   - Target Directional Alignment: проекция смещения юнита на вектор
               "старт -> ключевая цель", деленная на длину этого вектора в квадрате (формула 2)
     m_ctd   - Critical Target Damage: урон по ключевым целям / их полный запас
               здоровья и щитов (формула 4)
     m_auf   - Ability Utilization Frequency: число применений особых способностей
               за игру (формула 3)
   Настройки метрик заданы для всех 12 сценариев (словарь MAP_METRICS). Если боевые юниты
   появляются только по ходу игры (fkwz, tlhz), TPF и TDA не считаются; если у сценария
   нет ключевых целей (jctq, yqgz), не считаются TPF, TDA и CTD.
   Дополнительно для карт с захватом юнитов (jdsr), показатели этой работы, не из статьи:
     m_captures, m_capture_steps, m_captured_any, m_target_captured,
     m_won_with_capture, m_won_without_capture
   В конце работы (close) печатается сводка; при заданном metrics_log каждая игра
   дописывается в файл строкой JSON.
"""
import importlib
import json
import math

# Настройки метрик по картам. Типы юнитов - стандартные id StarCraft II
# (совпадают с unit_id_dict в sc2_tactics/maps/sc2_tactics_maps.py).
#   targets    - типы ключевых целей противника (TPF, TDA, CTD); взяты из условий победы
#                в методах check_structure классов сценариев; для jdsr и gmzz - ключевые
#                боевые юниты (Colossus, Zergling), для jctq и yqgz целей нет
#   non_combat - типы своих юнитов, которые не учитываются в TPF и TDA (здания, транспорт)
#   abilities  - особые способности для AUF: (типы своих юнитов, первое действие, последнее
#                действие или None = все следующие); номера действий - из get_agent_action
#                классов сценариев (0 - нет действия, 1 - стоп, 2-5 - движение)
#   captures   - захваченные враги становятся агентами (только jdsr)
MAP_METRICS = {
    "adcc": {"targets": [18],                 # Command Center
             "non_combat": [86],              # Hatchery
             "abilities": [([105, 119], 6, 6)],   # Zergling: Burrow / Unburrow
             "captures": False},
    "dhls": {"targets": [18],                 # Command Center
             "non_combat": [86, 95, 142],     # Hatchery, Nydus Network, Nydus Worm
             "abilities": [([95, 142], 6, 6)],    # Nydus: Load / Unload
             "captures": False},
    "fkwz": {"targets": [62],                 # Gateway
             "non_combat": [133, 60, 81, 136],    # Warp Gate, Pylon, Warp Prism
             "abilities": [([81, 136], 6, 8),     # Warp Prism: Load, Unload, Phasing/Transport
                           ([133], 6, None)],     # Warp Gate: WarpIn Zealot
             "captures": False},
    "gmzz": {"targets": [105],                # Zergling (победа - уничтожить всех)
             "non_combat": [19, 47],          # Supply Depot (поднят / опущен)
             "abilities": [([19, 47], 6, 6)],     # SupplyDepotLower / Raise
             "captures": False},
    "jctq": {"targets": [],
             "non_combat": [],
             "abilities": [([110, 118], 6, 6)],   # Roach: Burrow / Unburrow
             "captures": False},
    "jdsr": {"targets": [4],                  # Colossus
             "non_combat": [],                # все исходные юниты боевые
             "abilities": [([111], 6, None)],     # Infestor: действия 6+ = Neural Parasite
             "captures": True},
    "sdjx": {"targets": [59],                 # Nexus
             "non_combat": [54],              # Medivac
             "abilities": [([54], 6, None)],      # Medivac: лечение союзника
             "captures": False},
    "swct": {"targets": [86],                 # Hatchery
             "non_combat": [81],              # Warp Prism
             "abilities": [([81], 6, 7),          # Warp Prism: Load / Unload
                           ([77], 6, 6)],         # Sentry: Force Field
             "captures": False},
    "tlhz": {"targets": [66, 60],             # Photon Cannon, Pylon
             "non_combat": [104, 151, 86, 90, 103],   # Drone, Larva, Hatchery, Evolution Chamber, Egg
             "abilities": [([104], 6, 7),         # Drone: строить Hatchery / Evolution Chamber
                           ([86, 90], 8, 8),      # отмена строительства
                           ([151], 6, 6)],        # Larva: морф в Zergling
             "captures": False},
    "wwjz": {"targets": [18],                 # Command Center
             "non_combat": [59],              # Nexus
             "abilities": [],
             "captures": False},
    "wzsy": {"targets": [59, 60],             # Nexus, Pylon
             "non_combat": [],
             "abilities": [([77], 6, 6)],         # Sentry: Hallucination
             "captures": False},
    "yqgz": {"targets": [],
             "non_combat": [],
             "abilities": [],
             "captures": False},
}


def _hp(u):
    return 0.0 if u is None else float(u.health) + float(getattr(u, "shield", 0.0))


def _alive(u):
    return u is not None and u.health > 0


def _dist(a, b):
    return math.hypot(a.pos.x - b.pos.x, a.pos.y - b.pos.y)


class HLSMACEnv:
    def __init__(self, map_name="wwjz_te", metrics=True, metrics_log="",
                 tpf_distance=6.0, shaping_coef=0.0, shaping_gamma=1.0, **kwargs):
        key = map_name.split("_")[0].lower()  # "wwjz_te" -> "wwjz"
        module = importlib.import_module(f"smac.env.sc2_tactics.star36env_{key}")
        env_cls = getattr(module, f"SC2Tactics{key.upper()}Env")
        self.env = env_cls(map_name=map_name, **kwargs)
        self.episode_limit = self.env.episode_limit
        self.map_key = key
        self.mcfg = MAP_METRICS.get(key)
        self.metrics_on = bool(metrics) and self.mcfg is not None
        self.metrics_log = metrics_log
        self.tpf_distance = float(tpf_distance)
        self._episodes = []
        # подсказка в награде (reward shaping), 0 = выключена
        self.shaping_coef = float(shaping_coef)
        self.shaping_gamma = float(shaping_gamma)
        self.shaping_on = self.shaping_coef != 0.0 and self.mcfg is not None and bool(self.mcfg["targets"])
        if self.shaping_on:
            print(f"[HLSMAC] reward shaping ВКЛЮЧЕН: coef={self.shaping_coef}, gamma={self.shaping_gamma}")
        self._reset_sums()

    # ------------------------------------------------------------ награда
    def _reset_sums(self):
        self._sums = {"delta_enemy": 0.0, "delta_deaths": 0.0, "delta_ally": 0.0,
                      "env_return": 0.0, "shaping": 0.0}

    def reset(self):
        self._reset_sums()
        out = self.env.reset()
        if self.metrics_on:
            self._safe(self._m_reset)
        if self.shaping_on:
            self._sh_reset()
        return out

    def step(self, actions):
        if self.metrics_on:
            self._safe(self._m_before_step, actions)
        reward, terminated, info = self.env.step(actions)
        if isinstance(reward, (tuple, list)):
            reward, d_enemy, d_deaths, d_ally = reward
            self._sums["delta_enemy"] += float(d_enemy)
            self._sums["delta_deaths"] += float(d_deaths)
            self._sums["delta_ally"] += float(d_ally)
        reward = float(reward)
        self._sums["env_return"] += reward          # награда среды без подсказки
        if self.shaping_on:
            f = self._sh_step()
            self._sums["shaping"] += f
            reward += f
        if self.metrics_on:
            self._safe(self._m_after_step)
        if terminated:
            info = dict(info)
            info.update({f"ep_{k}": v for k, v in self._sums.items()})
            if self.metrics_on:
                m = self._safe(self._m_finish, bool(info.get("battle_won", False)))
                if m:
                    info.update(m)
        return float(reward), terminated, info

    # ------------------------------------------------------------ подсказка
    # Потенциальная надбавка (Ng, Harada, Russell, 1999): F = coef * (gamma * Phi(s') - Phi(s)).
    # Phi(s) = -(1/M) * sum_j d_j / D0_j, где d_j - текущее расстояние j-го боевого юнита
    # до ключевой цели (для wwjz - вражеский Command Center), D0_j - расстояние на старте.
    # Погибший юнит "замирает" на месте гибели, поэтому гибель не меняет Phi.
    def _sh_phi(self):
        agents = self.env.agents
        vals = []
        for i, d0 in self._sh_d0.items():
            u = agents.get(i)
            if u is None or d0 <= 0:
                continue
            d = math.hypot(u.pos.x - self._sh_tx, u.pos.y - self._sh_ty)
            vals.append(d / d0)
        return -sum(vals) / len(vals) if vals else 0.0

    def _sh_reset(self):
        agents = self.env.agents
        tg = [u for u in self.env.enemies.values() if u is not None and u.unit_type in self.mcfg["targets"]]
        ids = [i for i in range(self.env.n_agents) if agents.get(i) is not None
               and agents[i].unit_type not in self.mcfg["non_combat"]]
        self._sh_d0 = {}
        if not tg or not ids:
            self._sh_phi_prev = 0.0
            return
        t = tg[0]
        self._sh_tx, self._sh_ty = t.pos.x, t.pos.y
        for i in ids:
            self._sh_d0[i] = math.hypot(agents[i].pos.x - self._sh_tx, agents[i].pos.y - self._sh_ty)
        self._sh_phi_prev = self._sh_phi()

    def _sh_step(self):
        if not self._sh_d0:
            return 0.0
        phi = self._sh_phi()
        f = self.shaping_coef * (self.shaping_gamma * phi - self._sh_phi_prev)
        self._sh_phi_prev = phi
        return f

    # ------------------------------------------------------------ метрики
    def _safe(self, fn, *args):
        """Ошибка в подсчете метрик не должна ломать обучение: отключаем метрики."""
        try:
            return fn(*args)
        except Exception as e:  # noqa
            print(f"[HLSMAC metrics] отключены из-за ошибки: {e!r}")
            self.metrics_on = False
            return None

    def _targets(self):
        return [(eid, u) for eid, u in self.env.enemies.items()
                if u is not None and u.unit_type in self.mcfg["targets"]]

    def _m_reset(self):
        n = self.env.n_agents  # исходные юниты (без слотов под захваченных)
        agents = self.env.agents
        self._orig_ids = [i for i in range(n) if agents.get(i) is not None]
        self._combat_ids = [i for i in self._orig_ids
                            if agents[i].unit_type not in self.mcfg["non_combat"]]
        self._start_pos = {i: (agents[i].pos.x, agents[i].pos.y) for i in self._orig_ids}
        tg = self._targets()
        self._t_max = {}
        for _, u in tg:
            mx = float(u.health_max) + float(getattr(u, "shield_max", 0.0))
            self._t_max[u.unit_type] = self._t_max.get(u.unit_type, 0.0) + mx
        self._t_dmg = {t: 0.0 for t in self._t_max}
        self._t_prev = {eid: (_hp(u), u.owner) for eid, u in tg}
        self._t_start = {}
        for i in self._combat_ids:   # ближайшая ключевая цель на старте (для TDA)
            if tg:
                near = min(tg, key=lambda x: _dist(agents[i], x[1]))[1]
                self._t_start[i] = (near.pos.x, near.pos.y)
        self._near = {i: False for i in self._combat_ids}
        self._auf = 0
        self._controlled = set()
        self._captures = 0
        self._capture_steps = 0
        self._target_captured = False
        self._update_proximity()

    def _m_before_step(self, actions):
        agents = self.env.agents
        for a in range(len(actions)):
            u = agents.get(a)
            if not _alive(u) or u.owner != 1:
                continue
            act = int(actions[a])
            for utypes, lo, hi in self.mcfg["abilities"]:
                if u.unit_type in utypes and act >= lo and (hi is None or act <= hi):
                    self._auf += 1

    def _update_proximity(self):
        agents = self.env.agents
        alive_t = [u for _, u in self._targets() if _alive(u) and u.owner == 2]
        for i in self._combat_ids:
            u = agents.get(i)
            if self._near[i] or not _alive(u):
                continue
            if any(_dist(u, t) <= self.tpf_distance for t in alive_t):
                self._near[i] = True

    def _m_after_step(self):
        agents = self.env.agents
        # урон по ключевым целям засчитываем, только пока цель под контролем врага
        for eid, u in self._targets():
            prev_hp, prev_owner = self._t_prev.get(eid, (_hp(u), u.owner))
            cur = _hp(u) if _alive(u) else 0.0
            if prev_owner == 2 and cur < prev_hp:
                self._t_dmg[u.unit_type] += prev_hp - cur
            self._t_prev[eid] = (cur, u.owner)
        self._update_proximity()
        if self.mcfg["captures"]:
            n = self.env.n_agents
            now = set()
            for slot, u in agents.items():
                if slot >= n and _alive(u) and u.owner == 1:
                    now.add(slot)
                    if u.unit_type in self.mcfg["targets"]:
                        self._target_captured = True
            self._captures += len(now - self._controlled)
            self._capture_steps += len(now)
            self._controlled = now

    def _m_finish(self, won):
        agents = self.env.agents
        m = {}
        if self._orig_ids:
            m["m_usr"] = sum(_alive(agents.get(i)) for i in self._orig_ids) / len(self._orig_ids)
        if self._combat_ids and self._t_max:
            m["m_tpf"] = sum(self._near.values()) / len(self._combat_ids)
            tda = []
            for i in self._combat_ids:
                if i not in self._t_start:
                    continue
                sx, sy = self._start_pos[i]
                u = agents.get(i)
                vx, vy = u.pos.x - sx, u.pos.y - sy
                tx, ty = self._t_start[i][0] - sx, self._t_start[i][1] - sy
                t2 = tx * tx + ty * ty
                if t2 > 0:
                    tda.append((vx * tx + vy * ty) / t2)
            if tda:
                m["m_tda"] = sum(tda) / len(tda)
        if self._t_max:   # CTD считается и там, где боевые юниты появляются по ходу игры (fkwz, tlhz)
            m["m_ctd"] = sum(self._t_dmg[t] / self._t_max[t] for t in self._t_max if self._t_max[t] > 0)
        if self.mcfg["abilities"]:
            m["m_auf"] = float(self._auf)
        if self.mcfg["captures"]:
            cap = self._captures > 0
            m.update({
                "m_captures": float(self._captures),
                "m_capture_steps": float(self._capture_steps),
                "m_captured_any": float(cap),
                "m_target_captured": float(self._target_captured),
                "m_won_with_capture": float(won and cap),
                "m_won_without_capture": float(won and not cap),
            })
        rec = dict(m, battle_won=float(won), ep_length=float(self.env._episode_steps))
        self._episodes.append(rec)
        if self.metrics_log:
            with open(self.metrics_log, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return m

    def _print_summary(self):
        eps = self._episodes
        if not eps:
            return
        keys = sorted({k for e in eps for k in e})
        print(f"\n===== Метрики HLSMAC ({self.map_key}), игр: {len(eps)} =====")
        for k in keys:
            vals = [e[k] for e in eps if k in e]
            print(f"  {k:24s} {sum(vals) / len(vals):8.3f}")
        if "m_captured_any" in keys:
            w = [e for e in eps if e["m_captured_any"] > 0]
            wo = [e for e in eps if e["m_captured_any"] == 0]
            if w:
                print(f"  доля побед С захватом:   {sum(e['battle_won'] for e in w) / len(w):.3f} ({len(w)} игр)")
            if wo:
                print(f"  доля побед БЕЗ захвата:  {sum(e['battle_won'] for e in wo) / len(wo):.3f} ({len(wo)} игр)")

    def close(self):
        if self._episodes:
            self._print_summary()
        return self.env.close()

    # всё остальное (get_obs, get_state, get_avail_actions, get_env_info,
    # save_replay, get_stats, ...) передаем среде авторов как есть
    def __getattr__(self, name):
        if name == "env":
            raise AttributeError(name)
        return getattr(self.env, name)
