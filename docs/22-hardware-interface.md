# ステップ22　C++ で車輪のハードウェアインターフェースを作る

C++ で書いた部品を ros2_control に読み込ませ、キーボードで入力した前進・旋回が、左右の車輪速度と車輪の回転角に変わるところを確認します。この実習は ROS 2 Jazzy の開発PCで完結し、Arduino や Gazebo は不要です。

## 始める前に

Ubuntu 24.04 または WSL の Ubuntu に ROS 2 Jazzy とこのリポジトリを用意します。C++ の関数と変数が分かれば読み進められます。RViz の表示を試す場合は、デスクトップまたは WSLg が使える端末を開きます。

## 何をしているか

自転車の速度計を思い浮かべてください。車輪の回転を測れば、どのくらい進んだか見積もれます。逆に、ロボットを何 m/s で進めたいかが決まれば、車輪をどの速さで回すか計算できます。

差動駆動コントローラは、前進と旋回の指令を左右の車輪速度に変えます。**ハードウェアインターフェース**は、コントローラと車輪のあいだで数値を受け渡す部品です。取り外して交換できるコードなので、プラグインと呼びます。この実習のプラグインでは、車輪が指示どおりに回ると仮定します。

| インターフェース | 左右の車輪それぞれで扱う値 |
| --- | --- |
| 指令（command） | 回してほしい速さ `velocity`（rad/s） |
| 状態（state） | 回った角度 `position`（rad）と回転の速さ `velocity`（rad/s） |

## 1. WSL A でビルドし、仮想車輪を起動する

WSL A（プラグイン用）で不足しているパッケージを用意します。

```bash
sudo apt install build-essential ros-dev-tools ros-jazzy-ros2-control \
  ros-jazzy-ros2-controllers ros-jazzy-robot-state-publisher ros-jazzy-xacro \
  ros-jazzy-teleop-twist-keyboard ros-jazzy-rviz2
```

以下は **WSL A（プラグイン）、B（操作）、C（確認）** の各端末で最初に実行します。ドメイン22は、この実習のノード同士で通信するための番号です。

```bash
cd ~/project/workspaces/articubot_one
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=22
```

WSL A でビルドして起動します。同じドメインにすでに `/controller_manager` がある場合は、まずその起動端末を確認します。

```bash
colcon build --packages-select articubot_one --symlink-install &&
  source install/setup.bash &&
  ros2 launch articubot_one virtual_wheels.launch.py
```

`Loaded hardware 'VirtualWheels'` と `Configured and activated diff_drive_controller` が出れば、プラグインが読み込まれ、車輪に指示できる状態です。WSL A を開いたまま次に進みます。Gazebo の時計を使わず、PC の時刻で動きます。

## 2. WSL B・C で指令と状態のつながりを見る

WSL C で次を実行します。

```bash
source install/setup.bash
ros2 control list_hardware_components
ros2 control list_hardware_interfaces
ros2 control list_controllers
```

**次へ進む目印**は `VirtualWheels` と2つのコントローラが `active`、左右の `velocity` 指令が `claimed` と表示されることです。`claimed` はコントローラがその車輪に指示を出せるよう確保した状態です。

WSL B でキーボードを起動します。

```bash
source install/setup.bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args \
  -p stamped:=true -p frame_id:=base_link -p speed:=0.10 -p turn:=0.50 \
  -r cmd_vel:=/diff_drive_controller/cmd_vel
```

WSL C で `ros2 topic echo /joint_states` を開き、WSL B で `i` を押して直進、`j` で左旋回、`k` で停止します。キーが一度しか送られない場合は動きが短くなるので、値を見たいときは押し続けます。WSL C の表示を Ctrl+C で閉じ、`ros2 topic echo --once /odom` を実行すると、推定した位置も確認できます。

| 操作 | 確認すること |
| --- | --- |
| 前進 | 左右の回転速度がどちらも正になる。タイヤ半径 0.05 m、前進 0.10 m/s なら両輪とも約 2 rad/s |
| 左旋回 | 左輪が負、右輪が正になる |
| 停止 | 左右の速度がゼロに戻り、最後の回転角が残る |

RViz で見る場合は、WSL C で `rviz2 -d "$(ros2 pkg prefix --share articubot_one)/config/view_robot.rviz"` を実行し、**Fixed Frame** を `odom` にすると、推定位置に合わせてモデルが移動します。

## 3. C++ と設定を読む

