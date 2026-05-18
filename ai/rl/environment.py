"""
OpenAI Gym environment for dispatch policy learning.

State:  agent positions, pending orders, zone demand forecasts
Action: assign order X to agent Y (discrete)
Reward: -1 per minute of delivery delay, +10 per on-time delivery,
        -5 per SLA breach, -2 per idle agent-minute
"""
from __future__ import annotations
import numpy as np
import gymnasium as gym
from gymnasium import spaces
from typing import Optional


MAX_AGENTS = 50      # reduced for RL training tractability
MAX_ORDERS = 100
OBS_DIM = MAX_AGENTS * 3 + MAX_ORDERS * 4  # agents: (lat, lng, status), orders: (lat,lng,age,sla)


class DeliveryEnv(gym.Env):
    metadata = {"render_modes": ["human"]}

    def __init__(self, n_agents: int = MAX_AGENTS, max_orders: int = MAX_ORDERS):
        super().__init__()
        self.n_agents = n_agents
        self.max_orders = max_orders

        # Observation: flattened agent + order state, normalized
        self.observation_space = spaces.Box(
            low=-1.0, high=1.0,
            shape=(OBS_DIM,),
            dtype=np.float32,
        )

        # Action: which (agent, order) pair to assign, or "do nothing"
        # Flat encoding: action = agent_idx * max_orders + order_idx
        # action = n_agents * max_orders → do nothing
        self.action_space = spaces.Discrete(n_agents * max_orders + 1)

        self.reset()

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        # Random initial agent positions (normalized 0-1)
        self.agent_positions = self.np_random.uniform(0, 1, (self.n_agents, 2))
        self.agent_status = np.zeros(self.n_agents, dtype=np.int8)  # 0=idle, 1=busy

        # Pending orders
        self.orders = np.zeros((self.max_orders, 4), dtype=np.float32)
        self.order_active = np.zeros(self.max_orders, dtype=bool)

        self.timestep = 0
        self.total_reward = 0.0
        self._spawn_orders(n=10)

        return self._get_obs(), {}

    def step(self, action: int):
        self.timestep += 1
        reward = 0.0

        # Decode action
        do_nothing = (action == self.n_agents * self.max_orders)

        if not do_nothing:
            agent_idx = action // self.max_orders
            order_idx = action % self.max_orders

            if (self.agent_status[agent_idx] == 0
                    and self.order_active[order_idx]):
                # Valid assignment
                self.agent_status[agent_idx] = 1
                self.order_active[order_idx] = False

                # Reward: penalize distance, reward assignment
                dist = np.linalg.norm(
                    self.agent_positions[agent_idx] - self.orders[order_idx, :2]
                )
                reward += 5.0 - dist * 10.0  # closer is better

                # Simulate delivery (agent becomes idle next N steps)
        else:
            reward -= 0.1  # small penalty for inaction

        # Age orders (SLA pressure)
        self.orders[self.order_active, 2] += 1  # increment age
        # SLA breach (age > sla_threshold)
        breached = self.order_active & (self.orders[:, 2] > self.orders[:, 3])
        if breached.any():
            reward -= 5.0 * breached.sum()

        # Penalize idle agents
        idle_count = (self.agent_status == 0).sum()
        reward -= 0.05 * idle_count

        # Occasionally free up agents and spawn new orders
        if self.timestep % 5 == 0:
            busy = np.where(self.agent_status == 1)[0]
            if len(busy) > 0:
                self.agent_status[busy[0]] = 0  # complete delivery
                reward += 10.0  # on-time delivery bonus

        if self.timestep % 3 == 0:
            self._spawn_orders(n=2)

        self.total_reward += reward
        terminated = self.timestep >= 500
        return self._get_obs(), reward, terminated, False, {"total_reward": self.total_reward}

    def _get_obs(self) -> np.ndarray:
        agent_obs = np.concatenate([
            self.agent_positions.flatten(),
            self.agent_status.astype(np.float32),
        ])
        order_obs = self.orders.flatten()
        obs = np.concatenate([agent_obs, order_obs])
        # Pad if needed
        if len(obs) < OBS_DIM:
            obs = np.pad(obs, (0, OBS_DIM - len(obs)))
        return obs[:OBS_DIM].astype(np.float32)

    def _spawn_orders(self, n: int = 1):
        for _ in range(n):
            empty = np.where(~self.order_active)[0]
            if len(empty) == 0:
                break
            idx = empty[0]
            self.orders[idx] = [
                self.np_random.uniform(0, 1),   # dest_lat (normalized)
                self.np_random.uniform(0, 1),   # dest_lng
                0,                               # age
                self.np_random.integers(15, 45), # sla_steps
            ]
            self.order_active[idx] = True
