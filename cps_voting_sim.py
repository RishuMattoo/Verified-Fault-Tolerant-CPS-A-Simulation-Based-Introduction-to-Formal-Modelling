from enum import Enum
from collections import Counter


class Mode(Enum):
    NORMAL = 0
    SILENT = 1
    OUTLIER = 2


class SensorNode:
    def __init__(self, sensor_id: int, mode: Mode):
        self.sensor_id = sensor_id
        self.mode = mode

    def produce_value(self, round_no: int) -> int | None:
        """
        Return the sensor's value for this round.
        None represents a silent sensor (no message).
        """
        if self.mode == Mode.SILENT:
            return None

        # NORMAL sensors always produce 1 (the "correct" value).
        # OUTLIER sensors always produce 2 (a wrong/outlier value)

        if self.mode == Mode.NORMAL:
            return 1
        elif self.mode == Mode.OUTLIER:
            return 2
        else:
            return None


class Coordinator:
    def __init__(self):
        self.round_counter = 0
        self.fault_happened = False
        self.fault_round = -1

    def start_round(self):
        self.round_counter = (self.round_counter + 1) % 3

    def collect_and_vote(self, sensor_values: dict[int, int | None]) -> dict:
        """
        sensor_values: dict from sensor_id -> value or None (silent).
        Returns a dict with:
          - output
          - agreed_count
          - correct_output (True/False)
        """
        # Filter out silent sensors
        present = {sid: v for sid, v in sensor_values.items() if v is not None}

        # Count values
        counts = Counter(present.values())

        output = -1
        agreed_count = 0
        correct_output = False

        if counts:
            # Find most common value and its count
            value, cnt = counts.most_common(1)[0]
            if cnt >= 2:
                output = value
                agreed_count = cnt
                correct_output = (value == 1)  # 1 is the "correct" consensus value

        return {
            "output": output,
            "agreed_count": agreed_count,
            "correct_output": correct_output,
            "present": present,
        }


def run_scenario(name: str, modes: dict[int, Mode], rounds: int = 5):
    print(f"\n=== Scenario: {name} ===")
    # Create sensors
    sensors = {
        sid: SensorNode(sid, mode)
        for sid, mode in modes.items()
    }
    coord = Coordinator()

    for r in range(rounds):
        coord.start_round()
        round_no = coord.round_counter

        # Collect values
        sensor_values: dict[int, int | None] = {}
        for sid, sensor in sensors.items():
            val = sensor.produce_value(round_no)
            sensor_values[sid] = val

        # Simple fault detection (single-fault model)
        if not coord.fault_happened:
            # Fault if any sensor is not NORMAL
            for sid, sensor in sensors.items():
                if sensor.mode != Mode.NORMAL:
                    coord.fault_happened = True
                    coord.fault_round = round_no
                    break

        result = coord.collect_and_vote(sensor_values)

        # Print round summary
        print(f"\nRound {r + 1} (round_counter={round_no}):")
        for sid in sorted(sensors.keys()):
            v = sensor_values[sid]
            mode = sensors[sid].mode.name
            if v is None:
                print(f"  Sensor {sid}: mode={mode}, value=SILENT")
            else:
                print(f"  Sensor {sid}: mode={mode}, value={v}")

        print(
            f"  Coordinator: output={result['output']}, "
            f"agreed_count={result['agreed_count']}, "
            f"correct_output={result['correct_output']}"
        )

        # Simple bounded-resilience check printed for illustration
        if coord.fault_happened:
            # Bounded to 2 rounds after fault, like UPPAAL query
            distance = (round_no - coord.fault_round) % 3
            if distance == 2:
                print(
                    "  [Resilience check] Two rounds after fault: "
                    f"correct_output={result['correct_output']}"
                )


if __name__ == "__main__":
    # Scenario 1: all sensors normal (no fault)
    run_scenario(
        "All NORMAL",
        modes={1: Mode.NORMAL, 2: Mode.NORMAL, 3: Mode.NORMAL},
        rounds=5,
    )

    # Scenario 2: Sensor 3 is SILENT (single-node silent failure)
    run_scenario(
        "Sensor 3 SILENT",
        modes={1: Mode.NORMAL, 2: Mode.NORMAL, 3: Mode.SILENT},
        rounds=5,
    )

    # Scenario 3: Sensor 3 is OUTLIER (single-node outlier failure)
    run_scenario(
        "Sensor 3 OUTLIER",
        modes={1: Mode.NORMAL, 2: Mode.NORMAL, 3: Mode.OUTLIER},
        rounds=5,
    )