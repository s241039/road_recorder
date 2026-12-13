# 自転車専用ドライブレコーダー
路面の状況を記録するマシンの開発手順＋α
## 実行
### ■ 必要な機材
- Raspberry Pi 5　2台：記録機、解析機用各1台
- Webカメラ：路面映像取得用
- GPSユニット：位置情報取得用
- M5Stick C Plus2：加速度取得用
### ■ 必要なOS/ライブラリ類
- Raspberry Pi OS：Raspberry Piの動作用
- PySerial：GPSユニットやM5Stick C Plus2とのUSBシリアル通信
- pynmea2：位置情報の加工
- OpenCV：Webカメラからのフレーム取得と録画保存
## 手順
### 記録機
Raspberry Piのユーザー名：recorder<br>
IPアドレス：192.168.10.11

ここでは、RaspberryPiの初期設定は済んでいるものとして進めます。<br>
まだ初期設定が終わっていない方は、[公式ドキュメント(英語)](https://www.raspberrypi.com/documentation/computers/getting-started.html)や[ラズパイスクール(非公式)](https://raspi-school.com/getting-started-with-raspberrypi/)を参考に初期設定を済ませてください。
#### 手順1．下準備
Raspberry Piにはアナログ入力ピンが無いため、M5StickC Plus2で加速度を取得し、USBを用いて加速度を送信します。
そのためM5StickC Plus2に、加速度を取得し、USBを用いて加速度を送信するプログラムを書き込む必要があります。<br>
プログラムは、```/M5StickCPlus2```内にあります。
書き込み方法がわからない方は、[公式ドキュメント](https://docs.m5stack.com/ja/arduino/m5stickc_plus2/program)を参考に書き込みを行ってください。
#### 手順2．接続デバイスの設定
Raspberry Piには、Webカメラ、GPSユニット、M5StickC Plus2を接続しますが、再起動によって、割り当てられたデバイスノードが変わってしまいます。そのため、udevという仕組みを使って、各デバイスに固定のデバイス名を割り当てます。
##### 手順2-1．ベンダーID、プロダクトIDを調べる
WebカメラやGPSユニット、M5StickC Plus2などの余分なものを接続せず、キーボードやマウスなど必要なものだけをRaspberry Pi 5に接続し、ターミナルで```lsusb```を実行します。
```
lsusb
```
その後、Webカメラを追加で接続して、```lsusb```を実行します。増加したものがWebカメラになります。
出力内容の、```ID xxxx:yyyy```といった記載内容に注目します。
左側の4桁```xxxx```が ベンダーID（idVendor）、右側の4桁```yyyy```が プロダクトID（idProduct）です。
下記の例の場合は、```1234```がベンダーID、```abcd```がデバイスIDになります。
例```Bus 001 Device 001: ID 1234:abcd```
このベンダーIDとデバイスIDを控えておいてください。
GPSユニット、M5Stick CPlus2についても同じことを行います。

##### 手順2-2．控えたIDをもとに、udevルールを作成する。
ターミナルの特権で、```.rules```ファイルを作成します。
```
sudo nano /etc/udev/rules.d/99-usb.rules
```
新規ファイルが作成され、エディターが開くので、書込内容の例を参考にしながら、下記内容を先ほど控えた値に置き換えて記入し、```ctrl+o```で保存、```ctrl+x```でエディターを閉じてください。
１行目はWebカメラ、２行目はGPSユニット、３行目はM5Stick CPlus2のIDを記載してください
```
SUBSYSTEM=="video4linux", ATTRS{idVendor}=="WebカメラのベンダーID", ATTRS{idProduct}=="WebカメラのデバイスID", ATTR{index}=="0" SYMLINK+="cam0"
SUBSYSTEM=="tty", ATTRS{idVendor}=="GPSユニットのベンダーID", ATTRS{idProduct}=="GPSユニットのデバイスID", SYMLINK+="gps0"
SUBSYSTEM=="tty", ATTRS{idVendor}=="M5Stick CPlus2のベンダーID", ATTRS{idProduct}=="M5Stick CPlus2のデバイスID", SYMLINK+="m5stick"
```
書込内容の例
```
SUBSYSTEM=="video4linux", ATTRS{idVendor}=="1234", ATTRS{idProduct}=="abcd", ATTR{index}=="0" SYMLINK+="cam0"
SUBSYSTEM=="tty", ATTRS{idVendor}=="2345", ATTRS{idProduct}=="bcde", SYMLINK+="gps0"
SUBSYSTEM=="tty", ATTRS{idVendor}=="3456", ATTRS{idProduct}=="cdef", SYMLINK+="m5stick"
```

##### 手順2-3．udevルールの反映と確認
ターミナルの特権で```.rules```ファイルの記載内容を反映させます。
```
sudo udevadm control --reload-rules
sudo udevadm trigger
```
#### 手順3．プログラム自動起動設定
RaspberryPiにプログラムの書き込みと、起動した際に自動的に録画開始できるように設定します。
```/RaspberryPi_recorder```内にある各ファイルを、```/home/recorder/program```に保存します。
```
└ home
  └ recorder
    ├ data
    └ program
      ├ android_gps.py
      ├ gps.py
      ├ imu_receiver.py
      └ recorder.py
```
これではまだ自動起動しないため、ターミナルの特権```.service```ファイルを作成し、自動起動できるように準備します。
```
sudo nano /etc/systemd/system/recorder.service
```
新規ファイルが作成され、エディターが開くので、recorder.py用の下記内容を入力し、```ctrl+o```で保存、```ctrl+x```でエディターを閉じてください。
```
[Unit]
Description=Recorder Service
After=network.target

[Service]
Type=simple
User=recorder
WorkingDirectory=/home/recorder/program
ExecStart=/usr/bin/python3 /home/recorder/program/recorder.py
Restart=always
RestartSec=5

KillSignal=SIGTERM
TimeoutStopSec=15
SendSIGKILL=yes

[Install]
WantedBy=multi-user.target
```
```gps.py```、```android_gps.py```、```imu_receiver.py```についても同じように作業してください。


↓```gps.py```用
```
sudo nano /etc/systemd/system/gps.service
```
```
[Unit]
Description=GPS Service
After=network.target

[Service]
Type=simple
User=recorder
WorkingDirectory=/home/recorder/program
ExecStart=/usr/bin/python3 /home/recorder/program/gps.py
Restart=always
RestartSec=5

KillSignal=SIGTERM
TimeoutStopSec=15
SendSIGKILL=yes

[Install]
WantedBy=multi-user.target
```


↓```android_gps.py```用
```
sudo nano /etc/systemd/system/android_gps.service
```
```
[Unit]
Description=Android GPS Service
After=network.target

[Service]
Type=simple
User=recorder
WorkingDirectory=/home/recorder/program
ExecStart=/usr/bin/python3 /home/recorder/program/android_gps.py
Restart=always
RestartSec=5

KillSignal=SIGTERM
TimeoutStopSec=15
SendSIGKILL=yes

[Install]
WantedBy=multi-user.target
```


↓```imu_receiver.py```用
```
sudo nano /etc/systemd/system/imu_receiver.service
```
```
[Unit]
Description=IMU Service
After=network.target

[Service]
Type=simple
User=recorder
WorkingDirectory=/home/recorder/program
ExecStart=/usr/bin/python3 /home/recorder/program/imu_receiver.py
Restart=always
RestartSec=5

KillSignal=SIGTERM
TimeoutStopSec=15
SendSIGKILL=yes

[Install]
WantedBy=multi-user.target
```
ターミナルの特権で```.service```ファイルを読み込ませます。
```
sudo systemctl daemon-reload
sudo systemctl enable recorder.service gps.service android_gps.service imu_receiver.service
sudo systemctl start recorder.service gps.service android_gps.service imu_receiver.service
```
#### 手順4．通信設定
記録機と解析機で通信を行えるようにするため、IPアドレスを固定します。
ターミナルの特権で下記コードを実行し、IPアドレスを固定します。
```
sudo nmcli connection modify "Wired connection 1" \
  ipv4.method manual \
  ipv4.addresses 192.168.10.11/24 \
  ipv4.gateway 192.168.10.1 \
  ipv4.dns "192.168.10.1,8.8.8.8"
sudo nmcli connection up "Wired connection 1"
```
#### 手順5．権限設定
解析機側から録画の停止やシャットダウンをできるように、ターミナルで下記コードを実行し、特権を編集します。
```
echo "recorder ALL=(ALL) NOPASSWD: /bin/systemctl stop recorder.service, /sbin/poweroff, /usr/sbin/poweroff" | sudo tee /etc/sudoers.d/recorder-service
sudo chmod 0440 /etc/sudoers.d/recorder-service
sudo visudo -cf /etc/sudoers.d/recorder-service
```

### 解析機
Raspberry Piのユーザー名：Processer
IPアドレス：192.168.10.12

ここでは、RaspberryPiの初期設定は済んでいるものとして進めます。<br>
まだ初期設定が終わっていない方は、[公式ドキュメント(英語)](https://www.raspberrypi.com/documentation/computers/getting-started.html)や[ラズパイスクール(非公式)](https://raspi-school.com/getting-started-with-raspberrypi/)を参考に初期設定を済ませてください。

#### 手順1．プログラム自動起動設定
RaspberryPiにプログラムの書き込みと、起動した際に自動的に録画開始できるように設定します。
```/RaspberryPi_processer```内にある各ファイルを、```/home/processer```に保存します。
```
└ home
  └ processer
    ├ data
    └ autosync.py
```
これではまだ自動起動しないため、ターミナルの特権```.service```ファイルを作成し、自動起動できるように準備します。
```
sudo nano /etc/systemd/system/autosync.service
```
新規ファイルが作成され、エディターが開くので、下記内容を入力し、```ctrl+o```で保存、```ctrl+x```でエディターを閉じてください。
```
[Unit]
Description=AutoSync Service
After=network.target

[Service]
Type=simple
User=processer
WorkingDirectory=/home/processer
ExecStart=/usr/bin/python3 /home/processer/autosync.py
Restart=always
RestartSec=5

KillSignal=SIGTERM
TimeoutStopSec=15
SendSIGKILL=yes

[Install]
WantedBy=multi-user.target
```

ターミナルの特権で```.service```ファイルを読み込ませます。
```
sudo systemctl daemon-reload
sudo systemctl enable autosync.service
sudo systemctl start autosync.service
```
#### 手順2．通信設定
記録機と解析機で通信を行えるようにするため、IPアドレスを固定します。
ターミナルの特権で下記コードを実行し、IPアドレスを固定します。
```
sudo nmcli connection modify "Wired connection 1" \
  ipv4.method manual \
  ipv4.addresses 192.168.10.12/24 \
  ipv4.gateway 192.168.10.1 \
  ipv4.dns "192.168.10.1,8.8.8.8"
sudo nmcli connection up "Wired connection 1"
```
### 記録機と解析機
#### 手順1．記録機と解析機で行ったIPアドレス設定が正しく行えているか確認します。
記録機と解析機をEthernetケーブルで接続し、両機とも起動させます。
両機が起動した状態で、解析機側のターミナルで下記コードを実行し、pingが通ることを確認します。
```
ip -4 addr show eth0
ping -c 3 192.168.10.11
```
#### 手順2．記録機が解析機に接続されたときにSSHの認証で止まらないように、公開鍵認証の設定を行います。
##### 手順2-1．SSHキーペアを作成
解析機のターミナルで、下記コードを実行し、SSHキーペアを作成します。
```
ssh-keygen -t ed25519 -f /home/processer/.ssh/id_ed25519
```
#####手順2-2．公開鍵を記録機に登録する
解析機側のターミナルで、下記コードを実行し、先ほど生成したキーペアの公開鍵を記録機に登録します。
```
ssh-copy-id -i ~/.ssh/id_ed25519.pub recorder@192.168.10.11
```
#####手順2-3．フィンガープリントの確認プロンプトの実施。
SSHで初回接続時には、接続先のサーバーが本物か確認し、中間者攻撃を防ぐためのフィンガープリントの確認プロンプトが表示されます。
解析機側のターミナルで下記コードを実行し、初回認証を済ませます。
```
ssh -i /home/processer/.ssh/id_ed25519 recorder@192.168.10.11 "echo OK"
```
初回接続時は、```yes```を入力し、接続します。すると、```known_hosts```に記録機の公開鍵が登録され、次回以降の接続では```known_hosts```を参照して、なりすましや中間者攻撃を防ぎます。
２回目以降は、確認メッセージが表示されずに、```OK```が表示されます。
