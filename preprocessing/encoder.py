"""
==========================================================
Program Encoder
AI-Based Robot Motor Current Waveform Monitoring
==========================================================

Custom encoder for robot programs.

Features
--------
✔ Automatic discovery of new programs
✔ Safe encoding
✔ Metadata tracking
✔ Sample counting
✔ Training status
✔ JSON persistence

Author : Ahad
"""

import json
import logging

from config.settings import (
    MODEL_FOLDER,
    MIN_PROGRAM_SAMPLES
)

logger = logging.getLogger(__name__)


class ProgramEncoder:

    def __init__(self):

        self.mapping = {}

        self.metadata = {}

        self.encoder_path = MODEL_FOLDER / "program_encoder.json"

        self.metadata_path = MODEL_FOLDER / "program_metadata.json"

    # --------------------------------------------------
    # Build Initial Encoder
    # --------------------------------------------------

    def fit(self, programs):

        unique = sorted(set(programs))

        self.mapping = {}

        self.metadata = {}

        for index, program in enumerate(unique):

            self.mapping[program] = index

            sample_count = int((programs == program).sum())

            self.metadata[program] = {
                "samples": sample_count,
                "trained": (
                    program != "IDLE"
                    and sample_count >= MIN_PROGRAM_SAMPLES
                )
            }

        logger.info(
            "Program encoder trained successfully."
        )

    # --------------------------------------------------
    # Encode One Program
    # --------------------------------------------------

    def encode(self, program):

        if program not in self.mapping:

            self.add_program(program)

        return self.mapping[program]

    # --------------------------------------------------
    # Encode DataFrame
    # --------------------------------------------------

    def transform(self, df):

        df = df.copy()

        encoded = []

        for program in df["program"]:

            encoded.append(self.encode(program))

            self.update_sample_count(program)

        df["program_encoded"] = encoded

        return df

    # --------------------------------------------------
    # Decode
    # --------------------------------------------------

    def decode(self, value):

        reverse = {

            v: k

            for k, v in self.mapping.items()

        }

        return reverse.get(value, "UNKNOWN")

    # --------------------------------------------------
    # Add New Program
    # --------------------------------------------------

    def add_program(self, program):

        if program in self.mapping:

            return

        new_index = len(self.mapping)

        self.mapping[program] = new_index

        self.metadata[program] = {

            "samples": 0,

            "trained": False

        }

        logger.warning(

            f"New robot program discovered: {program}"

        )

        self.save()

    # --------------------------------------------------
    # Update Sample Count
    # --------------------------------------------------

    def update_sample_count(self, program):

        if program not in self.metadata:

            return

        self.metadata[program]["samples"] += 1

        if (

            self.metadata[program]["samples"]

            >= MIN_PROGRAM_SAMPLES

            and

            not self.metadata[program]["trained"]

            and

            program != "IDLE"

        ):

            logger.info(

                f"{program} has enough samples "

                f"for AI retraining."

            )

    # --------------------------------------------------
    # Check Training Status
    # --------------------------------------------------

    def is_trained(self, program):

        return self.metadata[program]["trained"]

    # --------------------------------------------------
    # Mark Program as Trained
    # --------------------------------------------------

    def mark_as_trained(self, program):

        if program in self.metadata:

            self.metadata[program]["trained"] = True

            self.save()

    # --------------------------------------------------
    # Save
    # --------------------------------------------------

    def save(self):

        with open(self.encoder_path, "w") as f:

            json.dump(

                self.mapping,

                f,

                indent=4

            )

        with open(self.metadata_path, "w") as f:

            json.dump(

                self.metadata,

                f,

                indent=4

            )

    # --------------------------------------------------
    # Load
    # --------------------------------------------------

    def load(self):

        with open(self.encoder_path) as f:

            self.mapping = json.load(f)

        with open(self.metadata_path) as f:

            self.metadata = json.load(f)

    # --------------------------------------------------
    # Program Information
    # --------------------------------------------------

    def get_program_info(self, program):

        return self.metadata.get(program, None)

    # --------------------------------------------------
    # List Programs
    # --------------------------------------------------

    def get_all_programs(self):

        return list(self.mapping.keys())