"""
==========================================================
Run Monitor
AI-Based Robot Motor Current Waveform Monitoring
==========================================================

Main application responsible for:

- Connecting to the Kawasaki robot
- Collecting live robot data
- Saving raw data
- Running AI prediction
- Saving predictions
- Saving alerts
- Automatic reconnection
- Graceful shutdown

Author : Ahad
==========================================================
"""

import asyncio
import logging

from config.settings import (
    LOOP_INTERVAL,
    ROBOT_ID,
    NUM_MOTORS
)

from database.database import RobotDatabase
from data.robot_collector import RobotCollector
from models.prediction_engine import PredictionEngine
from preprocessing.encoder import ProgramEncoder
from analytics.summary_generator import SummaryGenerator
from monitoring.threshold_monitor import ThresholdMonitor
from config.settings import CURRENT_PREFIX,TORQUE_PREFIX



# ==========================================================
# Logger
# ==========================================================

logger = logging.getLogger(__name__)


# ==========================================================
# Robot Monitor
# ==========================================================

class RobotMonitor:

    """
    Main orchestrator for the complete monitoring system.
    """

    def __init__(self):

        logger.info("Initializing Robot Monitor...")

        # -----------------------------------------
        # Database
        # -----------------------------------------

        self.database = RobotDatabase()

        # -----------------------------------------
        # Hourly Summary Generator
        # -----------------------------------------

        self.summary_generator = SummaryGenerator(
            self.database
        )
        self.summary_generator.generate_latest_hour()

        # -----------------------------------------
        # Robot Collector
        # -----------------------------------------

        self.collector = RobotCollector()

        # -----------------------------------------
        # Prediction Engine
        # -----------------------------------------

        self.engine = PredictionEngine()

        # -----------------------------------------
        # Program Encoder
        # -----------------------------------------

        self.encoder = ProgramEncoder()
        self.encoder.load()

        # -----------------------------------------
        # Engineering Threshold Monitor
        # -----------------------------------------

        self.threshold_monitor = ThresholdMonitor()

        logger.info("Robot Monitor initialized successfully.")

    # ======================================================
    # Initialize
    # ======================================================

    async def initialize(self):
        """
        Initialize application resources and
        connect to the robot.
        """

        logger.info("Performing startup checks...")

        try:

            logger.info("Connecting to robot...")

            await self.collector.connect()

            logger.info("Robot connection established.")

            logger.info("Startup completed successfully.")

        except Exception:

            logger.exception(
                "Unable to initialize Robot Monitor."
            )

            raise

    # ======================================================
    # Shutdown
    # ======================================================

    async def shutdown(self):
        """
        Gracefully shut down the application.
        """

        logger.info("Shutting down Robot Monitor...")

        try:

            if self.collector.is_connected():

                await self.collector.disconnect()

                logger.info("Robot disconnected.")

        except Exception:

            logger.exception(
                "Error while disconnecting robot."
            )

        try:

            self.database.commit()

            self.database.close()

            logger.info("Database connection closed.")

        except Exception:

            logger.exception(
                "Error while closing database."
            )

        logger.info("Shutdown complete.")


    # ======================================================
    # Collect Sample
    # ======================================================

    async def collect_sample(self):
        """
        Collect one sample from the robot and encode
        the active program.
        """

        sample = await self.collector.get_sample()

        program = self.encoder.normalize_program(
            sample["program"]
        )

        sample["program"] = program

        encoded = self.encoder.lookup(program)
        if program == "UNKNOWN" or encoded is None:

            logger.warning(
                "Unknown program received from robot; sample will not be scored."
            )

            sample["program_encoded"] = -1

        else:

            sample["program_encoded"] = encoded

        # The inference encoder is immutable.  New programs are curated and
        # incorporated only by the offline training workflow.

        return sample

    # ======================================================
    # Save Raw Data
    # ======================================================

    def save_raw_data(self, sample):
        """
        Save one raw robot sample into the database.
        """

        iqarm = [
            sample[f"{CURRENT_PREFIX}_{i}"]
            for i in range(1, NUM_MOTORS + 1)
        ]

        trqnm = [
            sample[f"{TORQUE_PREFIX}_{i}"]
            for i in range(1, NUM_MOTORS + 1)
        ]

        self.database.insert_raw_data(
            robot_id=ROBOT_ID,
            timestamp=sample["timestamp"],
            program=sample["program"],
            iqarm=iqarm,
            trqnm=trqnm
        )

    # ======================================================
    # Save Motor Predictions
    # ======================================================

    def save_motor_predictions(self, prediction):
        """
        Save all motor predictions.
        """

        for motor in prediction["motor_results"]:

            self.database.insert_prediction(

                timestamp=prediction["timestamp"],

                robot_id=ROBOT_ID,

                program=prediction["program"],

                motor=motor["motor_name"],

                prediction_type="Motor",

                health=motor["health"],

                status=motor["status"],

                if_score=motor["if_result"].raw_score,

                ae_error=motor["ae_result"].raw_score,

                is_anomaly=int(motor["combined_anomaly"]),

                if_anomaly=int(motor["if_result"].anomaly),
                ae_anomaly=int(motor["ae_result"].anomaly),
                combined_anomaly=int(motor["combined_anomaly"]),
                reason=("combined anomaly" if motor["combined_anomaly"] else "model disagreement or normal")

            )

    # ======================================================
    # Save Overall Prediction
    # ======================================================

    def save_overall_prediction(self, prediction):
        """
        Save overall robot health.
        """

        overall = prediction["overall"]

        self.database.insert_prediction(

            timestamp=prediction["timestamp"],

            robot_id=ROBOT_ID,

            program=prediction["program"],

            motor="Robot",

            prediction_type="Overall",

            health=overall["health"],

            status=overall["status"],

            if_score=overall["if_result"].raw_score,

            ae_error=overall["ae_result"].raw_score,

                is_anomaly=int(overall["combined_anomaly"]),

                if_anomaly=int(overall["if_result"].anomaly),
                ae_anomaly=int(overall["ae_result"].anomaly),
                combined_anomaly=int(overall["combined_anomaly"]),
                reason=("combined anomaly" if overall["combined_anomaly"] else "model disagreement or normal")

        )

    # ======================================================
    # Save Alerts
    # ======================================================

    def save_alerts(self, prediction):
        """
        Save generated alerts.
        """

        for alert in prediction["alerts"]:

            self.database.insert_alert(

                timestamp=prediction["timestamp"],

                robot_id=ROBOT_ID,

                motor=alert["motor"],

                severity=alert["level"],

                message=alert["message"]

            )

    # ======================================================
    # Save Threshold Alerts
    # ======================================================

    def save_threshold_alerts(self, threshold_events):
        """Persist confirmed engineering threshold events."""

        for event in threshold_events:
            self.database.insert_threshold_alert(
                timestamp=event.timestamp,
                robot_id=event.robot_id,
                motor=event.motor,
                program=event.program,
                current=event.current,
                torque=event.torque,
                current_threshold=event.threshold,
                alert_type=event.alert_type,
                message=event.message,
                created_at=event.timestamp,
            )

    # ======================================================
    # Process Sample
    # ======================================================

    def process_sample(self, sample):
        """
        Save raw data, run prediction and store results.
        """

        # Save incoming sample
        self.save_raw_data(sample)

        # Run AI prediction
        prediction = self.engine.add_sample(sample)

        # Run engineering threshold monitoring independently of AI scoring.
        threshold_events = self.threshold_monitor.evaluate_sample(
            sample=sample,
            robot_id=ROBOT_ID,
            program=sample["program"],
            timestamp=sample["timestamp"],
        )

        if prediction is not None:
            # Save prediction results
            self.save_motor_predictions(prediction)

            self.save_overall_prediction(prediction)

            self.save_alerts(prediction)

        if threshold_events:
            self.save_threshold_alerts(threshold_events)

        # Commit everything together
        try:

            self.database.commit()

        except Exception:

            self.database.rollback()

            logger.exception(
                "Database commit failed."
            )

            raise

        # Generate hourly summary if needed
        try:

            self.summary_generator.update_if_needed()

        except Exception:

            logger.exception(
                "Hourly summary generation failed."
            )

        return prediction
            
    # ======================================================
    # Reconnect Robot
    # ======================================================

    async def reconnect_robot(self):
        """
        Attempt to reconnect to the robot controller.
        """

        logger.warning("Attempting robot reconnection...")

        try:

            if self.collector.is_connected():

                await self.collector.disconnect()

        except Exception:

            logger.exception(
                "Error while disconnecting robot."
            )

        await asyncio.sleep(5)

        await self.collector.connect()

        logger.info("Robot reconnected successfully.")

    # ======================================================
    # Monitoring Loop
    # ======================================================

    async def run(self):
        """
        Main monitoring loop.
        """

        await self.initialize()

        logger.info("Monitoring started.")

        try:

            while True:

                try:

                    sample = await self.collect_sample()

                    prediction = self.process_sample(sample)

                    if prediction is not None:

                        logger.info(

                            "Prediction completed | "
                            f"Overall Health = "
                            f"{prediction['overall']['health']:.2f}%"

                        )

                    await asyncio.sleep(LOOP_INTERVAL)

                except (
                    ConnectionError,
                    ConnectionResetError,
                    BrokenPipeError,
                    EOFError,
                    OSError
                ):

                    logger.warning(
                        "Robot communication lost."
                    )

                    await self.reconnect_robot()

                except asyncio.TimeoutError:

                    logger.warning(
                        "Robot communication timeout."
                    )

                    await self.reconnect_robot()

                except Exception:

                    logger.exception(
                        "Unexpected monitoring error."
                    )

                    await asyncio.sleep(2)

        except KeyboardInterrupt:

            logger.info(
                "Keyboard interrupt received."
            )

        finally:

            await self.shutdown()

# ==========================================================
# Main
# ==========================================================

async def main():

    monitor = RobotMonitor()

    await monitor.run()


if __name__ == "__main__":

    logging.basicConfig(

        level=logging.INFO,

        format=(
            "%(asctime)s | "
            "%(levelname)s | "
            "%(message)s"
        )

    )

    asyncio.run(main())
