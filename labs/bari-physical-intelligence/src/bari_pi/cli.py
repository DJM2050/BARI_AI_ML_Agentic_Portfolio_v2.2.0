"""Command-line simulation entry point."""
from .core import ActionClass, PolicyEngine, SimulationExecutor
from .simulator import demo_observations


def main() -> None:
    policy = PolicyEngine()
    executor = SimulationExecutor()
    for observation in demo_observations():
        observation.validate()
        decision = policy.decide(
            action="record_observation",
            target_id=observation.source_id,
            action_class=ActionClass.OBSERVE,
        )
        result = executor.execute(decision)
        print(f"{observation.domain.value}: {observation.metric}={observation.value} {observation.unit} -> {result['execution']}")


if __name__ == "__main__":
    main()
