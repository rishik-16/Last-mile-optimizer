"""Train PPO dispatch agent. Run: python -m ai.rl.train_ppo"""
import os
from stable_baselines3 import PPO
from stable_baselines3.common.env_checker import check_env
from stable_baselines3.common.vec_env import DummyVecEnv, SubprocVecEnv
from stable_baselines3.common.callbacks import EvalCallback, CheckpointCallback
from ai.rl.environment import DeliveryEnv

MODEL_DIR = os.path.join(os.path.dirname(__file__), "models")


def train(total_timesteps: int = 1_000_000, n_envs: int = 4):
    os.makedirs(MODEL_DIR, exist_ok=True)

    # Parallel environments for faster training
    def make_env():
        return DeliveryEnv()

    train_env = SubprocVecEnv([make_env for _ in range(n_envs)])
    eval_env = DummyVecEnv([make_env])

    model = PPO(
        "MlpPolicy",
        train_env,
        learning_rate=3e-4,
        n_steps=2048,
        batch_size=64,
        n_epochs=10,
        gamma=0.99,
        gae_lambda=0.95,
        clip_range=0.2,
        ent_coef=0.01,
        vf_coef=0.5,
        max_grad_norm=0.5,
        verbose=1,
        tensorboard_log=os.path.join(MODEL_DIR, "tensorboard"),
    )

    callbacks = [
        EvalCallback(
            eval_env,
            eval_freq=10_000,
            n_eval_episodes=10,
            best_model_save_path=MODEL_DIR,
            verbose=1,
        ),
        CheckpointCallback(
            save_freq=50_000,
            save_path=os.path.join(MODEL_DIR, "checkpoints"),
        ),
    ]

    model.learn(total_timesteps=total_timesteps, callback=callbacks)
    model.save(os.path.join(MODEL_DIR, "ppo_dispatch_final"))
    print(f"Model saved to {MODEL_DIR}/ppo_dispatch_final.zip")

    train_env.close()
    eval_env.close()
    return model


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--steps", type=int, default=1_000_000)
    parser.add_argument("--envs", type=int, default=4)
    args = parser.parse_args()
    train(args.steps, args.envs)
