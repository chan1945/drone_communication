import os
import signal
import stat
import subprocess
import threading

shutdown = threading.Event()


def device_id(path):
    try:
        info = os.stat(path)
        if stat.S_ISCHR(info.st_mode) and os.access(path, os.R_OK | os.W_OK):
            return info.st_dev, info.st_ino, info.st_rdev, info.st_ctime_ns
    except OSError:
        pass
    return None


def supervise(name, path, command):
    while not shutdown.is_set():
        print(f"[{name}] Waiting for {path}")
        while not shutdown.is_set():
            identity = device_id(path)
            if identity:
                break
            shutdown.wait(0.2)
        if shutdown.is_set():
            return
        print(f"[{name}] Starting", *command)
        try:
            with subprocess.Popen(command) as process:
                while process.poll() is None and not shutdown.wait(0.2):
                    if device_id(path) != identity:
                        print(f"[{name}] Device changed")
                        break
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
                print(f"[{name}] Exited with code {process.returncode}")
        except OSError as error:
            print(f"[{name}] {error}")
        if device_id(path) == identity:
            shutdown.wait(1)


def main():
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: shutdown.set())

    port = int(os.getenv("MAVLINK_PORT") or "14550")
    if not 1 <= port <= 65535:
        raise ValueError("MAVLINK_PORT must be between 1 and 65535")
    mavlink = "/host-dev/pixhawk_mavlink"
    dds = "/host-dev/pixhawk_dds"
    services = [
        ("MAVLink", mavlink, ["mavlink-routerd", "-e", f"100.73.40.80:{port}",
                              "-e", f"100.71.165.38:{port}", f"{mavlink}:921600"]),
        ("DDS", dds, ["MicroXRCEAgent", "serial", "-D", dds, "-b", "921600"]),
    ]
    workers = [threading.Thread(target=supervise, args=service) for service in services]
    for worker in workers:
        worker.start()
    while all(worker.is_alive() for worker in workers):
        if shutdown.wait(0.5):
            break
    else:
        shutdown.set()
        raise SystemExit(1)
    for worker in workers:
        worker.join()


if __name__ == "__main__":
    main()
