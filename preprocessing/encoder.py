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
    # Normalize Program Name
    # --------------------------------------------------

    @staticmethod
    def normalize_program(program):

        if program is None:

            return "UNKNOWN"

        return str(program).strip().upper()

    # --------------------------------------------------
    # Merge Loaded State
    # --------------------------------------------------

    def _merge_mapping(self, mapping):

        merged = {}

        for program, index in mapping.items():

            normalized = self.normalize_program(program)

            if normalized not in merged:

                merged[normalized] = index

        return merged

    def _merge_metadata(self, metadata):

        merged = {}

        for program, info in metadata.items():

            normalized = self.normalize_program(program)

            if normalized not in merged:

                merged[normalized] = {
                    "samples": int(info.get("samples", 0)),
                    "trained": bool(info.get("trained", False))
                }

            else:

                merged[normalized]["samples"] += int(info.get("samples", 0))

                merged[normalized]["trained"] = (
                    merged[normalized]["trained"]
                    or
                    bool(info.get("trained", False))
                )

        return merged

    # --------------------------------------------------
    # Build Initial Encoder
    # --------------------------------------------------

    def fit(self, programs):

        normalized_programs = [
            self.normalize_program(program)
            for program in programs
        ]

        unique = sorted(set(normalized_programs))

        self.mapping = {}

        self.metadata = {}

        for index, program in enumerate(unique):

            self.mapping[program] = index

            sample_count = normalized_programs.count(program)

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

    def encode(self, program, allow_new=True):
        """Encode a program.

        ``allow_new`` is for the offline training/data-curation workflow only.
        Live inference must use :meth:`lookup` so a controller typo cannot
        change the categorical feature expected by a persisted model.
        """

        program = self.normalize_program(program)

        if program not in self.mapping and allow_new:

            self.add_program(program)

        if program not in self.mapping:
            return None

        return self.mapping[program]

    def lookup(self, program):
        """Return a persisted category or ``None`` without mutating files."""
        return self.mapping.get(self.normalize_program(program))

    # --------------------------------------------------
    # Encode DataFrame
    # --------------------------------------------------

    def transform(self, df):

        df = df.copy()

        encoded = []

        for program in df["program"]:

            normalized = self.normalize_program(program)

            encoded.append(self.encode(normalized))

            self.update_sample_count(normalized)

        df["program"] = df["program"].map(self.normalize_program)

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

        program = self.normalize_program(program)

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

        program = self.normalize_program(program)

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

            self.metadata[program]["trained"] = True

            self.save()

    # --------------------------------------------------
    # Check Training Status
    # --------------------------------------------------

    def is_trained(self, program):

        program = self.normalize_program(program)

        return self.metadata.get(program, {}).get("trained", False)

    # --------------------------------------------------
    # Mark Program as Trained
    # --------------------------------------------------

    def mark_as_trained(self, program):

        program = self.normalize_program(program)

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

            self.mapping = self._merge_mapping(json.load(f))

        with open(self.metadata_path) as f:

            self.metadata = self._merge_metadata(json.load(f))

    # --------------------------------------------------
    # Program Information
    # --------------------------------------------------

    def get_program_info(self, program):

        program = self.normalize_program(program)

        return self.metadata.get(program, None)

    # --------------------------------------------------
    # List Programs
    # --------------------------------------------------

    def get_all_programs(self):

        return list(self.mapping.keys())
