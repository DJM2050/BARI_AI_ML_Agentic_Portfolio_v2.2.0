"""Command-line simulation entry point."""
from .core import ActionClass, PolicyEngine, SimulationExecutor
from .digital_twin import DigitalTwinProjector
from .simulator import demo_observations


def main() -> None:
    policy = PolicyEngine()
    executor = SimulationExecutor()
    projector = DigitalTwinProjector()
    for observation in demo_observations():
        observation.validate()
        state = projector.project(observation)
        decision = policy.decide(
            action="record_observation",
            target_id=observation.source_id,
            action_class=ActionClass.OBSERVE,
        )
        result = executor.execute(decision)
        print(
            f"{observation.domain.value}: {observation.metric}={observation.value} "
            f"{observation.unit} | twin={state.risk_level.value} | {result['execution']}"
        )


if __name__ == "__main__":
    main()
