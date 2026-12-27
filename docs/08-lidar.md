# ステップ 08 2D LiDAR で障害物までの距離を測る

## 目標

車体に 2D LiDAR を載せ、障害物までの距離を `/scan` で受け取ります。ステップ 03 の Gazebo コースを走らせ、RViz に点がどう現れるかを確認します。RPLIDAR A1 を Raspberry Pi につなぐ場合も、同じ `/scan` と座標名を使います。 [ステップ 03 の Gazebo 起動手順](03-gazebo-drive.md)

## 始める前に

仮想実験には開発PCの ROS 2 Jazzy、Gazebo、RViz を使います。実機の節を試す場合は RPLIDAR A1 と ROS 2 Jazzy を入れた Pi を用意します。 仮想実験に必要なものが未導入なら、開発PCで `sudo apt install ros-jazzy-ros-gz ros-jazzy-teleop-twist-keyboard ros-jazzy-rviz2` を実行します。

## このステップで何をしているか

2D LiDAR は水平に距離を測り、角度と距離を並べて送ります。地図を真上から見たように、その高さにある壁や障害物を点で見ることができます。

## 動画の時間

左列は YouTube の公開チャプターに直接移動します。右列は提供された文字起こしの時刻です。 [Articulated Robotics の元動画](https://www.youtube.com/watch?v=eJZXRncGaGM)

| YouTube | 文字起こし | 内容 |
| --- | --- | --- |
| [00:00](https://www.youtube.com/watch?v=eJZXRncGaGM&t=0s) | 00:00 | 導入 |
| [00:34](https://www.youtube.com/watch?v=eJZXRncGaGM&t=34s) | 00:35 | LiDAR の原理と 1D・2D・3D の違い |
| [02:47](https://www.youtube.com/watch?v=eJZXRncGaGM&t=167s) | 02:54 | ROS の `LaserScan` と `PointCloud2` |
| [04:35](https://www.youtube.com/watch?v=eJZXRncGaGM&t=275s) | 04:36 | URDF にセンサーの位置を追加 |
| [09:00](https://www.youtube.com/watch?v=eJZXRncGaGM&t=540s) | 09:03 | Gazebo の仮想 LiDAR と RViz 表示 |
| [14:43](https://www.youtube.com/watch?v=eJZXRncGaGM&t=883s) | 14:44 | RPLIDAR A1 を Raspberry Pi につなぐ |
| [18:25](https://www.youtube.com/watch?v=eJZXRncGaGM&t=1105s) | 18:26 | USB ポートの指定、回転の開始・停止、起動ファイル |
| [21:54](https://www.youtube.com/watch?v=eJZXRncGaGM&t=1314s) | 21:58 | 次の学習内容 |

## 1. LiDAR が測るもの

LiDAR は光を使って物体までの距離を測ります。1D は1方向の距離、2D は同じ高さでいろいろな方向の距離、3D は高さ方向も含めた点の集まりを測ります。このロボットは 2D を使うので、センサーと同じ高さで障害物の輪郭が見えます。

ROS の `LaserScan` には、距離の配列 `ranges` と、最初の向き `angle_min`、隣のデータまでの角度 `angle_increment` が入っています。たとえば真っ正面の値が `2.0` なら、その向きに約 2 m 先の物体があるという意味です。すべての角度と距離を組み合わせると、RViz で点を配置できます。3D の点群には、一般に `PointCloud2` を使います。 [LaserScan の定義](https://github.com/ros2/common_interfaces/blob/jazzy/sensor_msgs/msg/LaserScan.msg) · [PointCloud2 の定義](https://github.com/ros2/common_interfaces/blob/jazzy/sensor_msgs/msg/PointCloud2.msg)

## 2. モデルとシミュレーターの設定

- **センサーの位置**。車体後端の下にある `chassis` の原点から前へ **10 cm**、上へ **17.5 cm** の位置に `laser_frame` を固定します。赤い円柱はセンサーを示す簡略モデルです。 [センサーの Xacro](../description/lidar.xacro)
- **測り方**。動画は Gazebo Classic のセンサーを使います。このプロジェクトの Gazebo Harmonic では `gpu_lidar` を使い、水平360°に **360点**、シミュレーション時間で **毎秒10回**、**0.30〜12 m** の範囲を設定します。 [Gazebo の移行ガイド](https://gazebosim.org/docs/harmonic/migrating_gazebo_classic_ros2_packages/)
- **データと時刻**。ROS ブリッジが Gazebo の測定値を `sensor_msgs/msg/LaserScan` として `/scan` に届けます。メッセージの `header.frame_id` は `laser_frame`、時刻は Gazebo のシミュレーション時刻です。RViz も `use_sim_time:=true` で同じ時刻を使い、`odom → base_link → chassis → laser_frame` をたどって点を置きます。 [ROS ブリッジの設定](../config/gazebo_bridge.yaml)

## 3. Gazebo と RViz で確認する

開発 PC のパッケージディレクトリでビルドし、障害物コースを開きます。

```bash
source /opt/ros/jazzy/setup.bash &&
  colcon build --packages-select articubot_one --symlink-install \
    --cmake-args -DPython3_EXECUTABLE=/usr/bin/python3 &&
  source install/setup.bash &&
  ros2 launch articubot_one sim.launch.py \
    world:="$(ros2 pkg prefix --share articubot_one)/worlds/obstacles.world"
```

別の端末で、受信したメッセージの座標名を確認します。同じ場所で RViz を起動すると、固定フレームが `odom` の走行用設定で `/scan` が表示されます。

```bash
source install/setup.bash
ros2 topic echo /scan sensor_msgs/msg/LaserScan --qos-reliability best_effort --field header --once
rviz2 -d "$(ros2 pkg prefix --share articubot_one)/config/drive_robot.rviz" \
  --ros-args -p use_sim_time:=true
```

別の開発PC端末で、同じワークスペースに移動して実行します。

```bash
source /opt/ros/jazzy/setup.bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

操作端末で `i` は前進、`,` は後退、`j`・`l` は左・右旋回、`k` は停止です。

開始位置では、コースの手前にある障害物が約 1 m 先にあります。ステップ 03 と同じキーボード操作で前に進めると、障害物に近づくにつれて `ranges` の値が小さくなります。固定フレームを `odom` にしているので、RViz ではロボットが点の並びに近づいていきます。画面なしで実行する `gui:=false` でも、センサーの計算には OGRE2 のヘッドレス描画を使います。 [走行用 RViz の設定](../config/drive_robot.rviz) · [Gazebo のヘッドレス描画](https://gazebosim.org/api/sim/8/headless_rendering.html)

## 4. Raspberry Pi で RPLIDAR A1 を使う

Gazebo を終了してから、ステップ 04 で準備した Pi に A1 の USB アダプターを接続します。Jazzy 向けの `rplidar_ros` を入れ、端末で接続先を確認します。 [ステップ 04 の Pi 準備](04-raspberry-pi-setup.md) · [ROS Index の RPLIDAR パッケージ](https://index.ros.org/p/rplidar_ros/#jazzy)

```bash
sudo apt install ros-jazzy-rplidar-ros
ls -l /dev/serial/by-id/
ls -l /dev/serial/by-path/
```

`/dev/ttyUSB0` などの番号は、Arduino を同時につないだときなどに変わることがあります。機器を識別できる `by-id` の名前を優先し、表示されなければ USB ポートの位置を表す `by-path` を使います。アクセスできない場合は接続先の権限を確認します。Pi の Ubuntu でデバイスのグループが `dialout` なら、利用者をそのグループに追加してから SSH に入り直します。

Pi で、このステップを含むワークスペースをビルドしたあとに実行します。`実際のデバイス名` は上で確認した値に置き換えます。

```bash
source ~/ros2_ws/install/setup.bash
ros2 launch articubot_one rplidar_a1.launch.py \
  serial_port:=/dev/serial/by-id/実際のデバイス名
```

起動ファイルは、A1 向けの **115200 baud** と `laser_frame` をドライバーに設定し、実機時刻で `robot_state_publisher` を起動します。開発 PC の RViz で測定点だけを確認する場合は、固定フレームを `laser_frame` にし、表示項目 **LaserScan** のトピックを `/scan` に設定します。実機を組み立てたら、車体に対する取り付け位置と向きを測り、`laser_joint` の値を実測に合わせます。 [実機用の起動ファイル](../launch/rplidar_a1.launch.py) · [センサーの Xacro](../description/lidar.xacro)

センサーが回っているのに点が出ない場合は、まずシミュレーションと同じ `ros2 topic echo` のコマンドで `/scan` の受信を確認します。ヘッダーが届く場合は、RViz の固定フレームと時刻設定を確認します。回転の開始・停止に使う `start_motor` と `stop_motor` は、`ros2 service list -t` で名前と型を確認できます。

## 終わりの確認

`/scan` に距離が入り、RViz で障害物の輪郭が点で見えれば完了です。

うまくいかない場合は、画面が空なら `/scan` の有無と、RViz が測定時刻の座標変換を受け取れるかを確認します。
