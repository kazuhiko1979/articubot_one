# ステップ 13 Gazebo の旋回誤差と LiDAR の時刻を調べる

## 目標

Gazebo 上の車体が向いている方向と、車輪の回転から計算した方向を見比べます。車輪が滑ると両者に差が出ます。LiDAR の測定時刻にロボットの位置と向きが分かるかも確かめます。

## 動画の時間

時刻は提供された補足動画の文字起こしに合わせています。補足動画は前回の動画の概要欄から開けます。 [前回の動画と概要欄](https://www.youtube.com/watch?v=4QKsDf1c4hc)

| 時刻 | 内容 |
| --- | --- |
| 00:00 | 実機の寸法と取り付け位置を URDF に反映する |
| 01:42 | Gazebo の時計を調べる |
| 05:19 | 車輪の接触形状を変えて旋回を比べる |
| 07:34 | LiDAR と TF の時刻のずれを調べる |
| 08:56 | 走行モードを起動引数で切り替える |
| 15:37 | 両方のモードを試す |
| 16:13 | RViz の表示を保存する |
| 17:06 | 実機制御に向けたまとめ |

## 1. 実機の寸法を測る

左右の駆動輪の中点が現在のモデルの `base_link` です。前が X、左が Y、上が Z です。実機に合わせるときは、測った値を記録してからモデルとコントローラーの設定を一緒に確認します。

| 実機で測るもの | 反映先 |
| --- | --- |
| 駆動輪の半径と、タイヤ中心間の距離 | [車体の Xacro](../description/robot_core.xacro) の `wheel_radius` と `wheel_offset`（間隔の半分）、[コントローラー設定](../config/ros2_controllers.yaml) の `wheel_radius` と `wheel_separation`（間隔全体） |
| 車体の寸法とキャスターの位置 | 車体の Xacro の車体寸法と `caster_wheel_joint` |
| カメラと LiDAR の位置・向き | [カメラの Xacro](../description/camera.xacro) の `camera_joint` と [LiDAR の Xacro](../description/lidar.xacro) の `laser_joint`。いずれも親の `chassis` が基準。 |

現在の車体寸法はステップ 02 のシミュレーション値です。実機での測定後に更新します。 [ステップ 11 の組み立て記録](11-robot-assembly.md)

## 2. 円柱と球で旋回を比べる

車輪の **visual** は RViz や Gazebo で見る形、**collision** は床などに触れる判定に使う形です。円柱の車輪を左右に逆回転させると、接地している幅の中でも横向きにこする動きが出ます。球にすると、平らな床と接する場所をより狭く表現できます。車輪の見た目と慣性は円柱のままです。

[ステップ 12](12-ros2-control-simulation.md) の依存パッケージを入れた環境で起動します。既定の `wheel_collision:=auto` は `ros2_control` で球、Gazebo DiffDrive で円柱を選びます。

```bash
source /opt/ros/jazzy/setup.bash &&
  colcon build --packages-select articubot_one --symlink-install \
    --cmake-args -DPython3_EXECUTABLE=/usr/bin/python3 &&
  source install/setup.bash &&
  ros2 launch articubot_one sim.launch.py drive_mode:=ros2_control \
    world:="$(ros2 pkg prefix --share articubot_one)/worlds/obstacles.world"
```

ステップ 12 と同じキーボード操作でその場旋回し、停止後の Gazebo の車体と RViz のロボットの向きを確認します。いったん終了し、同じ起動コマンドに `wheel_collision:=cylinder` を追加して比較します。球を明示的に選ぶときは `wheel_collision:=sphere` です。

ヘッドレスの障害物ワールドで、同じ角速度指令を約 1 回転分送り、停止前後の角度変化を比較しました。`ros2_control` では、Gazebo の車体姿勢と `/odom` の角度差は**円柱で約 43.6°、球で 0.01° 未満**でした。数値はこの比較試験での結果です。

## 3. シミュレーションの時計と LiDAR の測定時刻を確かめる

Gazebo Harmonic では、シミュレーションの時計を `ros_gz_bridge` が ROS の `/clock` に渡します。このワールドの起動試験では、受信した `/clock` の時刻差の中央値は **1 ms** でした。動画の `publish_rate: 400.0` は Gazebo Classic 用なので、Harmonic では既存の共通ブリッジで時刻を受け取ります。 [Gazebo Harmonic と ROS 2 の接続](https://gazebosim.org/docs/harmonic/ros2_integration/) · [Harmonic の時刻配信の実装](https://github.com/gazebosim/gz-sim/blob/gz-sim8/src/SimulationRunner.cc)

別の端末で `source /opt/ros/jazzy/setup.bash` を実行してから確認します。

```bash
ros2 topic info /clock
ros2 topic hz /clock
```

`ros2 topic hz` は端末が実時間で受信した頻度です。端末の負荷やシミュレーションの実行速度で変わります。

LiDAR の点を `odom` 上に置くには、スキャン時刻の `odom → base_link → chassis → laser_frame` が必要です。RViz の固定フレームを `odom` にし、シミュレーションでは `use_sim_time:=true` を使います。点が飛ぶ場合は `/scan` のヘッダーを確認し、TF の遅延と車輪によるオドメトリ誤差を分けて調べます。 [ROS 2 Jazzy の TF デバッグ手順](https://docs.ros.org/en/jazzy/Tutorials/Intermediate/Tf2/Debugging-Tf2-Problems.html)

```bash
ros2 topic echo /scan sensor_msgs/msg/LaserScan --field header --once
ros2 run tf2_ros tf2_monitor odom laser_frame --ros-args -p use_sim_time:=true
```

今回の短時間の旋回試験では、両方の走行モードで取得したスキャンの測定時刻に TF を引けました。地図作成時のにじみや、長時間・高負荷での同期は別途確認が必要です。

## 4. 走行モードと RViz を切り替える

| 起動引数 | キーボード指令の送り先 |
| --- | --- |
| `drive_mode:=ros2_control` | `/diff_drive_controller/cmd_vel` に時刻付きの `TwistStamped)。[ステップ 12 の操作手順](12-ros2-control-simulation.md#4-コントローラーを確認して走らせる)を使う。 |
| `drive_mode:=gazebo` | 既定のモード。`/cmd_vel` に `Twist`。[ステップ 03 の操作手順](03-gazebo-drive.md#操作と表示)を使う。 |

起動引数は [sim.launch.py](../launch/sim.launch.py) から [rsp.launch.py](../launch/rsp.launch.py) に渡り、起動時に Xacro を展開します。コントローラーの自動起動は `ros2_control` モードで有効です。

既存の設定で RViz を開くと、車体、LiDAR、RGB 画像を一緒に見られます。

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
rviz2 -d "$(ros2 pkg prefix --share articubot_one)/config/drive_robot.rviz" \
  --ros-args -p use_sim_time:=true
```

当たり判定を見たいときは、**RobotModel** の **Collision Enabled** をオンにします。表示を調整して次回も使う場合は、RViz の **File → Save Config As** で任意の場所に保存し、次回 `rviz2 -d` にそのファイルを渡します。
