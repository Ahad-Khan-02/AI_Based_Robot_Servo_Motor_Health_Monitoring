import asyncio
import logging

from config.settings import (
    LOOP_INTERVAL,
    ROBOT_ID
)

from database.database import RobotDatabase
from data.robot_collector import RobotCollector
from models.prediction_engine import PredictionEngine
from preprocessing.encoder import ProgramEncoder


class RobotMonitor:

    def __init__(self):
        logging.info("Starting Robot Monitor...")
        self.database = RobotDatabase()
        self.collector = RobotCollector()
        self.engine = PredictionEngine()
        self.encoder = ProgramEncoder()
        self.encoder.load()

    async def initialize(self):
        logging.info("Connecting to robot...")
        await self.collector.connect()
        logging.info("Robot connected.")

    async def shutdown(self):
        logging.info("Shutting down...")
        await self.collector.disconnect()
        self.database.close()

    async def run(self):
        await self.initialize()
        try:
            while True:
                sample = await self.collector.get_sample()
                sample["program_encoded"] = self.encoder.encode(
                    sample["program"]
                )
                self.database.insert_raw_data(sample)
                prediction = self.engine.add_sample(
                    sample
                )
                if prediction is None:
                    await asyncio.sleep(
                        LOOP_INTERVAL
                    )
                    continue
                self.database.insert_prediction(
                    prediction
                )
                for alert in prediction["alerts"]:
                    self.database.insert_alert(
                        robot_id=ROBOT_ID,
                        timestamp=prediction["timestamp"],
                        program=prediction["program"],
                        level=alert["level"],
                        motor=alert["motor"],
                        message=alert["message"]
                    )
                await asyncio.sleep(
                    LOOP_INTERVAL
                )
        except KeyboardInterrupt:
            logging.info("Stopping monitor...")
        except Exception as e:
            logging.exception(e)
        finally:
            await self.shutdown()
    
    async def main():
        monitor = RobotMonitor()
        await monitor.run()

if __name__ == "__main__":
    asyncio.run(main())

    