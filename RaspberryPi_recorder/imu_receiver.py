import json
import os
import time
import serial

IMU_PORT = "/dev/m5stick"
IMU_BAUD = 115200
OUTPUT_FILE = "/tmp/unit_imu.json"
IMU_TIMEOUT = 2.0  # 2秒間データが来なければロストとみなす


def save_json(data: dict):
    """アトミックにJSONファイルを書き換える"""
    try:
        temp_file = f"{OUTPUT_FILE}.tmp.{os.getpid()}"
        with open(temp_file, "w", encoding="utf-8") as f:
            json.dump(data, f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp_file, OUTPUT_FILE)
    except Exception:
        pass


def main():
    latest_data = {
        "x": None,
        "y": None,
        "z": None,
        "updated_unix": None,
        "source": "imu_unit",
    }

    last_received_time = time.time()
    is_cleared = False

    while True:
        try:
            with serial.Serial(IMU_PORT, IMU_BAUD, timeout=0.5) as ser:
                print(f"[INFO] IMU connected to {IMU_PORT}", flush=True)
                while True:
                    now = time.time()

                    if now - last_received_time > IMU_TIMEOUT and not is_cleared:
                        latest_data = {
                            "x": None,
                            "y": None,
                            "z": None,
                            "updated_unix": None,
                            "source": "imu_unit",
                        }
                        save_json(latest_data)
                        is_cleared = True
                        print("[WARN] IMUロスト：値をクリアしました", flush=True)

                    line = ser.readline().decode("utf-8", errors="ignore").strip()
                    if not line:
                        continue

                    parts = line.split(",")
                    if len(parts) == 3:
                        try:
                            x = float(parts[0])
                            y = float(parts[1])
                            z = float(parts[2])
                            now = time.time()

                            latest_data = {
                                "x": x,
                                "y": y,
                                "z": z,
                                "updated_unix": now,
                                "source": "imu_unit",
                            }
                            save_json(latest_data)
                            last_received_time = now
                            is_cleared = False
                        except ValueError:
                            pass

        except serial.SerialException:
            time.sleep(1)
        except Exception as e:
            print(f"[WARN] IMUポートエラー: {e}", flush=True)
            time.sleep(1)


if __name__ == "__main__":
    main()