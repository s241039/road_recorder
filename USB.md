# 接続デバイスに固定のデバイス名を割り当てる
## 手順1．ベンダーID、プロダクトIDを調べる
WebカメラやGPSユニット、M5StickC Plus2などの余分なものを接続せず、キーボードやマウスなど必要なものだけをRaspberry Pi 5に接続し、ターミナルでlsusbを実行します。
```
lsusb
```
その後、Webカメラを追加で接続して、lsusbを実行します。増加したものがWebカメラになります。
出力内容の、```ID xxxx:yyyy```といった記載内容に注目します。
左側の4桁```xxxx```が ベンダーID（idVendor）、右側の4桁```yyyy```が プロダクトID（idProduct）です。
下記の例の場合は、```1234```がベンダーID、```abcd```がデバイスIDになります。
例```Bus 001 Device 001: ID 1234:abcd```
このベンダーIDとデバイスIDを控えておいてください。
GPSユニット、M5Stick CPlus2についても同じことを行います。

2. 控えたIDをもとに、udevルールを作成する。
ターミナルの特権で、```.rules```ファイルを作成します。
```
sudo nano /etc/udev/rules.d/99-usb.rules
```
新規ファイルが作成され、エディターが開くので、書込内容の例を参考にしながら、下記内容を先ほど控えた値に置き換えて記入し、ctrl+Oで保存、ctrl+Xでエディターを閉じてください。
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
