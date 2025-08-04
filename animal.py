# animal.py
import random
import brain
import numpy as np

class Animal:
    """全ての動物の基底クラス。"""
    _id_counter = 0

    def __init__(self, animal_id, x, y, env, use_ai, lr, gamma, epsilon, initial_brain=None):
        self.id = animal_id
        Animal._id_counter += 1
        self.x, self.y = x, y
        self.env = env
        self.energy = self.env.params['initial_energy']
        self.species = "Animal"
        
        # --- バグ修正: AIのオン/オフを確実に反映 ---
        self.use_ai = use_ai
        self.brain = None
        if self.use_ai:
            if initial_brain:
                self.brain = initial_brain
            else:
                # AIがオンの場合のみBrainを初期化
                self.brain = brain.QLearningBrain(
                    num_actions=10,
                    learning_rate=lr,
                    discount_factor=gamma,
                    exploration_rate=epsilon
                )
        # ----------------------------------------

    def move_towards(self, target_pos):
        """目標地点に向かって1マス移動する。"""
        dx = target_pos[0] - self.x
        dy = target_pos[1] - self.y
        if abs(dx) > self.env.width / 2: dx = -np.sign(dx) * (self.env.width - abs(dx))
        if abs(dy) > self.env.height / 2: dy = -np.sign(dy) * (self.env.height - abs(dy))
        self.move(int(np.sign(dx)), int(np.sign(dy)))

    def move_away_from(self, target_pos):
        """目標地点から離れるように1マス移動する。"""
        dx = self.x - target_pos[0]
        dy = self.y - target_pos[1]
        if abs(dx) > self.env.width / 2: dx = -np.sign(dx) * (self.env.width - abs(dx))
        if abs(dy) > self.env.height / 2: dy = -np.sign(dy) * (self.env.height - abs(dy))
        self.move(int(np.sign(dx)), int(np.sign(dy)))

    def move(self, dx, dy):
        if dx == 0 and dy == 0: return
        self.x = (self.x + dx + self.env.width) % self.env.width
        self.y = (self.y + dy + self.env.height) % self.env.height
        self.energy -= self.env.params['move_energy_cost']

    def reproduce(self):
        if self.energy >= self.env.params['reproduce_energy_req']:
            self.energy -= self.env.params['reproduce_energy_cost']
            empty_neighbors = self.env.get_empty_neighbors(self.x, self.y)
            if empty_neighbors:
                nx, ny = random.choice(empty_neighbors)
                child_brain = None
                if self.brain:
                    child_brain = self.brain.copy()
                    child_brain.mutate(self.env.params['mutation_rate'] / 100.0)
                child_class = type(self)
                child = child_class(Animal._id_counter, nx, ny, self.env, self.use_ai, self.brain.lr if self.brain else 0.1, self.brain.gamma if self.brain else 0.9, self.brain.epsilon if self.brain else 0.1, initial_brain=child_brain)
                return child
        return None

    def step(self):
        """1ステップの行動サイクル。AIの有無で処理を分岐。"""
        self.energy -= self.env.params['energy_decay_rate']
        if self.energy <= 0: return

        # --- バグ修正: self.brainの存在チェックを明確化 ---
        if self.use_ai and self.brain:
            # AIがオンの場合の処理
            state = self.env.get_state_for_animal(self)
            action = self.brain.choose_action(state)
            reward = self.perform_action(action)
            next_state = self.env.get_state_for_animal(self)
            self.brain.learn(state, action, reward, next_state)
        else:
            # AIがオフの場合の処理
            self.simple_behavior()
        # ---------------------------------------------

    def perform_action(self, action_index):
        reward = self.env.params.get('survival_reward', 0.5)
        if 0 <= action_index <= 7:
            dx = [-1, 0, 1, -1, 1, -1, 0, 1][action_index]
            dy = [-1, -1, -1, 0, 0, 1, 1, 1][action_index]
            self.move(dx, dy)
        elif action_index == 8:
            reward += self.eat()
        return reward

class Herbivore(Animal):
    def __init__(self, animal_id, x, y, env, use_ai, lr, gamma, epsilon, initial_brain=None):
        super().__init__(animal_id, x, y, env, use_ai, lr, gamma, epsilon, initial_brain)
        self.species = "Herbivore"

    def eat(self):
        pos = (self.x, self.y)
        if pos in self.env.plants:
            self.env.plants.remove(pos)
            self.energy += self.env.params['herbivore_energy_gain']
            return 15.0
        return -1.0

    def simple_behavior(self):
        predator = self.env.find_nearest(self, 'Carnivore', self.env.params['observation_radius'])
        if predator:
            self.move_away_from((predator.x, predator.y))
            return
        plant_pos = self.env.find_nearest_plant_pos(self.x, self.y, self.env.params['observation_radius'])
        if plant_pos:
            if self.x == plant_pos[0] and self.y == plant_pos[1]:
                self.eat()
            else:
                self.move_towards(plant_pos)
            return
        self.move(random.choice([-1, 0, 1]), random.choice([-1, 0, 1]))

class Carnivore(Animal):
    def __init__(self, animal_id, x, y, env, use_ai, lr, gamma, epsilon, initial_brain=None):
        super().__init__(animal_id, x, y, env, use_ai, lr, gamma, epsilon, initial_brain)
        self.species = "Carnivore"

    def eat(self):
        prey = self.env.find_nearest(self, 'Herbivore', 1)
        if prey:
            prey.energy = 0
            self.energy += self.env.params['carnivore_energy_gain']
            coop_bonus = 0
            helpers = self.env.get_entities_in_radius(self.x, self.y, 3, 'Carnivore')
            if len(helpers) > 1:
                coop_bonus = 15.0
            return 30.0 + coop_bonus
        return -1.0

    def simple_behavior(self):
        # eat()は報酬を返すので、成功したかどうかは > 0 で判定
        if self.eat() > 0:
            return
        prey = self.env.find_nearest(self, 'Herbivore', self.env.params['observation_radius'])
        if prey:
            self.move_towards((prey.x, prey.y))
            return
        self.move(random.choice([-1, 0, 1]), random.choice([-1, 0, 1]))
