"""Collect live IQARM current and TRQNM torque readings from a Kawasaki robot."""
import asyncio
import csv
import traceback
from datetime import datetime

from config.settings import (
    CSV_PATH,
    NUM_AXES,
    ROBOT_IP,
    ROBOT_PORT,
    SAMPLING_INTERVAL,
    USERNAME,
)
from src.database.database import create_database, insert_sensor_data

READ_TIMEOUT = 5


def ensure_csv_file() -> None:
    """Create the CSV backup with the expected 13-column header when needed."""
    if CSV_PATH.exists():
        return
    with CSV_PATH.open("w", newline="") as file:
        header = ["Timestamp"]
        header += [f"IQARM_{axis}" for axis in range(1, NUM_AXES + 1)]
        header += [f"TRQNM_{axis}" for axis in range(1, NUM_AXES + 1)]
        csv.writer(file).writerow(header)


def send_line(writer, text: str) -> None:
    writer.write(text.encode("ascii") + b"\r\n")


async def read_until_prompt(reader, timeout: int = READ_TIMEOUT) -> str:
    response = ""
    while True:
        try:
            data = await asyncio.wait_for(reader.read(200), timeout=timeout)
        except asyncio.TimeoutError:
            break
        if not data:
            break
        response += data.decode("ascii", errors="ignore")
        if ">" in response:
            break
    return response


async def send_command(reader, writer, command: str, timeout: int = READ_TIMEOUT) -> str:
    send_line(writer, command)
    await writer.drain()
    response = ""
    while True:
        try:
            data = await asyncio.wait_for(reader.read(500), timeout=timeout)
        except asyncio.TimeoutError:
            break
        if not data:
            break
        response += data.decode("ascii", errors="ignore")
        if ">" in response:
            break
    return "\n".join(
        line.strip() for line in response.splitlines()
        if line.strip() and line.strip() not in (command, ">")
    )


def to_float(value: str):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


async def sample_function_per_axis(reader, writer, function_name: str) -> list:
    """Run ``TYPE FUNCTION(axis)`` once for every configured robot axis."""
    values = []
    for axis in range(1, NUM_AXES + 1):
        raw_value = await send_command(reader, writer, f"TYPE {function_name}({axis})")
        values.append(to_float(raw_value))
    return values


async def sample_once(reader, writer) -> list:
    currents = await sample_function_per_axis(reader, writer, "IQARM")
    torques = await sample_function_per_axis(reader, writer, "TRQNM")
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    return [timestamp, *currents, *torques]


async def run_live_logging() -> None:
    """Continuously save robot readings to both CSV and SQLite."""
    if not ROBOT_IP or not USERNAME:
        raise ValueError("Set ROBOT_IP and ROBOT_USERNAME before starting live collection.")
    ensure_csv_file()
    create_database()
    try:
        import telnetlib3
    except ImportError as error:
        raise RuntimeError("Install project requirements before live collection: pip install -r requirements.txt") from error
    print(f"Connecting to Kawasaki robot at {ROBOT_IP}:{ROBOT_PORT}...")
    reader, writer = await telnetlib3.open_connection(ROBOT_IP, ROBOT_PORT, encoding=None)
    print("Connected")

    try:
        login_buffer = await reader.readuntil(b"login:")
        print(login_buffer.decode(errors="ignore"))
        send_line(writer, USERNAME)
        await writer.drain()
        print(await read_until_prompt(reader))
        print("Logged into AS - starting current and torque logging")

        cycle = 0
        while True:
            cycle += 1
            try:
                row = await sample_once(reader, writer)
                with CSV_PATH.open("a", newline="") as file:
                    csv.writer(file).writerow(row)
                insert_sensor_data(row)
                print(f"[{cycle}] {row}")
            except Exception:
                print(f"[Cycle {cycle}] ERROR:")
                traceback.print_exc()
            await asyncio.sleep(SAMPLING_INTERVAL)
    finally:
        writer.close()
        await writer.wait_closed()
        print("Connection closed cleanly")


def main() -> None:
    try:
        asyncio.run(run_live_logging())
    except KeyboardInterrupt:
        print("\n[STOPPED] Logging stopped by user")


if __name__ == "__main__":
    main()