| ファイル | 役割 |
| --- | --- |
| [virtual_wheels.cpp](../hardware/virtual_wheels.cpp) | C++ の実装。車輪への指令を受け取り、状態を計算する |
| [virtual_wheels_plugin.xml](../hardware/virtual_wheels_plugin.xml) | プラグイン名、C++ クラス、共有ライブラリ名を対応づける |
| [ros2_control.xacro](../description/ros2_control.xacro) | モードごとにプラグインを選び、左右の車輪の指令・状態を宣言する |
| [CMakeLists.txt](../CMakeLists.txt) | C++ を共有ライブラリにビルドし、プラグインを登録する |
| [virtual_wheels.launch.py](../launch/virtual_wheels.launch.py) | ロボット記述、コントローラ管理、車輪のコントローラを立ち上げる |

### 起動と停止の段階

1. `on_init` で Xacro から渡された関節を確認します。左右の関節に速度指令と、角度・速度の状態があることを確かめます。
2. `on_configure` で仮想車輪の角度と速度を初期化します。シリアル機器なら、ここが通信を開く段階です。
3. `on_activate` で速度をゼロから始め、指令を受け付けます。
4. 動作中はコントローラ管理が **read → コントローラの計算 → write** を繰り返します。`write` が次の車輪速度を受け取り、次回の `read` が「角度 ＋ 速度 × 経過秒」で回転角を更新します。
5. `on_deactivate` で速度をゼロに戻します。実機で通信を閉じる処理は `on_cleanup` に置けます。

動画の旧 API では C++ 側から指令と状態のインターフェースを渡しています。この実習で使う Jazzy の版では、Xacro に宣言すると ros2_control がインターフェースを作り、C++ 側は `get_command` と `set_state` で値にアクセスできます。 [Jazzy のハードウェアコンポーネント作成ガイド](https://control.ros.org/jazzy/doc/ros2_control/hardware_interface/doc/writing_new_hardware_component.html)

## 4. 実機の Arduino に対応させるには

このリポジトリには、既存の `diffdrive_arduino` を実機用として接続する設定があります。実機に移す場合は、仮想車輪を終了し、実測した出力軸1回転あたりのカウント数（CPR）と Arduino の USB ポートを確認します。Pi に既存ドライバーを導入し、車輪を浮かせて起動する手順は [ステップ14](14-arduino-ros2-control.md) にあります。

Arduino 側が **1回の制御で何カウント進めるか** を受け付ける場合、C++ との変換は次のとおりです。

- **送る**。角速度（rad/s）÷ 1カウントあたりの角度（`2π ÷ CPR`）÷ Arduino の制御回数（回/s）。
- **読む**。エンコーダーの累積カウント × 1カウントあたりの角度。速度は、前の測定から増えた角度 ÷ 経過秒。

たとえば CPR が3000、Arduino の制御が30回/s、車輪を毎秒1回転させる場合は、Arduino が1回計算するごとに100カウント進む指令に相当します。シリアルの切断やタイムアウト、カウントの折り返しを扱う処理は、実機ドライバーで機器の仕様に合わせます。

## 困ったときに確認する

| 症状 | 確認すること |
| --- | --- |
| プラグイン名が見つからない | ビルド後に `source install/setup.bash` を実行したか、XML と Xacro のプラグイン名が同じかを確認します。 |
| `No controllers are currently loaded` | WSL A の起動完了ログを待ち、全端末の `echo "$ROS_DOMAIN_ID"` が22か確認します。 |
| 速度が変わらない | キー入力が WSL B に届いているか、送り先が `/diff_drive_controller/cmd_vel` で時刻付きかを確認します。 |
| 実機の滑りが再現されない | このプラグインは指示どおりに回る車輪の計算モデルです。床との接触を調べる場合は Gazebo を使います。 |

## この環境で確認したこと

Jazzy でプラグインをビルドし、Controller Manager が読み込むことを確認しました。前進 0.10 m/s の指令では左右とも 2.00 rad/s、左旋回 0.50 rad/s の指令では左 −1.75 rad/s、右 +1.75 rad/s になりました。送信を止めると両輪の速度はゼロになりました。Gazebo と Arduino のモードも Xacro を展開し、各モードが対応するプラグインを選ぶことを確認しました。Arduino の実機通信・走行は未検証です。

## 動画のチャプター

| 開始 | 内容 |
| --- | --- |
| 0:00 / 1:05 | ハードウェアインターフェースと起動の段階 |
| 3:30 / 6:24 | 差動二輪デモの実行とコードの読み方 |
| 19:10 / 27:31 | Arduino との通信と車輪の設定 |
| 32:45 / 41:05 | 単位変換とプラグインの登録 |
| 46:35 | まとめ |
