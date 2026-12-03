#include <M5StickCPlus2.h>

void setup() {
  // M5StickC Plus2の初期化
  auto cfg = M5.config();
  
  // 内蔵バッテリーによる充電・放電を無効化（USB外部給電のみで動作）
  cfg.internal_imu = true;
  StickCP2.begin(cfg);

  // 電源管理(PMIC)の設定: 内蔵バッテリーへの充電停止および放電回路のオフ
  StickCP2.Power.setChargeCurrent(0); // 充電電流を0mAに設定（充電停止）
  
  // 画面バックライトの消灯
  StickCP2.Display.setBrightness(0);
  StickCP2.Display.sleep(); // ディスプレイコントローラをスリープモードへ

  // シリアル通信の初期化（ボーレート 115200）
  Serial.begin(115200);
}

void loop() {
  // ボタン操作や電源状態の更新
  StickCP2.update();

  // センサー値の更新
  StickCP2.Imu.update();

  // センサーデータの取得
  auto data = StickCP2.Imu.getImuData();

  // USBシリアル経由でラズパイへ送信（カンマ区切りテキスト: X,Y,Z）
  Serial.printf("%.2f,%.2f,%.2f\n", data.accel.x, data.accel.y, data.accel.z);

  // 100msごとに送信 (10Hz)
  delay(100);
}