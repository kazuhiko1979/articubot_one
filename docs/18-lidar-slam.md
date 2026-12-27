# ステップ18　ゲームパッドで走らせ、LiDARで地図を作る

Windows に接続した iBuffalo パッドを WSL で確認し、Gazebo のロボットを動かします。RViz では **SLAM の地図・LiDAR・前方カメラ**を同時に表示します。

ステップ18は **ROS ドメイン18** で実行します。各 WSL タブで同じ `ROS_DOMAIN_ID` を使うことで、以前の Gazebo や SLAM と分離できます。

## このステップで何をしているか

地図のない部屋を歩きながら、壁までの距離を測って方眼紙に描く場面を想像してください。壁を正しい場所に描くには、自分がどこにいて、どちらを向いているかが必要です。一方、描いた壁を目印にすれば、自分の位置も見直せます。このように、**地図を作りながら自分の位置と向きを求める**ことを SLAM と呼びます。

| どこで動くか | 役割 |
| --- | --- |
| **WSL A・Gazebo** | 仮想のロボットと部屋を動かし、車輪の動き、LiDAR、カメラなどのデータを出す |
| **WSL B・操作メニュー** | パッドの入力を、ロボットへの「前へ進む」「旋回する」といった速度指令に変える |
| **WSL C・SLAM Toolbox** | LiDAR の距離データと車輪から見積もった動きを使って、地図と位置を更新する |
| **WSL D・RViz** | できた地図にロボットと測距点を重ね、前方カメラも表示する |

ROS ドメインは、データをやり取りするグループの番号です。Gazebo 側が **18** でも RViz が既定の **0** で起動すると、ウィンドウは開きますが地図やロボットの情報が届きません。今回もこの状態が起き、RViz を **18** で開き直して確認しました。

## 1. Windows と WSL でゲームパッドを確認する

1. パッドを USB に挿します。Windows Terminal の PowerShell で `wsl -d Ubuntu-24.04` を実行し、このタブを **WSL A（Gazebo 用）**として残します。
2. 別の PowerShell タブで `usbipd list` を実行し、`0583:2060` の行を確認します。この環境の BUSID は `2-2` です。USB ポートを変えた場合は一覧の番号を使います。

| Windows の状態 | 操作 |
| --- | --- |
| `Attached` | WSL A に戻る |
| `Shared` | PowerShell で `usbipd attach --wsl --busid 2-2` |
| `Not shared` | 管理者 PowerShell で `usbipd bind --busid 2-2`、通常の PowerShell で `usbipd attach --wsl --busid 2-2` |

WSL A に戻って実行します。

```bash
cd ~/project/workspaces/articubot_one
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=18
ros2 run joy joy_enumerate_devices
```

**次へ進む目印**は `iBuffalo SNES Controller` が表示されることです。出ない場合は [ステップ17の USB 接続と権限設定](17-wsl-gamepad.md) を確認します。

## 2. WSL A で Gazebo を開く

初回の依存パッケージは `ros-jazzy-slam-toolbox`、`ros-jazzy-nav2-map-server`、`ros-jazzy-nav2-bringup` です。ステップ17の操作メニューがパッドを読んでいる場合は、その端末で Ctrl+C を押し、メニューに戻します。ステップ18では地面の高さを表す `base_footprint` を追加したモデルで起動します。

