from datetime import datetime
from pathlib import Path
import unittest
from unittest.mock import patch

from monitoring.threshold_monitor import ThresholdMonitor


def make_sample(current, motor_index=1, program="R1_PG70", torque=8.0):
    sample = {
        "timestamp": datetime(2026, 8, 12, 8, 10, 22),
        "program": program,
    }

    for index in range(1, 7):
        sample[f"iqarm_{index}"] = 0.0
        sample[f"trqnm_{index}"] = 0.0

    sample[f"iqarm_{motor_index}"] = current
    sample[f"trqnm_{motor_index}"] = torque
    return sample


def build_monitor():
    thresholds = {f"JT{i}": 10.0 for i in range(1, 7)}
    return ThresholdMonitor(thresholds=thresholds)


class ThresholdMonitorTests(unittest.TestCase):
    def test_positive_and_negative_current(self):
        monitor = build_monitor()

        self.assertEqual(
            monitor.evaluate_sample(
                make_sample(9.0),
                robot_id="R01",
                program="R1_PG70",
                timestamp=datetime(2026, 8, 12, 8, 10, 22),
            ),
            [],
        )
        self.assertEqual(
            monitor.evaluate_sample(
                make_sample(-9.0),
                robot_id="R01",
                program="R1_PG70",
                timestamp=datetime(2026, 8, 12, 8, 10, 23),
            ),
            [],
        )

        self.assertEqual(
            len(
                monitor.evaluate_sample(
                    make_sample(11.0),
                    robot_id="R01",
                    program="R1_PG70",
                    timestamp=datetime(2026, 8, 12, 8, 10, 24),
                )
            ),
            1,
        )

        second_alert = monitor.evaluate_sample(
            make_sample(-11.0),
            robot_id="R01",
            program="R1_PG70",
            timestamp=datetime(2026, 8, 12, 8, 10, 25),
        )
        self.assertEqual(second_alert, [])

    def test_continuous_exceedance_does_not_spam(self):
        monitor = build_monitor()

        first = monitor.evaluate_sample(
            make_sample(11.0),
            robot_id="R01",
            program="R1_PG70",
            timestamp=datetime(2026, 8, 12, 8, 10, 22),
        )
        second = monitor.evaluate_sample(
            make_sample(12.0),
            robot_id="R01",
            program="R1_PG70",
            timestamp=datetime(2026, 8, 12, 8, 10, 23),
        )
        third = monitor.evaluate_sample(
            make_sample(13.0),
            robot_id="R01",
            program="R1_PG70",
            timestamp=datetime(2026, 8, 12, 8, 10, 24),
        )
        fourth = monitor.evaluate_sample(
            make_sample(14.0),
            robot_id="R01",
            program="R1_PG70",
            timestamp=datetime(2026, 8, 12, 8, 10, 25),
        )

        self.assertEqual(len(first), 1)
        self.assertEqual(second, [])
        self.assertEqual(third, [])
        self.assertEqual(fourth, [])

    def test_reset_then_new_crossing_creates_new_alert(self):
        monitor = build_monitor()

        monitor.evaluate_sample(
            make_sample(11.0),
            robot_id="R01",
            program="R1_PG70",
            timestamp=datetime(2026, 8, 12, 8, 10, 22),
        )
        monitor.evaluate_sample(
            make_sample(12.0),
            robot_id="R01",
            program="R1_PG70",
            timestamp=datetime(2026, 8, 12, 8, 10, 23),
        )
        monitor.evaluate_sample(
            make_sample(8.0),
            robot_id="R01",
            program="R1_PG70",
            timestamp=datetime(2026, 8, 12, 8, 10, 24),
        )

        second_cycle = monitor.evaluate_sample(
            make_sample(11.0),
            robot_id="R01",
            program="R1_PG70",
            timestamp=datetime(2026, 8, 12, 8, 10, 25),
        )

        self.assertEqual(len(second_cycle), 1)

    def test_threshold_alert_stores_signed_current(self):
        from database import database as db_module

        db_path = Path.cwd() / "storage" / "test_threshold.db"
        if db_path.exists():
            db_path.unlink()

        try:
            with patch.object(db_module, "DATABASE_PATH", db_path):
                db = db_module.RobotDatabase()
                db.insert_threshold_alert(
                    timestamp=datetime(2026, 8, 12, 8, 10, 22),
                    robot_id="R01",
                    motor="JT2",
                    program="R1_PG70",
                    current=-18.4,
                    torque=4.2,
                    current_threshold=15.0,
                    message="JT2 current exceeded rated value",
                )
                db.commit()

                alerts = db.get_recent_threshold_alerts(limit=10)
                self.assertEqual(len(alerts), 1)
                self.assertEqual(float(alerts.iloc[0]["current"]), -18.4)
                self.assertEqual(float(alerts.iloc[0]["absolute_current"]), 18.4)
                self.assertEqual(float(alerts.iloc[0]["current_threshold"]), 15.0)
                db.close()
        finally:
            if db_path.exists():
                db_path.unlink()


if __name__ == "__main__":
    unittest.main()
