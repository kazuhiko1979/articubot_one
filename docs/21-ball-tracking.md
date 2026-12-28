# ステップ21　カメラでテニスボールを見つけて追いかける

Gazebo の黄色いボールを OpenCV で検出し、RViz で赤い輪と推定位置を確認します。検出できたら追従を有効にして、ロボットがボールに向き直り、近づいて止まるところを試します。

## 始める前に

ROS 2 Jazzy を入れた Ubuntu 24.04 または WSL と、このリポジトリを用意します。仮想実験では実物のボールやカメラは不要です。手動で割り込む操作にはキーボードを使えます。

## 何をしているか

遠くのボールは写真の中で小さく、近くのボールは大きく見えます。この実習では、色と形でボールを見つけ、**画面の中の位置で向きを決め、見かけの大きさで距離を見積もり**ます。カメラで見た結果を使って動きを直すやり方を、ビジュアルサーボと呼びます。

| データ | 何を表すか |
| --- | --- |
| `/ball_tracker/mask` | 黄色の条件を満たす画素を白くした画像 |
| `/ball_tracker/image` | カメラ画像に、ボール候補の赤い輪を重ねたもの |
| `/ball_tracker/position` | カメラを基準にした推定位置。x が右、y が下、z が前方。単位は m |
| `/cmd_vel_tracker` | 追従を有効にしたときだけ送る速度指令 |

