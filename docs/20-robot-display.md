# ステップ20　ロボットの画面で速度と LiDAR を確認する

Raspberry Pi の画面に、車輪コントローラへの速度指令、車輪から推定した速度、LiDAR の受信状態を表示します。実機の画面がなくても、開発PCの Gazebo で同じ画面を試せます。

## 始める前に

- **Gazebo で試す**。Ubuntu 24.04 または GUI が開ける WSL（WSLg）に ROS 2 Jazzy とこのリポジトリを用意します。
- **Pi に画面をつなぐ**。Pi と対応する電源、HDMI ケーブル、画面用の USB データケーブル、確認用のキーボードまたはマウスを用意します。この動画の画面は Waveshare 7-inch HDMI LCD (H) ケース付き、1024×600 です。ケースなしと寸法が異なる場合があるため、固定具は手元のモデルに合わせます。 [Waveshare の製品資料](https://www.waveshare.com/wiki/7inch_HDMI_LCD_%28H%29)

## 何をしているか

自転車で「出したい速さ」と速度計が示す速さが違うことがあるように、ロボットでも**速度指令**と**車輪から見積もった速度**は別々です。同時に表示すると、操作が届いたか、車輪を動かした結果が返ってきたかを切り分けられます。

| 画面の項目 | 見ているデータ |
| --- | --- |
| **Wheel controller command** | `/diff_drive_controller/cmd_vel`。車輪コントローラが受け取る指令。ゲームパッドでも Nav2 でも同じ場所で確認できる |
| **Estimated motion** | `/odom`。車輪が回った量から計算した車体の速度 |
| **LiDAR scan** | `/scan`。1回のスキャンに含まれる距離の数 |
| **No recent data** | そのデータをまだ受信していないか、最後の受信から2秒以上たった状態。速度ゼロとは意味が違う |

画面は ROS のトピックを読み取るだけなので、画面を閉じても走行や LiDAR の設定は変わりません。動画の目のアニメーションや LiDAR の回転ボタンに代えて、ここではデータの有無と数値を表示します。実機で LiDAR の回転制御が必要な場合は `ros2 service list -t` で、接続しているドライバーが公開する `start_motor` と `stop_motor` の名前と型を確認できます。

## 1. WSL A で Gazebo を起動する

未導入のパッケージを用意します。

```bash
sudo apt install python3-tk ros-jazzy-ros-gz ros-jazzy-gz-ros2-control \
  ros-jazzy-ros2-controllers ros-jazzy-teleop-twist-keyboard
```

以下は **WSL A（Gazebo）・B（状態画面）・C（操作）**の各タブで最初に実行します。同じ ROS ドメインにそろえると、3つの端末で情報をやり取りできます。

```bash
cd ~/project/workspaces/articubot_one
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=20
```

WSL A で一度ビルドし、Gazebo を起動します。

```bash
colcon build --packages-select articubot_one --symlink-install &&
  source install/setup.bash &&
  export GZ_PARTITION=articubot_step20 &&
  ros2 launch articubot_one sim.launch.py drive_mode:=ros2_control joystick:=false gui:=false
```

`Configured and activated diff_drive_controller` が出たら次へ進みます。Gazebo の画面も見たい場合は、初回起動時に `gui:=false` を `gui:=true` に変えます。

## 2. WSL B で状態画面を開く

```bash
source install/setup.bash
ros2 run articubot_one robot_status
```

**Robot status** ウィンドウで **Estimated motion** にほぼゼロの速度、**LiDAR scan** に **Receiving** が出れば、Gazebo から読み取れています。

## 3. WSL C で前進と停止を確認する

```bash
source install/setup.bash
ros2 run articubot_one sim_teleop
```

操作端末で `k` → Enter を押してキーボードを選びます。`i` を押すと **Wheel controller command** に正の前進速度が出て、少し遅れて **Estimated motion** が変化します。`k` で停止します。停止後に指令が送られなくなると、指令欄は **No recent data** に戻ります。速度が止まったかは推定速度の欄で確認します。

すでに Nav2 を使っている場合は、状態画面の端末をその実習と同じ ROS ドメインにそろえます。車輪に届く直前の指令を見るため、手動入力と自動走行のどちらも確認できます。

## 4. 実機の Raspberry Pi に画面をつなぐ

1. 電源を切った状態で、Pi の HDMI と画面をつなぎます。対応する USB データ端子に USB をつなぎます。HDMI は映像を運び、USB はタッチ入力を運びます。USB で画面にも給電する構成では、画面の仕様と電源の余裕を確認します。動画は給電付き USB ハブを使っています。 [Waveshare の接続手順](https://www.waveshare.com/wiki/7inch_HDMI_LCD_%28H%29_%28with_case%29)
2. 起動後、まず画面が映るか、次にタッチが効くかを確認します。以前 `multi-user.target` に切り替えた Pi で、デスクトップ環境とログイン画面をすでに導入済みなら、`systemctl get-default` で確認します。デスクトップ起動へ戻す場合は `sudo systemctl set-default graphical.target` を実行し、作業を保存してから再起動します。画面の付かない Ubuntu Server 構成ではデスクトップ環境の準備が先です。 [ステップ11の起動設定](11-robot-assembly.md)
3. 逆さに取り付けた場合、まずデスクトップのディスプレイ設定で180°回転させます。タップした場所が指先と一致するか、画面の四隅で確かめます。 [GNOME の画面の向き設定](https://help.gnome.org/gnome-help/look-resolution.html.ja)

**X11 のみ**、デスクトップ上で開いた端末から `xrandr --query` と `xinput list` で出力名とタッチデバイスを調べられます。単一画面でタッチ座標が反転しない場合は、元の値を `xinput list-props "デバイス名"` で控えてから調整します。次の名前は実際の出力名とデバイス名に置き換えます。180°回転では、左端と右端、上端と下端を両方入れ替えます。

```bash
xrandr --output HDMI-1 --rotate inverted
xinput set-prop "タッチデバイスの実際の名前" "Coordinate Transformation Matrix" \
  -1 0 1 0 -1 1 0 0 1
```

Wayland の場合は、デスクトップ側の画面とタッチ設定を使います。SSH で `DISPLAY=:0` を指定する動画の方法は、Pi に X11 のデスクトップが開き、そのユーザーのセッションにアクセスできるときに使えます。まず Pi 本体の画面で端末を開くと、どのセッションに表示するかを設定せずに試せます。

## 5. Pi 本体の端末で状態画面を開く

ROS 2 Jazzy とこのリポジトリを入れた Pi で、`python3-tk` を追加、ビルドし、デスクトップ上の端末から起動します。作業場所はリポジトリをビルドできるワークスペースです。

```bash
cd ~/ros2_ws
sudo apt install python3-tk
source /opt/ros/jazzy/setup.bash
colcon build --packages-select articubot_one --symlink-install &&
  source install/setup.bash &&
  ros2 run articubot_one robot_status
```

センサーと車輪の ROS ノードも使う場合は、各起動端末と状態画面の ROS ドメインをそろえます。LiDAR の受信だけでも表示できます。車輪を有効にする手順は機器ごとの設定に合わせます。 [実機の駆動設定](14-arduino-ros2-control.md)・[LiDAR の接続](08-lidar.md)

## 困ったときに確認する

| 症状 | 確認すること |
| --- | --- |
| Pi で映像だけ出る | USB がデータ通信対応か、画面のタッチ用端子につないでいるか確認します。 |
| 画面を開けない | 開発PCのデスクトップ、WSLg、Pi 本体のデスクトップのいずれかにウィンドウを開ける端末を使います。 |
| 全項目が No recent data | 状態画面と Gazebo の `ROS_DOMAIN_ID` が同じか、Gazebo が動いているか確認します。 |
| 指令は変わるが推定速度が変わらない | `ros2 control list_controllers` で差動駆動コントローラが `active` か、`/odom` が更新されているか確認します。 |

## 動画のチャプター

| 開始 | 内容 |
| --- | --- |
| 0:00 / 1:03 | 画面の使い道と機種 |
| 1:37 / 2:41 | 固定、配線、映像とタッチの向き |
| 4:11 / 6:25 | ROS の情報を表示する GUI、まとめ |
