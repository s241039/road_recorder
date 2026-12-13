import os
import csv
import time
import json
import signal
import threading
from datetime import datetime, timezone
import cv2

# ==========================================
# 設定項目 (デバイスパス・各種パラメータ)
# ==========================================
UNIT_GPS_JSON_PATH = '/tmp/unit_gps.json'
ANDROID_GPS_JSON_PATH = '/tmp/latest_gps.json'
UNIT_IMU_JSON_PATH = '/tmp/unit_imu.json'

UNIT_MAX_AGE_SEC = 2.0      # GPSユニットの測位鮮度上限（秒）
ANDROID_MAX_AGE_SEC = 10.0  # Android補助データの鮮度上限（秒）
IMU_MAX_AGE_SEC = 2.0       # IMUデータの鮮度上限（秒）

CAMERA_PATH = '/dev/cam0'
FRAME_WIDTH = 1280
FRAME_HEIGHT = 720
FPS = 10

CHUNK_DURATION = 10  # 10秒ごとにファイルを分割
OUTPUT_DIR = "/home/recorder/data"


def _load_json_safe(path: str) -> dict | None:
    if not os.path.exists(path):
        return None
    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def _is_android_fresh(data: dict, now_dt: datetime, max_age_sec: float) -> bool:
    ts_raw = data.get("timestamp")
    if not ts_raw:
        return False
    try:
        dt = datetime.fromisoformat(str(ts_raw))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        age_sec = (now_dt - dt).total_seconds()
        return 0.0 <= age_sec <= max_age_sec
    except Exception:
        return False


