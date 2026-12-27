# ステップ 12 ros2_control で Gazebo の車輪を動かす

## 目標

「前進して」「左へ曲がって」という車体の指令が、左右の車輪それぞれの回転速度にどう変わるかを確かめます。今回は Gazebo の車輪を使い、次のステップで実機のモーターと通信するための土台を学びます。

## 始める前に

開発PCの ROS 2 Jazzy と Gazebo を使います。「ビルドして起動する」で車輪制御とキーボード操作のパッケージを入れます。

## このステップで何をしているか

キー操作は「毎秒何 m 進みたいか」を送ります。ros2_control はその指令を左右の車輪の回転速度に変え、回転した結果も読み取ります。

## 動画の時間

左列は YouTube の公開チャプター、右列は提供された文字起こしの開始時刻です。 [Articulated Robotics の元動画](https://www.youtube.com/watch?v=4QKsDf1c4hc)

| YouTube | 文字起こし | 内容 |
| --- | --- | --- |
| [00:00](https://www.youtube.com/watch?v=4QKsDf1c4hc&t=0s) | 00:00 | ros2_control を使う理由 |
| [02:28](https://www.youtube.com/watch?v=4QKsDf1c4hc&t=148s) | 02:34 | ハードウェアと指令・状態 |
| [05:19](https://www.youtube.com/watch?v=4QKsDf1c4hc&t=319s) | 05:22 | コントローラーの役割 |
| [07:09](https://www.youtube.com/watch?v=4QKsDf1c4hc&t=429s) | 07:14 | Controller Manager |
| [08:10](https://www.youtube.com/watch?v=4QKsDf1c4hc&t=490s) | 08:16 | Gazebo への組み込み |
| [12:28](https://www.youtube.com/watch?v=4QKsDf1c4hc&t=748s) | 12:30 | コントローラーの設定 |
| [17:33](https://www.youtube.com/watch?v=4QKsDf1c4hc&t=1053s) | 17:38 | 起動と走行 |
| [21:06](https://www.youtube.com/watch?v=4QKsDf1c4hc&t=1266s) | 21:12 | コントローラーの自動起動 |
| [22:30](https://www.youtube.com/watch?v=4QKsDf1c4hc&t=1350s) | 22:32 | 補足と次のステップ |

## 1. 車体の指令を左右の車輪に伝える

```text
キーボード → 車体の前進・旋回指令 → 差動二輪コントローラー → 左右輪の速度指令
                                 ↑                             ↓
                      車輪の位置・速度 ← ハードウェアインターフェース ← Gazebo
```

- **ハードウェアインターフェース**は、車輪の値を読み書きする窓口です。このロボットの左右輪はそれぞれ、速度を設定する `velocity` 指令と、今の回転角・回転速度を読み取る `position`、`velocity` の状態を持ちます。
- **差動二輪コントローラー**は、車体の進み方を左右の車輪の回り方に変換します。両輪を同じ速度で前に回すと直進し、左右を反対向きに回すとその場で旋回します。車輪が実際にどれだけ回ったかを使い、ロボットがどのくらい移動したかを推定して `/odom` に出します。
- **Joint State Broadcaster** は左右輪の角度と速度を `/joint_states` へ配信します。その角度を使って `robot_state_publisher` が車輪の向きを TF に反映します。
- **Controller Manager** は、状態を読む、コントローラーを更新する、指令を書き込む、という流れを繰り返します。左右の速度指令を差動二輪コントローラーが占有し、読み取り用の状態は複数のコントローラーで共有できます。 [Controller Manager の仕様](https://control.ros.org/jazzy/doc/ros2_control/controller_manager/doc/userdoc.html)

## 2. このパッケージで使う設定

| ファイル | 役割 |
| --- | --- |
| [description/ros2_control.xacro](../description/ros2_control.xacro) | 左右輪の指令と状態を定義。Gazebo Harmonic のプラグインが Controller Manager を起動する。 |
| [config/ros2_controllers.yaml](../config/ros2_controllers.yaml) | 左右輪の名前、車輪の間隔 **0.35 m**、半径 **0.05 m**、制御周期 **100 Hz**、オドメトリ配信の設定 **30 Hz** を指定する。 |
| [launch/sim.launch.py](../launch/sim.launch.py) | `drive_mode:=ros2_control` で、Controller Manager の準備を待つ `spawner` を起動し、両コントローラーを有効にする。 |

通常起動ではステップ 03 の Gazebo DiffDrive を使います。`drive_mode:=ros2_control` のときは、車輪制御・オドメトリ・関節状態を ros2_control が担当します。シミュレーション時刻、カメラ、LiDAR のブリッジは両モードで共通です。Gazebo Harmonic の接続には `gz_ros2_control` を使います。 [Gazebo Harmonic と Jazzy のプラグイン](https://control.ros.org/jazzy/doc/gz_ros2_control/doc/index.html)

## 3. ビルドして起動する

Ubuntu 24.04 と ROS 2 Jazzy の開発 PC で、不足するパッケージを入れます。

```bash
sudo apt install ros-jazzy-gz-ros2-control ros-jazzy-ros2-control \
  ros-jazzy-ros2-controllers ros-jazzy-teleop-twist-keyboard
```

パッケージのディレクトリでビルドし、Gazebo を起動します。

```bash
source /opt/ros/jazzy/setup.bash &&
  colcon build --packages-select articubot_one --symlink-install \
    --cmake-args -DPython3_EXECUTABLE=/usr/bin/python3 &&
  source install/setup.bash &&
  ros2 launch articubot_one sim.launch.py drive_mode:=ros2_control
```

GUI を開かない場合は `gui:=false`、深度カメラも試す場合は `camera_mode:=rgbd` を追加します。同じネットワーク上の別の ROS システムと混ざる場合は、この実習用の `ROS_DOMAIN_ID` を決め、起動と確認に使う全端末でそろえます。

## 4. コントローラーを確認して走らせる

別の端末で確認します。

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
ros2 control list_controllers
ros2 control list_hardware_interfaces
```

`diff_drive_controller` と `joint_state_broadcaster` が `active` で、左右輪の各 `velocity` 指令が `claimed` なら、左右輪の指令を出せる状態です。この時点で左右輪の `position` と `velocity` を状態として読めます。

キーボードの速度指令は、Jazzy の差動二輪コントローラーが受け取る **時刻付き**の `TwistStamped` で送ります。シミュレーション時刻を使い、送信先を `/diff_drive_controller/cmd_vel` に合わせます。 [Jazzy の diff_drive_controller の仕様](https://control.ros.org/jazzy/doc/ros2_controllers/diff_drive_controller/doc/userdoc.html)

```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args \
  -p stamped:=true -p use_sim_time:=true -p frame_id:=base_link \
  -r cmd_vel:=/diff_drive_controller/cmd_vel
```

操作端末で `i` は前進、`k` は停止、`,` は後退、`j` と `l` は左右の旋回です。指令が途切れると、最後の指令からシミュレーション時間で **0.5 秒**後にコントローラーが減速を始めます。キーを短く押して停止するのは、この設定で想定した動作です。

さらに別の端末で `source install/setup.bash` を実行し、オドメトリ、車輪の状態、TF を確認できます。カメラと LiDAR も [走行用の RViz 設定](../config/drive_robot.rviz) から表示できます。

```bash
ros2 topic echo /odom nav_msgs/msg/Odometry --field pose --once
ros2 topic echo /joint_states sensor_msgs/msg/JointState --once
rviz2 -d "$(ros2 pkg prefix --share articubot_one)/config/drive_robot.rviz" \
  --ros-args -p use_sim_time:=true
```

Gazebo のロボットの動きと、RViz の `odom` を基準としたモデルの移動を見比べます。`/odom` は車輪の回転から求めた推定値なので、車輪が滑った場合などは Gazebo 内で実際に動いた位置と差が出ます。

## 終わりの確認

2つのコントローラーが `active` になり、Gazebo で動かすと `/odom` の推定位置が変われば完了です。

うまくいかない場合は、コントローラーがまだ見つからない場合は、Gazebo の端末で起動完了のログを確認します。
