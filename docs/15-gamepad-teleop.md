# ステップ 15 ゲームパッドで操作し、RViz で確認する

## 目標

ゲームパッドのスティックで前進・後退と旋回の速さを調整し、許可ボタンを離すと停止指令が出ることを確かめます。ロボットが返すカメラ映像、LiDAR の測定点、オドメトリを RViz で見ます。

ゲームパッドも実機も手元にない場合は、[機材なしの検証手順](15-virtual-hardware-test.md)で同じ速度指令を送り、Gazebo または擬似 Arduino で応答を確認できます。

## 始める前に

開発PCに ROS 2 Jazzy とゲームパッドを用意します。Gazebo で試す場合は ros2_control と Gazebo の接続機能も使います。 仮想実験に必要なものが未導入なら、開発PCで `sudo apt install ros-jazzy-ros-gz ros-jazzy-gz-ros2-control ros-jazzy-ros2-controllers ros-jazzy-rviz2` を実行します。

## このステップで何をしているか

パッドはボタンが押されたか、スティックがどれだけ倒れたかを数字で送ります。その数字を前進と旋回に変え、安全のため許可ボタンを押している間だけ走らせます。

## 動画の時間

左列は YouTube の公開チャプター、右列は提供された文字起こしの開始時刻です。スマートフォン操作と Foxglove は後編で扱われます。 [Articulated Robotics の元動画](https://www.youtube.com/watch?v=F5XlNiCKbrY) · [後編](https://www.youtube.com/watch?v=hkkG-Sgi9Sk)

| YouTube | 文字起こし | 内容 |
| --- | --- | --- |
| [00:00](https://www.youtube.com/watch?v=F5XlNiCKbrY&t=0s) | 00:00 | 遠隔操作とセンサーからのフィードバック |
| [02:00](https://www.youtube.com/watch?v=F5XlNiCKbrY&t=120s) | 02:01 | Linux でコントローラーを認識する |
| [05:21](https://www.youtube.com/watch?v=F5XlNiCKbrY&t=321s) | 05:26 | ROS 2 でボタンとスティックの値を見る |
| [10:23](https://www.youtube.com/watch?v=F5XlNiCKbrY&t=623s) | 10:25 | スティックを速度指令に変換する |
| [15:05](https://www.youtube.com/watch?v=F5XlNiCKbrY&t=905s) | 15:06 | ロボットで試す |
| [16:20](https://www.youtube.com/watch?v=F5XlNiCKbrY&t=980s) | 16:24 | RViz で映像と LiDAR を見る |
| [20:27](https://www.youtube.com/watch?v=F5XlNiCKbrY&t=1227s) | 20:34 | まとめ |

## 1. Linux と ROS 2 で入力を確認する

ゲームパッドを接続する開発 PC に、Jazzy の操作用パッケージを追加します。USB ケーブル、USB レシーバー、Bluetooth のいずれも、まず Linux 側から入力を読めることを確認します。WSL で USB ゲームパッドやレシーバーを使う場合は、Windows で接続したデバイスを WSL にアタッチし、Linux 側の入力デバイスとして見えることを確かめます。 [Microsoft の WSL USB 接続手順](https://learn.microsoft.com/ja-jp/windows/wsl/connect-usb)

```bash
sudo apt install evtest ros-jazzy-joy ros-jazzy-teleop-twist-joy
source /opt/ros/jazzy/setup.bash
ros2 run joy joy_enumerate_devices
```

一覧に出ない場合は `evtest` で対象のイベントデバイスを選び、ボタンを押してイベントが出るか確認します。機器が複数ある場合は、ROS 2 の一覧に出た番号を起動時に `device_id:=1` のように指定できます。 [joy のデバイス列挙と SDL マッピング](https://github.com/ros-drivers/joystick_drivers/blob/ros2/joy/README.md)

## 2. ボタンとスティックを速度指令に変える

```text
ゲームパッド → joy_node → /joy → teleop_node → /diff_drive_controller/cmd_vel
                                             走行コントローラー → 左右の車輪
```

`/joy` の `axes` はスティックの傾き、`buttons` はボタンの状態です。設定でどの値を使うか決め、`teleop_twist_joy` が前後の `linear.x` と旋回の `angular.z` に変換します。Jazzy の差動二輪コントローラーへは、時刻付きの `TwistStamped` を送ります。 [teleop_twist_joy の Jazzy パッケージ](https://index.ros.org/p/teleop_twist_joy/#jazzy) · [Jazzy の差動二輪コントローラー](https://control.ros.org/jazzy/doc/ros2_controllers/diff_drive_controller/doc/userdoc.html)

| 入力 | 標準の割り当て |
| --- | --- |
| 左スティックの上下（軸 1） | 前進・後退 |
| 左スティックの左右（軸 0） | 旋回 |
| LB / L1（ボタン 9）を押している間 | 通常。最大 0.10 m/s、0.50 rad/s |
| RB / R1（ボタン 10）を押している間 | 高速。最大 0.15 m/s、0.75 rad/s |
| 両方を離す | 速度ゼロを送る |

[joystick.yaml](../config/joystick.yaml) は SDL が認識する標準ゲームパッド用です。中心付近の 5% は小さな入力として無視し、同じ状態は毎秒 20 回送ります。動画とはボタン番号が異なるため、手元の機器では `ros2 topic echo /joy` で番号と符号を確認します。

SDL の標準マッピングに対応しない機器は、設定をコピーして `axis_linear.x`、`axis_angular.yaw`、`enable_button`、`enable_turbo_button` を実際の入力に合わせます。そのファイルを `input_driver:=joy_node config_file:=/絶対パス/joystick.yaml` で指定します。最初は車輪を動かさず、スティックと許可ボタンの組み合わせに対応する値を確認します。

## 3. Gazebo で試す

パッケージのディレクトリでビルドし、Gazebo 側で差動二輪コントローラーを起動します。

```bash
source /opt/ros/jazzy/setup.bash &&
  colcon build --packages-select articubot_one --symlink-install \
    --cmake-args -DPython3_EXECUTABLE=/usr/bin/python3 &&
  source install/setup.bash &&
  ros2 launch articubot_one sim.launch.py drive_mode:=ros2_control
```

別の端末でゲームパッド操作を起動します。

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
ros2 launch articubot_one joystick.launch.py
```

さらに別の端末で、入力と出力を必要に応じて個別に確認します。

```bash
ros2 topic echo /joy sensor_msgs/msg/Joy
ros2 topic echo /diff_drive_controller/cmd_vel geometry_msgs/msg/TwistStamped
```

スティックだけを動かしても走らず、許可ボタンを押すと走り、離すと減速して止まることを確認します。ゲームパッド入力や通信が途絶えた場合は、差動二輪コントローラーが最後の速度指令から **0.5 秒**で減速を始めます。キーボード操作など、他の速度指令を出すプログラムは終了してから試します。

## 4. 実機と RViz で確かめる

Gazebo を終了し、[ステップ 14](14-arduino-ros2-control.md#3-車輪を浮かせて起動する) の手順で車輪を浮かせ、実機の走行コントローラーを有効にします。開発 PC と Pi の ROS ドメインをそろえ、開発 PC では実機時刻を使います。

```bash
ros2 launch articubot_one joystick.launch.py use_sim_time:=false
```

通常モードで前後・左右・停止を確認してから床で試します。RViz は既存の [走行設定](../config/drive_robot.rviz) を使います。次のコマンドは実機用です。Gazebo を使う場合は末尾に `--ros-args -p use_sim_time:=true` を追加します。

```bash
rviz2 -d "$(ros2 pkg prefix --share articubot_one)/config/drive_robot.rviz"
```

- **RobotModel と TF**。固定フレーム `odom` から車体の推定位置と向きを見る。
- **RGB Image**。前方の映像を見る。Wi-Fi で遅れる場合は、ステップ 09 の画像圧縮手順で圧縮トピックを作り、`rqt_image_view` で表示して比べる。 [ステップ 09 の画像圧縮](09-rgb-camera.md#3-画像を圧縮して送る)
- **LiDAR**。周囲の壁や物までの距離を点で見る。水平スキャンの高さにある物体を表示するので、床の段差は目視で確認する。 [ステップ 08 の LiDAR](08-lidar.md)

Windows に接続した USB パッドとキーボードの切り替えは[ステップ 17](17-wsl-gamepad.md)を参照してください。

## 終わりの確認

パッド入力で前進・旋回し、許可ボタンを離して止まれば完了です。

うまくいかない場合は、パッドは見えるのに動かない場合は、`/joy` の軸番号と許可ボタンの番号を確認します。
