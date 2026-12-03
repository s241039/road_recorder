# 手順1．
接続中のUSB機器の一覧（ID）を確認するまずは対象デバイス（GPSユニット、M5StickC Plus2、Webカメラ）をRaspberry Pi 5に接続し、lsusb で一覧を出します。
```
lsusb
```
出力例から、ID xxxx:yyyy の形式になっている部分を探します。
左側の4桁（xxxx）が ベンダーID（idVendor）右側の4桁（yyyy）が プロダクトID（idProduct）
デバイスを1つ抜き差ししながら lsusb を2回実行すると、増減した行からどの機器のIDかが確実に特定できます。

2. デバイス種別と属性を絞り込むlsusb で得たIDをもとに、udevルールに必要な SUBSYSTEM や追加属性を確認します。
シリアル通信デバイス（GPSユニット・M5StickC Plus2 など）：SUBSYSTEM=="tty" で扱うのが基本です。
Webカメラ：SUBSYSTEM=="video4linux" で扱い、複数ノードが作られる場合は ATTR{index}=="0" のようにメインの映像ストリーム側を指定します。
必要に応じて、対象デバイスパス（例: /dev/ttyUSB0、/dev/ttyACM0、/dev/video0）を指定して詳細属性を確認します。
```
udevadm info -a -n /dev/ttyUSB0 | grep -E "idVendor|idProduct|SUBSYSTEM"
```
確認方法： 調べたい機器に紐づく idVendor と idProduct の値が、想定した16進数4桁（小文字）で表示されることを確認します。

3. /etc/udev/rules.d/ に .rules ファイルを作成する調べた idVendor と idProduct を使って、固定名（SYMLINK+="..."）を定義するルールファイルを作成します。
4. ファイル名は 99-usb.rules のように番号プレフィックスを付けると管理しやすくなります。
```
sudo nano /etc/udev/rules.d/99-usb.rules
```
書き込む内容の例（各行の idVendor / idProduct は実機で確認した値に置き換えます）:
```
SUBSYSTEM=="tty", ATTRS{idVendor}=="067b", ATTRS{idProduct}=="23a3", SYMLINK+="gps0"
SUBSYSTEM=="tty", ATTRS{idVendor}=="1a86", ATTRS{idProduct}=="55d4", SYMLINK+="m5stick"
SUBSYSTEM=="video4linux", ATTRS{idVendor}=="1d6b", ATTRS{idProduct}=="0102", ATTR{index}=="0" SYMLINK+="cam0"
```
確認方法： 保存後、ファイルが /etc/udev/rules.d/99-usb.rules に存在し、構文ミスやIDの打ち間違いがないか cat /etc/udev/rules.d/99-usb.rules で確認します。

4. ルールを反映してシンボリックリンクを確認するルールファイルを置いただけでは即座に反映されない場合があるため、リロードとトリガーを実行します。
```
sudo udevadm control --reload-rules
sudo udevadm trigger
ls -l /dev/gps0 /dev/m5stick /dev/cam0
```
確認方法： ls -l の出力で /dev/gps0、/dev/m5stick、/dev/cam0 がそれぞれ実際のデバイスノード（ttyUSB*、ttyACM*、video* など）を指すシンボリックリンクとして表示されれば成功です。

5. 再起動後も同じ名前になるか最終確認する一度再起動し、USB機器をつないだ状態で再度リンクを確認します。
```
sudo reboot
```
再起動後にログインし、以下を実行します。
```
ls -l /dev/gps0 /dev/m5stick /dev/cam0
```
確認方法： 再起動後も /dev/gps0、/dev/m5stick、/dev/cam0 が欠けずに生成されていれば、以降のPythonスクリプト（gps.py、imu.py、recorder.py など）から固定パスで安定して参照できます。   
