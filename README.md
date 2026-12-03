# 自転車専用ドライブレコーダー
路面の状況を記録するマシンの開発手順＋α
## 実行
### ■ 必要な機材
- Raspberry Pi 5　2台：記録機、解析機用各1台
- M5Stick C Plus2：加速度取得用
- GPSユニット：位置情報取得用
- Webカメラ：路面映像取得用
### ■ 必要なソフト/ライブラリ類
- Raspberry Pi OS：Raspberry Piの動作用
- PySerial：GPSユニットやM5Stick C Plus2とのUSBシリアル通信
- pynmea2：位置情報の加工
- OpenCV：Webカメラからのフレーム取得と録画保存
