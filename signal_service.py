import os
import signal
import subprocess
import sys
import time

from dotenv import load_dotenv


def command_set() -> list[list[str]]:
    load_dotenv()
    port = os.getenv("PORT", "8000")
    return [
        [sys.executable, "signal_bot.py"],
        [
            sys.executable,
            "-m",
            "uvicorn",
            "signal_health:app",
            "--host",
            "0.0.0.0",
            "--port",
            port,
            "--proxy-headers",
        ],
    ]


def stop_all(processes: list[subprocess.Popen[bytes]]) -> None:
    for process in processes:
        if process.poll() is None:
            process.terminate()
    deadline = time.monotonic() + 8
    for process in processes:
        remaining = max(0, deadline - time.monotonic())
        try:
            process.wait(timeout=remaining)
        except subprocess.TimeoutExpired:
            process.kill()


def main() -> int:
    load_dotenv()
    processes = [subprocess.Popen(command) for command in command_set()]

    def shutdown(signum: int, _: object) -> None:
        stop_all(processes)
        raise SystemExit(128 + signum)

    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)

    try:
        while True:
            for process in processes:
                return_code = process.poll()
                if return_code is not None:
                    stop_all(processes)
                    return return_code or 1
            time.sleep(0.5)
    finally:
        stop_all(processes)


if __name__ == "__main__":
    raise SystemExit(main())
