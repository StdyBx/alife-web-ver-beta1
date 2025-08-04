# brain.py
import random
import numpy as np

class QLearningBrain:
    """
    Q学習による知能を実装するクラス。
    Qテーブルを持ち、経験から行動価値を学習する。
    """
    def __init__(self, num_actions, learning_rate=0.1, discount_factor=0.9, exploration_rate=0.1):
        self.q_table = {}
        self.num_actions = num_actions
        self.lr = learning_rate
        self.gamma = discount_factor
        self.epsilon = exploration_rate

    def get_q_values(self, state):
        """状態に対するQ値のリストを取得する。存在しない場合はゼロで初期化。"""
        if state not in self.q_table:
            # 状態空間を節約するため、値が全てゼロのときは空のリストを返すことも検討できるが、
            # ここではシンプルにゼロ配列を生成する。
            self.q_table[state] = np.zeros(self.num_actions)
        return self.q_table[state]

    def choose_action(self, state):
        """ε-greedy法に基づいて行動を選択する。"""
        q_values = self.get_q_values(state)

        # Q値が全て同じ（特に全て0で未学習）の場合、ランダムに行動を選択して探索を促す
        if np.all(q_values == q_values[0]):
            return random.randrange(self.num_actions)

        if random.random() < self.epsilon:
            return random.randrange(self.num_actions)  # 探索 (Exploration)
        else:
            return np.argmax(q_values)  # 活用 (Exploitation)

    def learn(self, state, action, reward, next_state):
        """Q学習の更新式に基づいてQテーブルを更新する。"""
        old_q = self.get_q_values(state)[action]
        future_q = np.max(self.get_q_values(next_state))
        
        new_q = old_q + self.lr * (reward + self.gamma * future_q - old_q)
        
        self.q_table[state][action] = new_q

    def copy(self):
        """自身のコピー（Qテーブルを含む）を作成する。"""
        new_brain = QLearningBrain(self.num_actions, self.lr, self.gamma, self.epsilon)
        # 共有を避けるためディープコピーする
        new_brain.q_table = {k: v.copy() for k, v in self.q_table.items()}
        return new_brain

    def mutate(self, mutation_rate, mutation_strength=0.05):
        """
        突然変異：Qテーブルの一部に小さな正規分布ノイズを加える。
        mutation_rate: 変異が起こるQ値エントリの割合
        mutation_strength: 変異の強さ（ノイズの標準偏差）
        """
        for state in self.q_table:
            if random.random() < mutation_rate:
                noise = np.random.normal(0, mutation_strength, self.num_actions)
                self.q_table[state] += noise
