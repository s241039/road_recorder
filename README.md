# 自転車専用ドライブレコーダー
路面の状況を記録するマシンの開発手順＋α
## 実行
### ■ 必要な機材
- Raspberry Pi 5　2台：記録機、解析機用各1台
- Webカメラ：路面映像取得用
- GPSユニット：位置情報取得用
- M5Stick C Plus2：加速度取得用
- SSD：取得したデータの保存用
### ■ 必要なOS/ライブラリ類
- Raspberry Pi OS：Raspberry Piの動作用
- PySerial：GPSユニットやM5Stick C Plus2とのUSBシリアル通信
- pynmea2：位置情報の加工
- OpenCV：Webカメラからのフレーム取得と録画保存
## 手順
### 記録機
Raspberry Piのユーザー名：Recorder

ここでは、RaspberryPiの初期設定は済んでいるものとして進めます。<br>
まだ初期設定が終わっていない方は、[公式ドキュメント(英語)](https://www.raspberrypi.com/documentation/computers/getting-started.html)や[ラズパイスクール(非公式)](https://raspi-school.com/getting-started-with-raspberrypi/)を参考に初期設定を済ませてください。
#### 手順1．下準備
Raspberry Piにはアナログ入力ピンが無いため、M5StickC Plus2で加速度を取得し、USBを用いて加速度を送信します。
そのためM5StickC Plus2に、加速度を取得し、USBを用いて加速度を送信するプログラムを書き込む必要があります。<br>
[プログラムのダウンロード]()<br>
書き込み方法がわからない方は、[公式ドキュメント](https://docs.m5stack.com/ja/arduino/m5stickc_plus2/program)を参考に書き込みを行ってください。
#### 手順2．接続デバイスの設定
Raspberry Piには、Webカメラ、GPSユニット、M5StickC Plus2を接続しますが、再起動によって、割り当てられたデバイスノードが変わってしまいます。そのため、udevという仕組みを使って、各デバイスに固定のデバイス名を割り当てます。
##### 手順2-1．ベンダーID、プロダクトIDを調べる
ターミナルで、
```
lsusb
```
を実行します。
