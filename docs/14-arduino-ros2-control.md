# ステップ 14 ros2_control を実機の Arduino につなぐ

## 目標

Gazebo で使った差動二輪コントローラーを、USB シリアルで Arduino につなぎます。まず車輪の回転が ROS 2 に届くことを見て、次に低速で走行し、車輪から計算した距離と向きを実測値と比べます。

Arduino や車体が手元にない場合は、[擬似シリアル端末を使う補足手順](15-virtual-hardware-test.md#2-arduino-を擬似シリアル端末で再現する)で実機用の起動経路を試せます。

## 始める前に

ROS 2 Jazzy とこのリポジトリをビルドできる Pi、対応ファームウェア入りの Arduino、エンコーダー付きの車輪を用意します。車輪を浮かせて試します。

## このステップで何をしているか

Gazebo の車輪を実物の車輪に置き換えます。PC が送りたい速さを伝え、Arduino がモーターを動かして、何回転したかを返します。

## 動画の時間

左列は YouTube の公開チャプター、右列は提供された文字起こしの開始時刻です。 [Articulated Robotics の元動画](https://www.youtube.com/watch?v=4VVrTCnxvSw)

| YouTube | 文字起こし | 内容 |
| --- | --- | --- |
| [00:00](https://www.youtube.com/watch?v=4VVrTCnxvSw&t=0s) | 00:00 | 車体速度、コントローラー、モーターのつながり |
| [02:32](https://www.youtube.com/watch?v=4VVrTCnxvSw&t=152s) | 02:33 | ドライバーを入れる |
| [05:38](https://www.youtube.com/watch?v=4VVrTCnxvSw&t=338s) | 05:40 | シリアルとエンコーダーの設定 |
| [08:36](https://www.youtube.com/watch?v=4VVrTCnxvSw&t=516s) | 08:41 | 実機用 launch |
| [16:13](https://www.youtube.com/watch?v=4VVrTCnxvSw&t=973s) | 16:14 | 車輪・カメラ・LiDAR の試験 |
| [20:15](https://www.youtube.com/watch?v=4VVrTCnxvSw&t=1215s) | 20:18 | オドメトリの校正 |
| [23:31](https://www.youtube.com/watch?v=4VVrTCnxvSw&t=1411s) | 23:38 | Gazebo と実機の切り替え |
| [30:38](https://www.youtube.com/watch?v=4VVrTCnxvSw&t=1838s) | 30:44 | まとめ |

## 1. 車体速度が Arduino に届くまで

差動二輪コントローラーは `TwistStamped` の前進速度 `linear.x` と旋回速度 `angular.z` を、左右輪の回転速度に変えます。ドライバーはその速度を、Arduino の制御が 1 回進む間に何カウント回すかに換算して、`m` コマンドで送ります。Arduino が `e` コマンドに返す左右の累積カウントは、回転角と回転速度に変換されます。`robot_state_publisher` は `/joint_states` の回転角を TF に反映し、RViz は TF から車輪と車体の位置や向きを表示します。 [ステップ 07 のモーターとエンコーダー](07-motor-control.md) · [ステップ 12 の制御の流れ](12-ros2-control-simulation.md)

## 2. Raspberry Pi にドライバーを入れる

[ステップ 04 の Pi ワークスペース](04-raspberry-pi-setup.md)を用意し、このステップのファイルが入った状態にします。Arduino 側はステップ 07 の `e` と `m` に対応するファームウェアを使います。USB の通信速度は **57,600 baud**、Arduino 側の制御周期は **30 Hz** です。別のファームウェアを使う場合は、対応するドライバーと設定を確認します。

動画作者の `diffdrive_arduino` の Humble ブランチで、下記のコミットを Jazzy でビルドできることを確認しました。シリアルライブラリは Ubuntu の `libserial-dev` を使います。 [確認した作者版のコミット](https://github.com/joshnewans/diffdrive_arduino/tree/e5eddd2982f4eda21a88835f98bb2ea59e59ab6a)

```bash
sudo apt install libserial-dev ros-jazzy-ros2-control ros-jazzy-ros2-controllers
cd ~/ros2_ws
git clone --branch humble https://github.com/joshnewans/diffdrive_arduino.git src/diffdrive_arduino
git -C src/diffdrive_arduino checkout --detach e5eddd2982f4eda21a88835f98bb2ea59e59ab6a
source /opt/ros/jazzy/setup.bash
colcon build --packages-select articubot_one diffdrive_arduino --symlink-install \
  --cmake-args -DPython3_EXECUTABLE=/usr/bin/python3
source install/setup.bash
```

すでに同じドライバーを取得済みなら、作業中の変更とコミットを確認してからビルドします。Gazebo を使う開発 PC のワークスペースでは、Arduino ドライバーの追加は任意です。

## 3. 車輪を浮かせて起動する

1. Gazebo と既存のモーター操作ノードを終了します。車体を安定した台で支え、車輪を浮かせ、モーター電源をすぐに切れる状態にします。
2. `ls -l /dev/serial/by-id/ /dev/serial/by-path/` で Arduino のポートを確認します。LiDAR と Arduino のポートを取り違えないよう、必要なら USB ケーブルを一本ずつ接続して識別します。
3. シリアル端末で `e` を送り、左右の開始カウントを記録します。車輪の出力軸を同じ向きに手で数回転させ、再度 `e` で読みます。増えたカウントを回転数で割ると、出力軸1回転あたりのカウント数（CPR）が出ます。測定後はシリアル端末を閉じます。左右とも前進でカウントが増えることを確認します。同じ値を左右輪に使うドライバーなので、左右で仕様が異なる場合は先にドライバー側を合わせます。

Pi の端末で `source ~/ros2_ws/install/setup.bash` を読み込み、パスと整数を実測値に置き換えて起動します。

```bash
ros2 launch articubot_one robot.launch.py \
  serial_port:=/dev/serial/by-id/ARDUINOの実際のID encoder_cpr:=実測した整数
```

[実機用 launch](../launch/robot.launch.py) は、[Xacro の Arduino 設定](../description/ros2_control.xacro) を選びます。Jazzy の Controller Manager は `/robot_description` を受信してからハードウェアを読み込み、spawner がサービスの準備を待ちます。実機の設定は [arduino_controllers.yaml](../config/arduino_controllers.yaml) で上書きし、実時間で **30 Hz**、前進・後退は最大 **0.15 m/s**、旋回は最大 **0.75 rad/s** です。 [Jazzy の Controller Manager](https://control.ros.org/jazzy/doc/ros2_control/controller_manager/doc/userdoc.html)

## 4. 車輪の状態を確認してから走行を有効にする

別の端末でワークスペースを読み込み、コントローラーとエンコーダーの状態を確認します。

```bash
ros2 control list_controllers
ros2 topic echo /joint_states sensor_msgs/msg/JointState --once
```

`joint_state_broadcaster` は `active`、走行用の `diff_drive_controller` は `inactive` で起動します。左右輪の値を確認できたら、車輪を浮かせたまま走行を有効にし、`teleop_twist_keyboard` を実行します。

```bash
ros2 control set_controller_state diff_drive_controller active
ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args \
  -p stamped:=true -p use_sim_time:=false -p speed:=0.10 -p turn:=0.5 \
  -r cmd_vel:=/diff_drive_controller/cmd_vel
```

短く前進・後退・旋回させ、向きと停止を確認します。キーボードでは `k` で停止します。試験後は停止を確認して `ros2 control set_controller_state diff_drive_controller inactive` で走行を無効にします。指令が途切れるとコントローラーが減速します。USB が切れた場合の停止は Arduino 側の停止処理にも依存するので、床で試す前に車輪を浮かせた状態で確認します。

RViz は [走行設定](../config/drive_robot.rviz) を使い、実機時刻で開きます。カメラと LiDAR を同時に使う場合は、[ステップ 11](11-robot-assembly.md) の手順を使い、**両方のセンサー launch に `publish_description:=false`** を指定します。実機の `robot_state_publisher` は `robot.launch.py` が起動済みです。

## 5. エンコーダー、距離、旋回の順に校正する

| 確認 | 実施方法 | 調整する値 |
| --- | --- | --- |
| エンコーダー | 車輪に印を付け、物理的に 1 回転したときに `/joint_states` の角度が約 6.28 rad 変わるか確認。 | `encoder_cpr` |
| 直進距離 | 平らな床で実際に 1 m 進み、その間の `/odom` の距離を比較。 | `wheel_radius`。半径を大きくすると、同じ回転から計算する距離が長くなる。 |
| その場旋回 | 床に基準線を引き、実際に 1 回転したときの `/odom` の角度変化を比較。 | `wheel_separation`。間隔を大きくすると、同じ左右差から計算する旋回角が小さくなる。 |

半径と間隔は実測値から始め、[実機用 YAML](../config/arduino_controllers.yaml) を一項目ずつ調整します。複数回の結果を比べると、設定のずれと滑りによるばらつきを見分けやすくなります。実機と Gazebo を同じ ROS ドメインで同時に起動すると、同名のトピックが混ざるため、試験は切り替えて行います。

## 終わりの確認

低速で車輪が指定方向に回り、停止でき、回転の情報が `/joint_states` に戻れば完了です。

うまくいかない場合は、ポートを見失ったときは Arduino と LiDAR を取り違えていないか、USB の接続先を確認します。
