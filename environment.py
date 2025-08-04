# environment.py
import random
import numpy as np
import animal
from collections import deque

class Environment:
    """シミュレーション環境全体を管理するクラス。"""
    def __init__(self, params):
        self.params = self._get_default_params()
        self.params.update(params)
        
        self.width = self.params['grid_width']
        self.height = self.params['grid_height']
        self.current_step = 0

        # --- 新機能: データ記録用の変数を初期化 ---
        # 滞在頻度マップ
        self.carnivore_cell_visits = np.zeros((self.height, self.width), dtype=int)
        self.herbivore_cell_visits = np.zeros((self.height, self.width), dtype=int)
        
        # グラフ表示用の短期履歴データ
        self.history = {
            "steps": deque(maxlen=100),
            "herbivores": deque(maxlen=100),
            "carnivores": deque(maxlen=100)
        }
        # CSVダウンロード用の全期間履歴データ
        self.population_history = {
            "steps": [],
            "herbivores": [],
            "carnivores": []
        }
        # -----------------------------------------

        self.plants = set()
        self._grow_initial_plants()

        self.animals = []
        self._create_initial_animals()
        
        self.update_history() # ステップ0のデータを記録

    def _get_default_params(self):
        """パラメータのデフォルト値を返す。"""
        return {
            "grid_width": 80, "grid_height": 60,
            "plant_distribution": "random", "plant_regrow_time": 15,
            "init_herbivores": 50, "init_carnivores": 5,
            "initial_energy": 150, "energy_decay_rate": 0.5,
            "herbivore_energy_gain": 70, "carnivore_energy_gain": 150,
            "move_energy_cost": 1, "reproduce_energy_req": 200, "reproduce_energy_cost": 75,
            "herbivore_use_ai": True, "carnivore_use_ai": True,
            "mutation_rate": 5.0, "observation_radius": 3,
            "learning_rate": 0.1, "discount_factor": 0.9, "exploration_rate": 0.1,
            "survival_reward": 0.5,
        }

    def _grow_initial_plants(self):
        num_plants = int(self.width * self.height * 0.4)
        for _ in range(num_plants):
             self.plants.add((random.randrange(self.width), random.randrange(self.height)))

    def _create_initial_animals(self):
        """初期の動物を生成して配置する。"""
        animal.Animal._id_counter = 0
        lr = self.params['learning_rate']
        gamma = self.params['discount_factor']
        epsilon = self.params['exploration_rate']
        
        for _ in range(self.params['init_herbivores']):
            x, y = self.get_empty_pos()
            self.animals.append(animal.Herbivore(animal.Animal._id_counter, x, y, self, self.params['herbivore_use_ai'], lr, gamma, epsilon))
        for _ in range(self.params['init_carnivores']):
            x, y = self.get_empty_pos()
            self.animals.append(animal.Carnivore(animal.Animal._id_counter, x, y, self, self.params['carnivore_use_ai'], lr, gamma, epsilon))

    def step(self):
        """シミュレーションを1ステップ進める。"""
        self.current_step += 1
        random.shuffle(self.animals)

        new_animals = []
        for a in self.animals:
            if a.energy > 0:
                a.step()
                if a.energy > 0:
                    offspring = a.reproduce()
                    if offspring: new_animals.append(offspring)

        self.animals = [a for a in self.animals if a.energy > 0]
        self.animals.extend(new_animals)
        
        # --- 新機能: 滞在頻度を更新 ---
        for a in self.animals:
            if a.species == 'Herbivore':
                self.herbivore_cell_visits[a.y, a.x] += 1
            elif a.species == 'Carnivore':
                self.carnivore_cell_visits[a.y, a.x] += 1
        # -----------------------------

        if self.current_step % self.params['plant_regrow_time'] == 0:
            self._regrow_plant()
            
        self.update_history()

    def update_history(self):
        """統計グラフ用とCSV用のデータを更新する。"""
        herb_count = sum(1 for a in self.animals if a.species == 'Herbivore')
        carn_count = sum(1 for a in self.animals if a.species == 'Carnivore')
        
        # 短期履歴 (グラフ用)
        self.history["steps"].append(self.current_step)
        self.history["herbivores"].append(herb_count)
        self.history["carnivores"].append(carn_count)
        
        # 全期間履歴 (CSV用)
        self.population_history["steps"].append(self.current_step)
        self.population_history["herbivores"].append(herb_count)
        self.population_history["carnivores"].append(carn_count)

    def get_state_for_animal(self, animal_obj):
        """特定の動物から見た周囲の状態（観測）を取得する。"""
        radius = self.params['observation_radius']
        
        grid_state = []
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                if dx == 0 and dy == 0: continue
                x, y = (animal_obj.x + dx + self.width) % self.width, (animal_obj.y + dy + self.height) % self.height
                
                val = 0
                if (x, y) in self.plants: val = 1
                
                occupant = self.get_animal_at(x, y)
                if occupant:
                    if animal_obj.species == 'Herbivore':
                        val = 3 if occupant.species == 'Carnivore' else 2
                    else:
                        val = 3 if occupant.species == 'Herbivore' else 2
                grid_state.append(val)

        target_dir = -1
        target = None
        if animal_obj.species == 'Herbivore':
            target = self.find_nearest_plant_pos(animal_obj.x, animal_obj.y, radius)
        else:
            target = self.find_nearest(animal_obj, 'Herbivore', radius)
        
        if target:
            target_pos = (target.x, target.y) if hasattr(target, 'x') else target
            angle = np.arctan2(target_pos[1] - animal_obj.y, target_pos[0] - animal_obj.x)
            target_dir = int((np.degrees(angle) + 22.5) % 360 / 45)

        energy_level = 0
        if animal_obj.energy > self.params['reproduce_energy_req']: energy_level = 2
        elif animal_obj.energy > self.params['initial_energy'] / 2: energy_level = 1

        return tuple(grid_state + [target_dir, energy_level])

    def get_empty_pos(self):
        occupied = {(a.x, a.y) for a in self.animals}
        while True:
            pos = (random.randrange(self.width), random.randrange(self.height))
            if pos not in occupied: return pos

    def get_animal_at(self, x, y):
        for a in self.animals:
            if a.x == x and a.y == y: return a
        return None

    def get_empty_neighbors(self, x, y):
        neighbors = []
        for dy in range(-1, 2):
            for dx in range(-1, 2):
                if dx == 0 and dy == 0: continue
                nx, ny = (x + dx + self.width) % self.width, (y + dy + self.height) % self.height
                if not self.get_animal_at(nx, ny):
                    neighbors.append((nx, ny))
        return neighbors

    def find_nearest(self, from_animal, target_species, radius):
        targets = [a for a in self.animals if a.species == target_species and a.id != from_animal.id]
        min_dist = float('inf')
        nearest_target = None
        for target in targets:
            dist = self.get_torus_distance(from_animal.x, from_animal.y, target.x, target.y)
            if dist <= radius and dist < min_dist:
                min_dist = dist
                nearest_target = target
        return nearest_target

    def find_nearest_plant_pos(self, x, y, radius):
        min_dist = float('inf')
        nearest_pos = None
        for px, py in self.plants:
            dist = self.get_torus_distance(x, y, px, py)
            if dist <= radius and dist < min_dist:
                min_dist = dist
                nearest_pos = (px, py)
        return nearest_pos
        
    def get_torus_distance(self, x1, y1, x2, y2):
        dx = abs(x1 - x2)
        dy = abs(y1 - y2)
        return max(min(dx, self.width - dx), min(dy, self.height - dy))
        
    def get_entities_in_radius(self, x, y, radius, species):
        entities = []
        for a in self.animals:
            if a.species == species:
                if self.get_torus_distance(x, y, a.x, a.y) <= radius:
                    entities.append(a)
        return entities
        
    def _regrow_plant(self):
        if len(self.plants) < self.width * self.height * 0.8:
            pos = (random.randrange(self.width), random.randrange(self.height))
            self.plants.add(pos)
