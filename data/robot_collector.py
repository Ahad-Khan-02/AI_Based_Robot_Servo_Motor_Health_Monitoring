"""
==========================================================
Robot Collector
AI-Based Robot Motor Current Waveform Monitoring
==========================================================

Responsible for:

- Connecting to Kawasaki Robot
- Logging into AS Shell
- Reading Program
- Reading IQARM
- Reading TRQNM
- Returning one robot sample

No AI.
No Database.
No Dashboard.
"""

import asyncio
import logging
import re
from datetime import datetime

import telnetlib3

from config.settings import (
    ROBOT_IP,
    ROBOT_PORT,
    USERNAME,
    READ_TIMEOUT,
    NUM_MOTORS,
    CURRENT_PREFIX,
    TORQUE_PREFIX,
)

logger = logging.getLogger(__name__)

class RobotCollector:

    def __init__(self):

        self.reader = None
        self.writer = None

        self.connected = False

    async def connect(self):
        """
        Connect to Kawasaki controller.
        """

        logger.info("Connecting to robot...")

        self.reader, self.writer = await telnetlib3.open_connection(
            ROBOT_IP,
            ROBOT_PORT,
            encoding=None
        )

        await self.reader.readuntil(b"login:")

        self.send_line(USERNAME)

        await self.writer.drain()

        await self.read_until_prompt()

        self.connected = True

        logger.info("Robot connected successfully.")
    
    async def disconnect(self):

        if self.writer:

            self.writer.close()

            logger.info("Robot disconnected.")

        self.connected = False

    def is_connected(self):
        """
        Returns connection state.
        """

        return self.connected

    def send_line(self, text):

        self.writer.write(

            text.encode("ascii") + b"\r\n"

        )

    async def read_until_prompt(self):

        response = ""

        while True:

            try:

                data = await asyncio.wait_for(

                    self.reader.read(200),

                    timeout=READ_TIMEOUT

                )

            except asyncio.TimeoutError:

                break

            if not data:

                break

            response += data.decode(

                "ascii",

                errors="ignore"

            )

            if ">" in response:

                break

        return response
    
    async def send_command(self, command):
        """
        Send a command to the Kawasaki AS shell and
        return the cleaned response.
        """

        self.send_line(command)

        await self.writer.drain()

        response = ""

        while True:

            try:

                data = await asyncio.wait_for(
                    self.reader.read(500),
                    timeout=READ_TIMEOUT
                )

            except asyncio.TimeoutError:
                break

            if not data:
                break

            response += data.decode(
                "ascii",
                errors="ignore"
            )

            if ">" in response:
                break

        clean = []

        for line in response.splitlines():

            line = line.strip()

            if (
                not line
                or line == command
                or line == ">"
            ):
                continue

            clean.append(line)

        return "\n".join(clean)
    
    @staticmethod
    def to_float(value):
        """
        Convert robot response to float.
        """

        try:
            return float(value)

        except (ValueError, TypeError):

            logger.warning(
                f"Unable to parse numeric value: {value}"
            )

            return None
        
    async def sample_function_per_axis(
        self,
        function_name
    ):
        """
        Read one robot variable
        (IQARM or TRQNM)
        from every motor.
        """

        values = []

        for axis in range(1, NUM_MOTORS + 1):

            response = await self.send_command(
                f"TYPE {function_name}({axis})"
            )

            values.append(
                self.to_float(response)
            )

        return values
    
    async def get_active_program(self):
        """
        Get the currently active robot program.

        Returns
        -------
        str
            Program name, IDLE or UNKNOWN.
        """

        response = await self.send_command("STATUS")

        match = re.search(
            r"Program name\s+Priority\s+Step No\.\s*\n\s*(\S+)",
            response,
            re.IGNORECASE
        )

        if match:
            return match.group(1)

        if "program name" in response.lower():
            return "IDLE"

        return "UNKNOWN"
    
    
    async def get_sample(self):
        """
        Collect one complete robot sample.

        Returns
        -------
        dict
            Robot sample containing timestamp,
            program, currents and torques.
        """

        program = await self.get_active_program()

        iqarm_values = await self.sample_function_per_axis(
            CURRENT_PREFIX
        )

        trqnm_values = await self.sample_function_per_axis(
            TORQUE_PREFIX
        )

        timestamp = datetime.now()

        sample = {

            "timestamp": timestamp,

            "program": program

        }

        for i in range(NUM_MOTORS):

            sample[f"{CURRENT_PREFIX}_{i+1}"] = iqarm_values[i]

            sample[f"{TORQUE_PREFIX}_{i+1}"] = trqnm_values[i]

        logger.debug(sample)

        return sample
    
    