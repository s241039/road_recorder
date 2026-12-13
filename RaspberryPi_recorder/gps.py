import time
import json
import serial
import pynmea2
import os

GPS_PORT = '/dev/gps0'
GPS_BAUD = 115200
OUTPUT_FILE = '/tmp/unit_gps.json'
GPS_TIMEOUT = 2.0  # 2秒間データが来なければロストとみなす
MIN_SATELLITES = 4  # 位置情報を有効とする最低衛星数（3以下は空にする）


def init_gps_10hz():
    time.sleep(2.0)
    try:
        with serial.Serial(GPS_PORT, 9600, timeout=0.5) as ser:
            ser.write(b"$PMTK251,115200*1F\r\n")
            time.sleep(0.1)
    except Exception:
        pass

    try:
        with serial.Serial(GPS_PORT, GPS_BAUD, timeout=0.5) as ser:
            ser.write(b"$PMTK220,100*2F\r\n")
            time.sleep(0.1)
    except Exception:
        pass


def save_json(data):
    """アトミックにJSONファイルを書き換える"""
    try:
        temp_file = f"{OUTPUT_FILE}.tmp.{os.getpid()}"
        with open(temp_file, 'w') as f:
            json.dump(data, f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp_file, OUTPUT_FILE)
    except Exception:
        pass


def parse_int(val):
    if val is None or val == "":
        return None
    try:
        return int(val)
    except (ValueError, TypeError):
        return None


def main():
    init_gps_10hz()

    latest_data = {
        "timestamp": None,
        "updated_unix": None,
        "lat": None,
        "lon": None,
        "alt": None,
        "speed": None,
        "satellites": None,
        "source": "gps_unit",
    }

    raw_cache = {
        "lat": None,
        "lon": None,
        "alt": None,
        "speed": None,
        "satellites": None,
    }

    last_received_time = time.time()
    is_cleared = False

    while True:
        try:
            with serial.Serial(GPS_PORT, GPS_BAUD, timeout=0.2) as ser:
                while True:
                    now = time.time()

                    if now - last_received_time > GPS_TIMEOUT:
                        if not is_cleared:
                            latest_data["timestamp"] = None
                            latest_data["updated_unix"] = None
                            latest_data["lat"] = None
                            latest_data["lon"] = None
                            latest_data["alt"] = None
                            latest_data["speed"] = None
                            latest_data["satellites"] = None
                            raw_cache = {k: None for k in raw_cache}

                            save_json(latest_data)
                            is_cleared = True
                            print("[WARN] GPSロスト：値をクリアしました")

                    line = ser.readline().decode('utf-8', errors='ignore').strip()
                    if line.startswith('$'):
                        try:
                            msg = pynmea2.parse(line)
                            sentence_seen = False

                            if isinstance(msg, pynmea2.types.talker.RMC):
                                sentence_seen = True
                                if hasattr(msg, 'timestamp') and msg.timestamp:
                                    latest_data["timestamp"] = str(msg.timestamp)
                                if hasattr(msg, 'latitude') and msg.latitude is not None and msg.latitude != 0.0:
                                    raw_cache["lat"] = msg.latitude
                                    raw_cache["lon"] = msg.longitude
                                if hasattr(msg, 'spd_over_grnd') and msg.spd_over_grnd is not None:
                                    raw_cache["speed"] = float(msg.spd_over_grnd) * 0.514444

                            elif isinstance(msg, pynmea2.types.talker.GGA):
                                sentence_seen = True
                                if hasattr(msg, 'altitude') and msg.altitude is not None:
                                    raw_cache["alt"] = float(msg.altitude)
                                if hasattr(msg, 'num_sats'):
                                    sats = parse_int(msg.num_sats)
                                    raw_cache["satellites"] = sats
                                    latest_data["satellites"] = sats

                            if sentence_seen:
                                last_received_time = now
                                is_cleared = False

                                sats = raw_cache["satellites"]
                                has_valid_sats = (sats is not None and sats >= MIN_SATELLITES)
                                has_valid_pos = (raw_cache["lat"] is not None and raw_cache["lon"] is not None)

                                if has_valid_sats and has_valid_pos:
                                    latest_data["updated_unix"] = now
                                    latest_data["lat"] = raw_cache["lat"]
                                    latest_data["lon"] = raw_cache["lon"]
                                    latest_data["alt"] = raw_cache["alt"]
                                    latest_data["speed"] = raw_cache["speed"]
                                else:
                                    latest_data["updated_unix"] = None
                                    latest_data["lat"] = None
                                    latest_data["lon"] = None
                                    latest_data["alt"] = None
                                    latest_data["speed"] = None

                                save_json(latest_data)

                        except pynmea2.ParseError:
                            pass
        except Exception as e:
            print(f"[WARN] GPSポートエラー: {e}")
            time.sleep(2)


if __name__ == '__main__':
    main()