OpenCV で画像を HSV に変換します。H は色合い、S は色の鮮やかさ、V は明るさです。黄色の条件を満たす範囲から、丸に近い輪郭を探します。カメラが奥行きを直接測るわけではなく、`奥行き ≈ 焦点距離（画素）× 実物の直径（m）÷ 写真の直径（画素）` で見積もります。たとえば同じボールが画面上で半分の大きさに見えれば、約2倍遠いと考えられます。 [OpenCV の HSV の説明](https://docs.opencv.org/4.8.0/df/d9d/tutorial_py_colorspaces.html)・[カメラモデル](https://docs.opencv.org/4.13.0/d4/d94/tutorial_camera_calibration.html)

## 1. WSL A で Gazebo を起動する

不足している場合は開発PCに追加します。

```bash
sudo apt install python3-opencv ros-jazzy-cv-bridge ros-jazzy-ros-gz \
  ros-jazzy-gz-ros2-control ros-jazzy-ros2-controllers ros-jazzy-twist-mux \
  ros-jazzy-rviz2 ros-jazzy-teleop-twist-keyboard
```

以下は **WSL A（Gazebo）、B（追跡）、C（RViz）、D（確認や手動操作）** のそれぞれで最初に実行します。ドメイン21は、前の実習とデータが混ざらないようにするための番号です。

```bash
cd ~/project/workspaces/articubot_one
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=21
```

WSL A でビルドして起動します。黄色いボールの直径は約6.6 cmで、ロボットの前方・少し左に置いてあります。

```bash
colcon build --packages-select articubot_one --symlink-install &&
  source install/setup.bash &&
  export GZ_PARTITION=articubot_step21 &&
  share=$(ros2 pkg prefix --share articubot_one) &&
  ros2 launch articubot_one sim.launch.py drive_mode:=ros2_control joystick:=false \
    world:="$share/worlds/ball_tracking.world"
```

ログに `Configured and activated diff_drive_controller` が出たら、Gazebo を起動したまま次へ進みます。

## 2. WSL B・C で検出だけを確認する

WSL B で検出を起動します。

```bash
source install/setup.bash
ros2 launch articubot_one ball_tracker.launch.py
```

WSL C で RViz を開きます。

```bash
source install/setup.bash
share=$(ros2 pkg prefix --share articubot_one) &&
  ROS_DOMAIN_ID=21 rviz2 -d "$share/config/ball_tracking.rviz" --ros-args -p use_sim_time:=true
```

**Ball Detection** の映像で黄色いボールの周りに赤い輪がつき、3D ビューで **Estimated Ball** が見えれば検出できています。WSL D で `ros2 topic echo --once /ball_tracker/position` を実行すると、開始時は z が約1.3 mになります。色で反応する箇所を詳しく見るには、RViz の Image 表示に `/ball_tracker/mask` を選びます。

## 3. WSL B で追従を有効にする

WSL B の検出を Ctrl+C で終了し、同じ端末で次を実行します。

```bash
ros2 launch articubot_one ball_tracker.launch.py follow:=true
```

1. ロボットがボールの方へ向き直ります。大きく横にずれている場合は、その場で向きを合わせます。
2. ボールが正面に近づくと、ゆっくり前進します。カメラから約0.45 mのところを目安に減速し、その手前で止まります。
3. Gazebo でボールを視野の外へ移動すると、追従の指令がゼロになります。新しいスキャンが来ない場合や、LiDAR がごく近くの物体や進行方向の障害物を捉えた場合も、追従を止めます。

WSL D で次を実行すると、追従より優先される手動入力を試せます。メニューで `k` → Enter、`j`・`l` で旋回します。手動入力をやめると、追従できる条件がそろっていれば再開します。追従を終了するには WSL B で Ctrl+C を押します。LiDAR による停止判定は自動追従に適用されるため、手動操作中は画面を見ながら進めます。

```bash
source install/setup.bash
ros2 run articubot_one sim_teleop cmd_vel_topic:=/cmd_vel_manual
```

Nav2 とボール追従は、別々の実習として異なる ROS ドメインで起動します。同じ車輪の送り先を使うため、ドメイン21で Nav2 や、車輪に直接送る以前の手動操作を起動したままにすると、複数のノードが車輪の速度を指示します。

## 4. 色を調整し、実機カメラで検出を試す

照明が変わると、同じボールでも違う色に写ります。実機はモーターを停止したまま、Pi のカメラを起動し、撮影位置で検出だけを確認します。ROS 環境を読み込んだ Pi で `ros2 launch articubot_one camera.launch.py` を実行し、開発PCの ROS ドメインも Pi と同じにします。Pi のカメラ準備と接続条件は [ステップ09の実機カメラ](09-rgb-camera.md#4-raspberry-pi-で実機カメラを使う) にあります。

開発PCで使う色の範囲は、シミュレーションの設定をコピーして調整できます。次はビルド済みのワークスペース直下で実行します。

```bash
cp -n config/ball_tracker.yaml ~/ball_tracker_real.yaml
ros2 launch articubot_one ball_tracker.launch.py use_sim_time:=false follow:=false \
  config_file:="$HOME/ball_tracker_real.yaml"
```

- `hsv_low` と `hsv_high` の各値は H・S・V の順です。H の値は0〜179、S と V は0〜255です。マスクでボールだけが白くなるよう変更し、起動し直して確認します。
- `/camera/image_raw` と `/camera/camera_info` の両方を使います。カメラ情報の解像度が違う、または焦点距離が未設定だと赤い輪は出ても距離が出ません。別の名前で配信するカメラには `image_topic:=...` と `camera_info_topic:=...` を指定します。
- 画像をネットワークで送る場合は、圧縮画像を開発PCで展開してから追跡ノードへ渡せます。 [ステップ09の画像圧縮](09-rgb-camera.md#3-画像を圧縮して送る)

照明、レンズの歪み、同じ色の物によって検出や距離に誤差が出ます。この実習で自動走行を確認する範囲は Gazebo です。

## 確認の目印

| 症状 | 確認すること |
| --- | --- |
| 映像はあるが赤い輪が出ない | ボールが画像の上3分の1より下にあるかを確認し、マスクでどこが白くなっているか見ます。 |
| 赤い輪は出るが前進しない | WSL B の `follow:=true`、距離データ、`/scan`、駆動コントローラの状態を確認します。到着距離より近い場合は前進を止めます。 |
| 画面やトピックが空 | `echo "$ROS_DOMAIN_ID"` が全端末で21か、Gazebo が起動したままか確認します。 |

## この環境で確認したこと

Gazebo でボールの奥行きを約1.30 mと推定し、ロボットが前進して約0.48 mで前進指令がゼロになることを確認しました。別の入力試験では、ボールが右にあると右へ曲がり、障害物、ボールの消失、画像の途絶でゼロ指令になることを確認しました。実機のカメラと走行は未検証です。

## 動画のチャプター

| 開始 | 内容 |
| --- | --- |
| 0:00 / 1:00 / 2:00 | 導入と準備、仮想のボールを置く |
| 4:06 / 10:11 | 色で検出し、見かけの直径から距離を推定する |
| 12:36 / 14:35 | 追従と起動のまとめ |
| 19:10 / 25:10 / 26:26 | 実機カメラの調整、試験、まとめ |
