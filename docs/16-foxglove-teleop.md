# ステップ 16 Foxglove でロボットを表示・操作する

## 目標

Foxglove で前方カメラ、LiDAR、車体の位置を見ながら、画面の方向ボタンで Gazebo のロボットを操作します。方向ボタンを離した場合と、接続が切れた場合の停止も確認します。開発 PC と Gazebo だけで試せます。

## 始める前に

開発PCの ROS 2 Jazzy と Gazebo、Foxglove のアプリを用意します。接続用の Bridge はこのページで起動します。 仮想実験に必要なものが未導入なら、開発PCで `sudo apt install ros-jazzy-ros-gz ros-jazzy-gz-ros2-control ros-jazzy-ros2-controllers ros-jazzy-rviz2` を実行します。

## このステップで何をしているか

Foxglove は、ロボットから送られる映像や数値をまとめて見る画面です。Bridge は ROS と Foxglove の間で情報を渡す窓口です。速度グラフを描く Plot と、走行指令を送る Teleop は別のパネルです。

## 動画の時間

左列は YouTube の公開チャプター、右列は提供された文字起こしの開始時刻です。 [Articulated Robotics の元動画](https://www.youtube.com/watch?v=hkkG-Sgi9Sk)

| YouTube | 文字起こし | 内容 |
| --- | --- | --- |
| [00:00](https://www.youtube.com/watch?v=hkkG-Sgi9Sk&t=0s) | 00:00 | ブラウザーで操作する理由 |
| [02:05](https://www.youtube.com/watch?v=hkkG-Sgi9Sk&t=125s) | 02:07 | 自作のウェブ操作画面と映像配信 |
| [06:17](https://www.youtube.com/watch?v=hkkG-Sgi9Sk&t=377s) | 06:22 | Foxglove で表示と操作 |
| [10:17](https://www.youtube.com/watch?v=hkkG-Sgi9Sk&t=617s) | 10:18 | RViz で操作する例 |
| [12:00](https://www.youtube.com/watch?v=hkkG-Sgi9Sk&t=720s) | 12:01 | 時刻付きの速度指令 |
| [15:06](https://www.youtube.com/watch?v=hkkG-Sgi9Sk&t=906s) | 15:06 | シミュレーション時刻と launch |
| [16:43](https://www.youtube.com/watch?v=hkkG-Sgi9Sk&t=1003s) | 16:48 | Linux の入力方式と代替ツール |
| [17:35](https://www.youtube.com/watch?v=hkkG-Sgi9Sk&t=1055s) | 17:38 | スティックの遊びと再送設定 |
| [20:03](https://www.youtube.com/watch?v=hkkG-Sgi9Sk&t=1203s) | 20:08 | まとめ |

## 1. Gazebo と Foxglove を接続する

このステップでは、映像と ROS のデータを **Foxglove Bridge** から受け取ります。動画の自作 Node.js サーバー、映像サーバー、rosbridge はこの手順では不要です。 [Foxglove Bridge の設定](https://docs.foxglove.dev/docs/fleet/bridge)

開発 PC に必要なパッケージを追加し、このパッケージをビルドします。

```bash
sudo apt install ros-jazzy-foxglove-bridge ros-jazzy-twist-stamper
source /opt/ros/jazzy/setup.bash &&
  colcon build --packages-select articubot_one --symlink-install \
    --cmake-args -DPython3_EXECUTABLE=/usr/bin/python3 &&
  source install/setup.bash &&
  ros2 launch articubot_one sim.launch.py drive_mode:=ros2_control \
    world:="$(ros2 pkg prefix --share articubot_one)/worlds/obstacles.world"
```

別の端末でワークスペースを読み込み、[Foxglove 用 launch](../launch/foxglove.launch.py) を起動します。既定はこの PC からだけ接続できる閲覧モードです。

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
ros2 launch articubot_one foxglove.launch.py
```

[Foxglove アプリ](https://app.foxglove.dev/) の **Open connection** で **Foxglove WebSocket** を選び、`ws://127.0.0.1:8765` に接続します。**Image** で `/camera/image_raw`、**3D** で `/scan` と `/robot_description` を表示し、固定フレームを `odom` にします。**Raw Messages** では `/odom` や速度指令を確認できます。

## 2. 画面の方向ボタンで操作する

キーボードとゲームパッドの操作ノードを止めます。`ros2 control list_controllers` で `diff_drive_controller` が `active` になったことを確認し、Foxglove 用 launch を操作有効で起動し直します。

```bash
ros2 launch articubot_one foxglove.launch.py enable_teleop:=true
```

**Teleop** パネルを追加し、次のように設定します。速度は低速から試します。 [Foxglove の Teleop パネル](https://docs.foxglove.dev/docs/visualization/panels/teleop)

| パネルの設定 | 値 |
| --- | --- |
| Topic | `/web_teleop/cmd_vel` |
| Publish rate | 20 Hz |
| Stop on release | 有効 |
| Up / Down | `linear.x` を 0.10 / −0.10 m/s |
| Left / Right | `angular.z` を 0.50 / −0.50 rad/s |
| Stop | 0 |

Teleop パネルの `Twist` は、`twist_stamper` が受け取った時刻を付けて `/diff_drive_controller/cmd_vel` に `TwistStamped` として送ります。時刻は Gazebo の `/clock` に合わせます。この変換より前にブラウザーやネットワークで生じた遅れは、追加した時刻からは分かりません。 [Twist Stamper の仕様](https://index.ros.org/p/twist_stamper/)

ボタンを離すとパネルが速度ゼロを送ります。WebSocket が切れて次の指令が届かない場合は、差動二輪コントローラーが最後の指令から **0.5 秒**後に減速を始めます。別端末でワークスペースを読み込み、次を確認します。

```bash
ros2 topic echo /diff_drive_controller/cmd_vel geometry_msgs/msg/TwistStamped
ros2 topic echo /odom nav_msgs/msg/Odometry --field twist
```

## 3. スマートフォンや実機で使う場合

同じ PC で試せたら、信頼できる LAN に限定してスマートフォンから接続できます。ブリッジの IP と、スマートフォンのブラウザーが信頼する証明書・鍵を指定します。証明書の名前に一致するホスト名で `wss://ホスト名:8765` へ接続します。

```bash
ros2 launch articubot_one foxglove.launch.py \
  address:=192.168.1.20 certfile:=/path/to/cert.pem keyfile:=/path/to/key.pem
```

IP とパスは使用環境に置き換えます。まず閲覧を確認し、操作する場合にだけ `enable_teleop:=true` を追加します。TLS は通信を保護します。ブリッジは接続した人を認証しないため、操作を有効にしている間は信頼できる端末だけが接続できるネットワークで使います。この launch がクライアントからの配信を許可するのは `/web_teleop/cmd_vel` だけです。サービス呼び出しとパラメーター変更は無効です。 [Foxglove のライブ接続](https://docs.foxglove.dev/docs/visualization/connecting/live)

実機に切り替える場合は [ステップ 14](14-arduino-ros2-control.md) の実機起動・センサー手順を使い、Foxglove 用 launch に `use_sim_time:=false` を追加します。Pi と操作端末の時刻をそろえ、最初は車輪を浮かせて停止を確認します。RViz を使う場合は、既存の走行表示とステップ 12 のキーボード操作を使えます。

## 4. ゲームパッドの起動をまとめる

ゲームパッドで操作するときは、Gazebo 側からステップ 15 の launch を呼べます。Foxglove を同時に開く場合は閲覧モードにします。

```bash
ros2 launch articubot_one sim.launch.py drive_mode:=ros2_control joystick:=true
```

[joystick.yaml](../config/joystick.yaml) の `deadzone: 0.05` は、スティックが中央からわずかにずれたときの入力を無視する設定です。`autorepeat_rate: 20.0` は同じ入力を毎秒 20 回送り、スティックを固定している間も走行指令を更新します。SDL 標準マッピングに合わない機器は、[ステップ 15 の個別マッピング](15-gamepad-teleop.md#2-ボタンとスティックを速度指令に変える)を使います。

## 確認結果

開発 PC で Foxglove と同じ WebSocket プロトコルを使い、カメラと LiDAR の受信、速度指令の変換、Gazebo の前進、接続を切った後の停止を確認しました。テスト用証明書でローカルの WSS 接続も確認しました。スマートフォンの画面操作と実機の走行は未確認です。

## 終わりの確認

映像・スキャンが見え、操作を有効にした場合はボタンを押したときの速度指令と停止を確認できれば完了です。

うまくいかない場合は、接続できるのに走らない場合は、操作有効で Bridge を起動したかと、Teleop の送り先を確認します。
