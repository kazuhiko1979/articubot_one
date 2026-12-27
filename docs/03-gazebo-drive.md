# ステップ 03 Gazebo で差動二輪ロボットを走らせる

## 目標

ステップ 02 のロボットを Gazebo に生成し、キーボードから前進・後退・旋回させます。走行中は RViz で、車輪の回転から推定したロボットの位置を確認します。

動画では Gazebo Classic を使っています。このプロジェクトは ROS 2 Jazzy に合わせて Gazebo Harmonic と `ros_gz` を使います。 [Gazebo の移行ガイド](https://gazebosim.org/docs/harmonic/migrating_gazebo_classic_ros2_packages/)

## 始める前に

開発PCの ROS 2 Jazzy を使います。Gazebo、キーボード操作、RViz のパッケージを「ビルドと起動」で追加します。

## このステップで何をしているか

Gazebo は床や衝突を計算する仮想の実験室です。左右のタイヤを同じ速さで回すと直進し、左右で速さを変えると曲がります。RViz では車輪の回転から推定した位置を見ます。

## ビルドと起動

Ubuntu の ROS 2 Jazzy で、不足している場合は Gazebo 連携と操作用のパッケージをインストールします。

```bash
sudo apt install ros-jazzy-ros-gz ros-jazzy-teleop-twist-keyboard ros-jazzy-rviz2
```

ステップ 02 の `robot_state_publisher` と関節操作 GUI を終了し、パッケージディレクトリで実行します。

```bash
source /opt/ros/jazzy/setup.bash &&
  colcon build --packages-select articubot_one --symlink-install \
    --cmake-args -DPython3_EXECUTABLE=/usr/bin/python3 &&
  source install/setup.bash &&
  ros2 launch articubot_one sim.launch.py
```

[sim.launch.py](../launch/sim.launch.py) が Gazebo、ROS ブリッジ、`robot_state_publisher` を起動し、`/robot_description` からロボットを生成します。`/clock` は Gazebo の時間を ROS に伝えます。`robot_state_publisher` の `use_sim_time` は起動時に有効になります。 [Gazebo と ROS 2 の連携](https://gazebosim.org/docs/harmonic/ros2_integration/)

## 操作と表示

別の端末で同じパッケージディレクトリを開き、キーボード操作を起動します。その端末にフォーカスを置き、`i` で前進、`,` で後退、`j` と `l` で旋回、`k` で停止します。

```bash
source install/setup.bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p speed:=0.2 -p turn:=0.6
```

さらに別の端末で [走行用 RViz 設定](../config/drive_robot.rviz) を開きます。`odom` が固定フレームなので、走行するとグリッド上でロボット全体が移動します。

```bash
source install/setup.bash
rviz2 -d "$(ros2 pkg prefix --share articubot_one)/config/drive_robot.rviz" \
  --ros-args -p use_sim_time:=true
```

## モデルと制御の関係

- `/cmd_vel` の `linear.x` は前後の速さ、`angular.z` は旋回の速さです。DiffDrive がその2つを左右輪の回転に変換します。
- [Gazebo の設定](../description/gazebo_control.xacro) はステップ 02 の車輪寸法を再利用し、車輪間隔を **0.35 m**、半径を **0.05 m** として渡します。床に固定球を引きずる抵抗を小さくするため、キャスターの摩擦係数は両方向とも **0.001** に設定しています。
- 車輪が回った量から計算する位置の推定値を**オドメトリ**と呼びます。Gazebo の DiffDrive は `/odom` と `odom → base_link` の TF を送り、`robot_state_publisher` は Gazebo から届く `/joint_states` で左右輪の TF を更新します。Gazebo の画面はシミュレーション内の実際の位置、RViz は推定した位置を示します。
- [共通ブリッジ](../config/gazebo_bridge.yaml) は Gazebo の時刻とセンサー情報を ROS に届けます。[走行用ブリッジ](../config/gazebo_drive_bridge.yaml) は速度指令を Gazebo に届け、関節角・オドメトリ・TF を ROS へ返します。

## 障害物コースと確認

シミュレーションを一度終了し、[障害物コース](../worlds/obstacles.world) を指定して起動します。`gui:=false` を加えると、画面を出さずに同じシミュレーションを実行できます。

```bash
source install/setup.bash
ros2 launch articubot_one sim.launch.py \
  world:="$(ros2 pkg prefix --share articubot_one)/worlds/obstacles.world"
```

コースには初めからロボットを置かず、起動時に生成します。走行しない場合は、操作中に `/cmd_vel` に指令が届くか、`/odom` と `/joint_states` が変化するかを順に確認します。

```bash
ros2 topic echo /cmd_vel
ros2 topic echo /odom --once
ros2 topic echo /joint_states --once
```

## 終わりの確認

Gazebo で前進とその場旋回ができ、停止キーを押して止まれば完了です。

うまくいかない場合は、gazebo が一時停止中でないか、キーボード操作の端末に入力が入っているか確認します。
