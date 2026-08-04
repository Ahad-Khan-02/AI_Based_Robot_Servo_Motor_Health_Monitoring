"""
==========================================================
Collect Data
AI-Based Robot Servo Motor Health Monitoring
==========================================================

Purpose:
- Connect to Kawasaki Robot
- Collect raw robot data
- Store raw data into SQLite
- No AI
- No Prediction
- No Dashboard
==========================================================
"""

import asyncio
import logging
from typing import Any

from config.settings import (
    CURRENT_PREFIX,
    LOOP_INTERVAL,
    ROBOT_ID,
    NUM_MOTORS,
    TORQUE_PREFIX,
)

from data.robot_collector import RobotCollector
from database.database import RobotDatabase


logger = logging.getLogger(__name__)


class DataCollector:
    """
    Collects live data from the Kawasaki robot and stores
    it into the SQLite database.
    """

    def __init__(self) -> None:
        """Initialize robot collector and database."""

        self.collector = RobotCollector()
        self.database = RobotDatabase()

    async def initialize(self) -> None:
        """
        Establish connection with the robot.
        """

        logger.info("=" * 60)
        logger.info("Initializing Data Collector...")
        logger.info("Connecting to Kawasaki Robot...")

        await self.collector.connect()

        logger.info("Robot connected successfully.")
        logger.info("=" * 60)

    async def shutdown(self) -> None:
        """
        Safely close robot connection and database.
        """

        logger.info("Shutting down Data Collector...")

        try:

            if self.collector.is_connected():

                await self.collector.disconnect()

                logger.info("Robot disconnected.")

        except Exception:

            logger.exception("Failed to disconnect robot.")

        try:

            self.database.commit()

            self.database.close()

            logger.info("Database connection closed.")

        except Exception:

            logger.exception("Failed to close database.")

        logger.info("Shutdown completed.")

    def validate_sample(
        self,
        sample: dict[str, Any] | None
    ) -> bool:
        """
        Validate robot sample before storing.

        Returns
        -------
        bool
            True if sample is valid.
        """

        if sample is None:

            logger.warning("Received empty sample.")

            return False

        required = [

            "timestamp",

            "program"

        ]

        for field in required:

            if field not in sample:

                logger.warning(
                    "Missing required field: %s",
                    field
                )

                return False

        for i in range(1, NUM_MOTORS + 1):

            if f"{CURRENT_PREFIX}_{i}" not in sample:

                logger.warning(
                    "Missing %s_%s",
                    CURRENT_PREFIX,
                    i
                )

                return False

            if f"{TORQUE_PREFIX}_{i}" not in sample:

                logger.warning(
                    "Missing %s_%s",
                    TORQUE_PREFIX,
                    i
                )

                return False

        return True

    def save_sample(
        self,
        sample: dict[str, Any]
    ) -> None:
        """
        Save a validated robot sample into SQLite.
        """

        sample["program"] = str(sample["program"]).strip().upper()

        iqarm = [

            sample[f"{CURRENT_PREFIX}_{i}"]

            for i in range(1, NUM_MOTORS + 1)

        ]

        trqnm = [

            sample[f"{TORQUE_PREFIX}_{i}"]

            for i in range(1, NUM_MOTORS + 1)

        ]

        try:

            self.database.insert_raw_data(

                robot_id=ROBOT_ID,

                timestamp=sample["timestamp"],

                program=sample["program"],

                iqarm=iqarm,

                trqnm=trqnm,

            )

            self.database.commit()

        except Exception:

            logger.exception(
                "Failed to save sample into database."
            )


    async def run(self) -> None:
        """
        Main data collection loop.
        """

        await self.initialize()

        logger.info("Starting live data collection...")

        try:

            while True:

                try:

                    sample = await self.collector.get_sample()

                except Exception:

                    logger.exception(
                        "Failed to retrieve data from robot."
                    )

                    await asyncio.sleep(LOOP_INTERVAL)

                    continue

                if not self.validate_sample(sample):

                    await asyncio.sleep(LOOP_INTERVAL)

                    continue

                self.save_sample(sample)

                logger.info(
                    "%s | %s | Sample Saved",
                    sample["timestamp"],
                    sample["program"]
                )

                await asyncio.sleep(LOOP_INTERVAL)

        except KeyboardInterrupt:

            logger.info("Data collection stopped by user.")

        except Exception:

            logger.exception(
                "Unexpected error during data collection."
            )

        finally:

            await self.shutdown()


async def main() -> None:
    """
    Application entry point.
    """

    collector = DataCollector()

    await collector.run()


if __name__ == "__main__":

    logging.basicConfig(

        level=logging.INFO,

        format="%(asctime)s | %(levelname)-8s | %(message)s",

        datefmt="%Y-%m-%d %H:%M:%S"

    )

    try:

        asyncio.run(main())

    except KeyboardInterrupt:

        logger.info("Application terminated by user.")

    except Exception:

        logger.exception("Fatal application error.")