class Datalogger:
    def __init__(self):
        self.running = False

        # 共有データバッファ
        self.latest_gps = {
            "timestamp": None,
            "lat": None,
            "lon": None,
            "alt": None,
            "speed": None,
            "satellites": None,
            "source": "none",
            "updated": 0,
        }
        self.latest_accel = {"x": None, "y": None, "z": None, "updated": 0}
        self.lock = threading.Lock()

        # シグナルハンドラ
        signal.signal(signal.SIGINT, self._handle_signal)
        signal.signal(signal.SIGTERM, self._handle_signal)

    def _handle_signal(self, signum, frame):
        print(f"\n[INFO] 終了シグナルを受信しました。クリーンアップして終了します...")
        self.stop()

    def stop(self):
        self.running = False

    def _select_active_gps(self, now_mono: float, now_utc: datetime) -> dict:
        unit_data = _load_json_safe(UNIT_GPS_JSON_PATH)
        if unit_data:
            lat = unit_data.get("lat")
            lon = unit_data.get("lon")
            upd = unit_data.get("updated_unix")
            if lat is not None and lon is not None and upd is not None:
                if (time.time() - float(upd)) <= UNIT_MAX_AGE_SEC:
                    return {
                        "timestamp": unit_data.get("timestamp"),
                        "lat": lat,
                        "lon": lon,
                        "alt": unit_data.get("alt"),
                        "speed": unit_data.get("speed"),
                        "satellites": unit_data.get("satellites"),
                        "source": "gps_unit",
                        "updated": now_mono,
                    }

        android_data = _load_json_safe(ANDROID_GPS_JSON_PATH)
        if android_data:
            lat = android_data.get("lat")
            lon = android_data.get("lon")
            if lat is not None and lon is not None and _is_android_fresh(android_data, now_utc, ANDROID_MAX_AGE_SEC):
                return {
                    "timestamp": android_data.get("timestamp"),
                    "lat": lat,
                    "lon": lon,
                    "alt": android_data.get("alt"),
                    "speed": android_data.get("speed"),
                    "satellites": android_data.get("satellites", 0),
                    "source": "android_fallback",
                    "updated": now_mono,
                }

        return {
            "timestamp": None,
            "lat": None,
            "lon": None,
            "alt": None,
            "speed": None,
            "satellites": None,
            "source": "none",
            "updated": now_mono,
        }

    def gps_file_reader_thread(self):
        """メインGPSユニットとAndroid補助GPSのJSONを監視し、優先順位に従って統合するスレッド"""
        print("[INFO] GPSリーダー（メイン＋補助フォールバック）スレッドを開始しました。")
        while self.running:
            try:
                selected = self._select_active_gps(time.monotonic(), datetime.now(timezone.utc))
                with self.lock:
                    self.latest_gps = selected
            except Exception:
                pass
            time.sleep(0.1)  # 100msごとに最新データを取得

    def accel_thread_func(self):
        """/tmp/unit_imu.json から最新加速度を読み取るスレッド"""
        print("[INFO] 加速度スレッド（/tmp/unit_imu.json 監視）を開始しました。")
        while self.running:
            try:
                imu_data = _load_json_safe(UNIT_IMU_JSON_PATH)
                now_unix = time.time()
                upd = imu_data.get("updated_unix") if imu_data else None

                if imu_data and upd is not None and (now_unix - float(upd)) <= IMU_MAX_AGE_SEC:
                    x = imu_data.get("x")
                    y = imu_data.get("y")
                    z = imu_data.get("z")
                    with self.lock:
                        self.latest_accel["x"] = x
                        self.latest_accel["y"] = y
                        self.latest_accel["z"] = z
                        self.latest_accel["updated"] = float(upd)
                else:
                    with self.lock:
                        self.latest_accel["x"] = None
                        self.latest_accel["y"] = None
                        self.latest_accel["z"] = None
            except Exception:
                pass
            time.sleep(0.05)  # 50msごとに最新データを参照

    def run(self):
        self.running = True

        threading.Thread(target=self.gps_file_reader_thread, daemon=True).start()
        threading.Thread(target=self.accel_thread_func, daemon=True).start()

        print("=== kaken8-recorder 起動 ===")
        time.sleep(2)

        cap = cv2.VideoCapture(CAMERA_PATH)
        if not cap.isOpened():
            print("[ERROR] カメラを開くことができませんでした。終了します。")
            return

        cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
        cap.set(cv2.CAP_PROP_FPS, FPS)

        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        frame_interval = 1.0 / FPS

        try:
            while self.running:
                timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
                session_dir = os.path.join(OUTPUT_DIR, f"session_{timestamp_str}")
                os.makedirs(session_dir, exist_ok=True)

                video_path = os.path.join(session_dir, "video.mp4")
                csv_path = os.path.join(session_dir, "sensor_log.csv")

                out_video = cv2.VideoWriter(video_path, fourcc, FPS, (FRAME_WIDTH, FRAME_HEIGHT))
                print(f"=== [10秒録画開始] {session_dir} ===")

                frame_id = 0
                chunk_start_time = time.time()

                with open(csv_path, mode='w', newline='') as f:
                    writer = csv.writer(f)
                    writer.writerow([
                        "frame_id", "timestamp_unix", "timestamp_iso",
                        "accel_x_g", "accel_y_g", "accel_z_g",
                        "latitude", "longitude", "altitude_m", "speed_m_s", "satellites", "gps_source"
                    ])

                    while self.running:
                        loop_start = time.time()

                        if loop_start - chunk_start_time > CHUNK_DURATION:
                            break

                        ret, frame = cap.read()
                        if not ret:
                            time.sleep(0.01)
                            continue

                        iso_time = datetime.fromtimestamp(loop_start).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3]

                        with self.lock:
                            ax, ay, az = self.latest_accel['x'], self.latest_accel['y'], self.latest_accel['z']
                            lat, lon = self.latest_gps['lat'], self.latest_gps['lon']
                            alt, spd = self.latest_gps['alt'], self.latest_gps['speed']
                            sats = self.latest_gps.get('satellites', 0)
                            gps_src = self.latest_gps.get('source', 'none')

                        out_video.write(frame)
                        writer.writerow([
                            frame_id, f"{loop_start:.3f}", iso_time,
                            ax, ay, az,
                            lat, lon, alt, spd, sats, gps_src
                        ])
                        frame_id += 1

                        elapsed = time.time() - loop_start
                        wait_time = frame_interval - elapsed
                        if wait_time > 0:
                            time.sleep(wait_time)

                out_video.release()
                print(f"=== [クローズ完了] {session_dir} (計 {frame_id} フレーム) ===")

        finally:
            cap.release()
            print("システムが正常終了しました。")


if __name__ == "__main__":
    logger = Datalogger()
    logger.run()