WSL A で `ros2 topic info /clock` を実行します。ドメイン18ですでに配信元がある場合は [再開手順](#起動済みの環境を再開する) に進みます。まだ起動していない場合は次を実行します。

```bash
colcon build --packages-select articubot_one --symlink-install &&
  source install/setup.bash &&
  export GZ_PARTITION=articubot_step18 &&
  share=$(ros2 pkg prefix --share articubot_one) &&
  ros2 launch articubot_one sim.launch.py drive_mode:=ros2_control joystick:=false \
    world:="$share/worlds/obstacles.world"
```

**次へ進む目印**は Gazebo のウィンドウにロボットと障害物が見え、WSL A のログに `Configured and activated diff_drive_controller` が出ることです。WSL A は開いたままにします。

## 3. WSL B でパッド操作を開始する

新しい Ubuntu タブを **WSL B（操作用）**として開きます。**以下は WSL C・D や地図保存用の端末でも最初に実行します。**

```bash
cd ~/project/workspaces/articubot_one
source /opt/ros/jazzy/setup.bash
source install/setup.bash
export ROS_DOMAIN_ID=18
```

```bash
ros2 control list_controllers
```

`diff_drive_controller` と `joint_state_broadcaster` の両方が `active` になったら、WSL B で操作メニューを起動します。

```bash
ros2 run articubot_one sim_teleop
```

1. メニューで **`g` → Enter** を押します。`Opened joystick` が表示されます。
2. **左肩の L を押しながら十字キーの ↑ を短く押す**と前進します。↑ を離して停止し、L も離します。十字キーだけを押した場合は停止したままです。
3. キーボードに切り替えるには、WSL B で **Ctrl+C → `k` → Enter**。前進は `i`、後退は `,`、旋回は `j`・`l`、停止は `k`。Ctrl+C → `g` → Enter でパッドに戻ります。

**次へ進む目印**は、Gazebo で前進と停止が見えることです。地図はこの停止位置から作り始めます。後で姿勢グラフを読み込む場合に備え、地図作成を始めた位置と向きを覚えておきます。

## 4. WSL C で SLAM を起動する

新しい **WSL C（SLAM 用）**で手順3の環境を読み込み、実行します。

LiDAR はレーザーで周囲の物までの距離を測り、ROS の `/scan` に送ります。SLAM Toolbox は、車輪が回った量を手がかりに前後のスキャンを重ね、同じ壁が同じ場所に来るように位置の見積もりを調整します。地図は **1マス5 cmの方眼紙**に相当し、障害物がある場所、通れると観測した場所、まだ分からない場所が区別されます。この設定で地図作成に使うセンサーは LiDAR です。カメラ映像は RViz での確認に使います。

```bash
share=$(ros2 pkg prefix --share articubot_one) &&
  ros2 launch slam_toolbox online_async_launch.py use_sim_time:=true \
    slam_params_file:="$share/config/slam_mapping.yaml"
```

**次へ進む目印**は、ログに `Activating` が出ることです。WSL C は開いたままにします。

## 5. WSL D で RViz を開き、地図を広げる

新しい **WSL D（RViz 用）**で手順3の環境を読み込みます。

```bash
share=$(ros2 pkg prefix --share articubot_one) &&
  ROS_DOMAIN_ID=18 rviz2 -d "$share/config/slam.rviz" --ros-args -p use_sim_time:=true
```

| RViz の表示 | 見えるもの |
| --- | --- |
| **Occupancy Map** | LiDARから作った格子地図 |
| **LiDAR** | 現在のスキャン。地図の上に重なる |
| **RGB Image** | ロボットの前方カメラ |

障害物の周囲をゆっくり走ります。**地図に観測済みの領域が広がったら成功です。** RViz は地図を基準に表示するよう、固定フレームを `map` にしています。

- **`base_link`** はロボット本体について動く座標です。`base_footprint` は平らな地面でその真下にあたります。
- **`odom`** は車輪の回転から移動量を積み上げるときの基準です。動きは滑らかに追えますが、車輪が滑ると走るほど位置にずれがたまります。
- **`map`** は地図の基準です。SLAM が壁の測定結果を使って、地図と `odom` のずれを調整します。RViz は `map → odom → base_link` をたどって、地図の上にロボットを置きます。

## 6. 地図を2形式で保存する

ロボットを停止し、SLAMを起動したまま別端末で実行します。別の場所を記録するときは保存名を変えます。

```bash
mkdir -p ~/articubot_maps
ros2 run nav2_map_server map_saver_cli -f "$HOME/articubot_maps/room" \
  --ros-args -p use_sim_time:=true -p save_map_timeout:=15.0
ros2 service call /slam_toolbox/serialize_map slam_toolbox/srv/SerializePoseGraph \
  "{filename: '$HOME/articubot_maps/room'}"
ls -lh ~/articubot_maps/room.*
```

- **`room.yaml` と `room.pgm`** は完成した方眼地図です。`.pgm` が画像、`.yaml` が画像の場所や1マスの大きさなどの設定です。AMCL や次のステップの Nav2 で使います。
- **`room.posegraph` と `room.data`** は、どこでどの方向を向いて測ったかと、そのときのスキャンを SLAM Toolbox が再利用するための記録です。

## 7. 保存した地図で自己位置を推定する

**自己位置推定**は、できあがった地図で「いま自分はどこにいて、どちらを向いているか」を求めることです。たとえば AMCL は、地図の上に位置と向きの候補をいくつも置き、実際の LiDAR の測定結果と合う候補を残して絞り込みます。最初に RViz でおおよその位置と向きを教えると、探す範囲を絞れます。

地図作成用の launch を Ctrl+C で終了し、Gazebo と RViz を残します。次の二つはどちらも `map → odom` を配信するため、一度に一方を起動します。

**SLAM Toolbox**　地図を作り始めた場所と向きにロボットを戻してから、次を起動します。

```bash
ros2 launch slam_toolbox localization_launch.py use_sim_time:=true
```

別端末から姿勢グラフを読み込みます。`match_type: 3` は指定位置付近での自己位置推定です。別の場所から始める場合は地図上のおおよその x・y（m）と向き theta（rad）を指定します。

```bash
ros2 service call /slam_toolbox/deserialize_map slam_toolbox/srv/DeserializePoseGraph \
  "{filename: '$HOME/articubot_maps/room', match_type: 3, initial_pose: {x: 0.0, y: 0.0, theta: 0.0}}"
```

**AMCL**　SLAM Toolbox を終了してから格子地図で起動します。Jazzy の localization launch が map_server と amcl のライフサイクルを有効化します。

```bash
ros2 launch nav2_bringup localization_launch.py map:="$HOME/articubot_maps/room.yaml" \
  use_sim_time:=true autostart:=true use_composition:=False
```

RViz の **2D Pose Estimate** でロボットの現在位置を押し、そのまま前方へドラッグして向きを指定します。ゆっくり動かし、スキャンと壁が重なることを確認します。`ros2 topic echo --once /amcl_pose` で推定姿勢を読めます。

## 8. 実機で使う場合

[実機の起動手順](14-arduino-ros2-control.md)で車輪のオドメトリを起動し、[LiDAR の手順](08-lidar.md)で RPLIDAR を起動します。ロボット記述は実機の bringup が配信するため、LiDAR launch には `publish_description:=false` を渡します。実機と開発PCの時計を合わせ、`/scan` と `odom → base_footprint` を確認します。上の SLAM・RViz・地図保存・AMCL コマンドはすべて `use_sim_time:=false` で実行します。

## 起動済みの環境を再開する

前回の環境が残っている場合は、環境を読み込んだ端末で確認します。

```bash
ros2 topic info /clock
ros2 lifecycle get /slam_toolbox
```

`/clock` の配信元が1つで SLAM が `active [3]` なら、Gazebo・SLAM・作成中の地図を維持し、手順5で RViz を開けます。今回の tmux 操作メニューには `tmux attach -t step18-pad` で接続できます。

## 画面に何も出ない場合

| 症状 | 確認すること |
| --- | --- |
| `Package not found` | コマンドを実行する端末で手順3の3行を実行し、`ros2 pkg prefix --share articubot_one` でインストール先を確認します。 |
| `TRANSITION_CONFIGURE` が失敗する | `ros2 lifecycle get /slam_toolbox` が `active [3]` なら、すでに動いている SLAM を使います。 |
| RViz が時刻リセットを繰り返す | `ros2 topic info /clock -v` で配信元を調べます。同じ ROS ドメインに Gazebo が複数あれば一つにし、RViz を `use_sim_time:=true` で開き直します。 |
| パッドが認識済みでも動かない | L＋↑ を試し、`ros2 topic echo /joy` の軸とボタンが変わるか、手順3のコントローラが両方 `active` か確認します。 |
| `No controllers are currently loaded!` | 起動直後は Gazebo のログで `Configured and activated diff_drive_controller` を待ちます。以前の Gazebo が残っている場合は同名の `/controller_manager` が重複します。`ros2 node list` と `ros2 topic info /clock` を確認し、追加で起動した Gazebo の端末で Ctrl+C を押してから、コントローラを再確認します。 |
| RViz は開くが RobotModel が出ない | WSL A（Gazebo）と WSL C（SLAM）を開いたままにし、WSL D が `ROS_DOMAIN_ID=18` か確認します。別の端末で `ros2 topic info /clock`、`ros2 lifecycle get /slam_toolbox`、`ros2 run tf2_ros tf2_echo map base_link` を順に実行します。時計の配信元がなければ手順2から復旧します。 |
| 地図が出ない | `ros2 lifecycle get /slam_toolbox` と `ros2 topic hz /scan` を確認します。`ros2 run tf2_ros tf2_echo odom base_footprint` で座標変換も確認できます。 |

前回の復旧では Gazebo と SLAM を残し、RViz だけを再起動しました。その後、約3,700件の `/clock` メッセージで巻き戻りはありませんでした。最初の巻き戻りの原因は特定できていません。

## 動画のチャプター

| 動画の開始時刻 | 内容 |
| --- | --- |
| 0:00 / 0:55 | 導入、自己位置推定と地図作成 |
| 3:26 | 座標系と地図トピック |
| 7:29 / 10:53 | 準備、非同期SLAM、地図の保存 |
| 15:19 | SLAM Toolboxで地図を再利用 |
| 17:27 | AMCLで自己位置を推定 |
| 22:49 / 24:50 | 実機での起動、まとめ |
