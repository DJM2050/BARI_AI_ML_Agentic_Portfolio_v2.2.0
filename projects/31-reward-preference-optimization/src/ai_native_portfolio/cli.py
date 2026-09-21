from __future__ import annotations

from .reward_optimization import PreferenceExample, train_reward_model, pairwise_accuracy, policy_select

from .project_runtime import run_with_evidence

def demo():
    examples = [PreferenceExample((1.0, 1.0), (0.0, 0.0)), PreferenceExample((0.8, 1.0), (0.2, 0.1))]
    weights = train_reward_model(examples, 2, 30)
    return {'weights': weights, 'pairwise_accuracy': pairwise_accuracy(weights, examples), 'policy': policy_select(weights, [('safe', (1.0, 1.0)), ('weak', (0.1, 0.1))])}

def main() -> None:
    import json
    payload = run_with_evidence('reward-optimization', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
