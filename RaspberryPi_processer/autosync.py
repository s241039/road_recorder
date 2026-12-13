import subprocess
import time
import sys
import os
from datetime import datetime
# ★ YOLOv11SegONNX も一緒にインポート
from crack_analyze import run_onnx_crack_pipeline, YOLOv11SegONNX

sys.stdout.reconfigure(line_buffering=True)

# ------------------- 設定エリア -------------------
TARGET_IP = "192.168.10.11"
REMOTE_USER = "recorder"
REMOTE_PATH = "/home/recorder/data/"
BASE_LOCAL_PATH = "/home/processer/received_data/"
KEY_PATH = "/home/processer/.ssh/id_ed25519"

ROAD_ONNX_PATH = "models/road_model.onnx"
CRACK_ONNX_PATH = "models/crack_model.onnx"
# --------------------------------------------------

def find_all_session_dirs(target_dir):
    valid_sessions = []
    for root, dirs, files in os.walk(target_dir):
        if "video.mp4" in files and "sensor_log.csv" in files:
            valid_sessions.append(root)
    return sorted(valid_sessions)

def run_remote_ssh(ssh_cmd: str, remote_cmd: str):
    cmd = f"{ssh_cmd} {REMOTE_USER}@{TARGET_IP} '{remote_cmd}'"
    return subprocess.run(cmd, shell=True)

# ==========================================================
# ★ ONNXモデルを最初に1回だけロード（メモリ上に保持）
# ==========================================================
print("=== ONNXモデルをメモリにロード中... ===")
road_predictor = YOLOv11SegONNX(ROAD_ONNX_PATH)
crack_predictor = YOLOv11SegONNX(CRACK_ONNX_PATH)
print("=== ONNXモデル準備完了！ ===\n")

print("ドック待機中... Bが接続されるのを監視しています。")

while True:
    result = subprocess.run(["ping", "-c", "1", "-W", "1", TARGET_IP], stdout=subprocess.DEVNULL)
    
    if result.returncode == 0:
        print("\n[検知] B（ドック接続）を検知しました！")
        time.sleep(3)

        ssh_options = f"ssh -i {KEY_PATH} -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null"

        print(" -> 記録機の recorder.service を停止しています...")
        stop_res = run_remote_ssh(ssh_options, "sudo systemctl stop recorder.service")
        if stop_res.returncode != 0:
            print("【警告】recorder.service の停止に失敗しました。")

        # 録画ファイルのクローズ待ち
        time.sleep(2)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        local_path = os.path.join(BASE_LOCAL_PATH, timestamp) + "/"
        os.makedirs(local_path, exist_ok=True)
        
        cmd = f"rsync -avz --remove-source-files -e '{ssh_options}' {REMOTE_USER}@{TARGET_IP}:{REMOTE_PATH} {local_path}"
        
        transfer_result = subprocess.run(cmd, shell=True)
        
        if transfer_result.returncode == 0:
            print(f"【成功】データの取得が完了しました！（保存先: {local_path}）")
            
            run_remote_ssh(
                ssh_options,
                f"find {REMOTE_PATH} -mindepth 1 -type d -empty -delete",
            )

            # --- ここから差し込み：データ回収完了後に記録機をシャットダウン ---
            print(" -> データ回収が完了しました。記録機をシャットダウンします...")
            poweroff_res = run_remote_ssh(ssh_options, "sudo /sbin/poweroff")
            if poweroff_res.returncode == 0:
                print(" -> シャットダウンコマンドを送信しました。電源が落ちるのを待っています...")
                time.sleep(5)
            else:
                print("【警告】シャットダウンコマンドの送信に失敗しました（sudoers設定を確認してください）。")
            # --- ここまで差し込み ---

            # ------------------------------------------------------
            # 検索ループ（ロード済みの predictor を渡して高速推論）
            # ------------------------------------------------------
            session_dirs = find_all_session_dirs(local_path)

            if session_dirs:
                print(f" -> {len(session_dirs)} 件の解析対象セッションを検出しました。")
                for idx, sess_dir in enumerate(session_dirs, 1):
                    sess_name = os.path.relpath(sess_dir, local_path)
                    video_file = os.path.join(sess_dir, "video.mp4")
                    csv_file = os.path.join(sess_dir, "sensor_log.csv")

                    print(f"\n[{idx}/{len(session_dirs)}] 解析中: {sess_name}")

                    try:
                        run_onnx_crack_pipeline(
                            video_path=video_file,
                            csv_path=csv_file,
                            road_predictor=road_predictor,   # ★ 使い回し
                            crack_predictor=crack_predictor, # ★ 使い回し
                            output_dir=sess_dir
                        )
                    except Exception as e:
                        print(f" -> 【エラー】 [{sess_name}] 解析失敗: {e}")
            else:
                print(f"【警告】 解析対象データが見つかりませんでした。")
            
        else:
            print("【エラー】データ転送に失敗しました。")
            
        print("\nBが抜かれるまで待機します...")
        while subprocess.run(["ping", "-c", "1", "-W", "1", TARGET_IP], stdout=subprocess.DEVNULL).returncode == 0:
            time.sleep(3)
            
        print("[切断] Bが抜かれました。再び待機モードに入ります。\n")
        
    time.sleep(2)
