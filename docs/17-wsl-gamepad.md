# ステップ 17　WSL の USB ゲームパッドとキーボードを切り替える

Gazebo を起動したまま、同じ差動駆動コントローラの入力を切り替えます。今回の USB パッドは iBuffalo SNES Controller（0583:2060、2 軸・8 ボタン）です。SDL の標準マッピングでは十字キーがボタンになるため、操作メニューはこの機種を検出すると生の軸を読む joy_node と専用設定を選びます。

## 始める前に

Windows につないだ iBuffalo パッド、WSL の Ubuntu 24.04、ROS 2 Jazzy、usbipd-win を使います。

## このステップで何をしているか

Windows につないだ USB を WSL に渡すと、Linux の ROS からパッドを読み取れます。操作メニューでは、同じロボットに指令を送る役をパッドとキーボードで交代できます。

## 起動済みの環境で操作を再開する

Gazebo と前回の操作メニューが動いている場合は、WSL 端末で `tmux attach -t articubot-teleop` を実行します。`Opened joystick` が表示されていれば手順 5 へ、`g: gamepad   k: keyboard` のメニューが表示されていれば `g` → Enter で手順 5 へ進みます。Windows や WSL の再起動後は手順 1 から始めます。

今回の Gazebo は画面なしで起動しました。ロボットの画面を開くには、別の WSL 端末で次を実行します。起動中のシミュレーションに表示ウィンドウを接続できます。

```bash
source /opt/ros/jazzy/setup.bash
GZ_PARTITION=articubot_foxglove_desktop gz sim -g
```

## 1. Windows から WSL を起動する

USB ゲームパッドを挿し、Windows Terminal の PowerShell で次を実行します。開いた Ubuntu は後で Gazebo を起動する **WSL 端末 1** として、そのまま残します。

```powershell
wsl -d Ubuntu-24.04
```

## 2. 別の PowerShell で USB を WSL に接続する

新しい **PowerShell タブ**を開き、`usbipd list` で VID:PID が `0583:2060` の行を探します。この環境の BUSID は `2-2` でした。ポートを変えた場合は以下の番号を読み替えてください。

| STATE | 操作 |
| --- | --- |
| `Not shared` | 管理者 PowerShell で一度だけ `usbipd bind --busid 2-2` を実行し、次の行へ |
| `Shared` | 通常の PowerShell で `usbipd attach --wsl --busid 2-2` を実行 |
| `Attached` | WSL に接続済み。手順 3 へ |

## 3. WSL 端末 1 でゲームパッドを確認し、Gazebo を起動する

使うパッケージは `ros-jazzy-ros-gz`、`ros-jazzy-gz-ros2-control`、`ros-jazzy-ros2-controllers`、`ros-jazzy-joy`、`ros-jazzy-teleop-twist-joy`、`ros-jazzy-teleop-twist-keyboard`、`ros-jazzy-rviz2` です。未導入のものを `sudo apt install` で入れます。初回や更新後は、ワークスペース直下で `source /opt/ros/jazzy/setup.bash` を実行し、`colcon build --packages-select articubot_one --symlink-install` でビルドします。

```bash
cd ~/project/workspaces/articubot_one
source /opt/ros/jazzy/setup.bash
source install/setup.bash
ros2 run joy joy_enumerate_devices
```

一覧に **iBuffalo SNES Controller** が出たら、同じ端末で次を実行します。今回は障害物のあるワールドを画面なしで起動し、表示ウィンドウを別端末から接続しました。以下で同じ構成を再現できます。この端末を開いたまま、上の `gz sim -g` の手順で画面を開きます。

```bash
export GZ_PARTITION=articubot_foxglove_desktop
ros2 launch articubot_one sim.launch.py drive_mode:=ros2_control joystick:=false gui:=false \
  world:="$(ros2 pkg prefix --share articubot_one)/worlds/obstacles.world"
```

## 4. WSL 端末 2 で操作メニューを起動する

Windows Terminal で Ubuntu のタブをもうひとつ開き、次を実行します。

```bash
cd ~/project/workspaces/articubot_one
source /opt/ros/jazzy/setup.bash
source install/setup.bash
ros2 control list_controllers
```

`diff_drive_controller` と `joint_state_broadcaster` が両方 `active` になったら、操作メニューを起動します。

```bash
ros2 run articubot_one sim_teleop
```

`g` → Enter を押し、`Opened joystick` が表示されたらゲームパッドを操作できます。

### RViz で前方カメラと LiDAR を同時に見る

Gazebo と操作メニューを起動したまま、別の WSL 端末で次を実行します。画面なしで起動した Gazebo にも接続できます。

```bash
cd ~/project/workspaces/articubot_one
source /opt/ros/jazzy/setup.bash
source install/setup.bash
rviz2 -d "$(ros2 pkg prefix --share articubot_one)/config/drive_robot.rviz" --ros-args -p use_sim_time:=true
```

**RGB Image** パネルに前方映像（`/camera/image_raw`）、中央の 3D ビューに **LiDAR** の測距点（`/scan`）とロボットモデルが表示されます。固定フレームは `odom` です。手順 5 の L＋↑ で障害物に近づくと、映像内で障害物が大きくなり、3D ビューではロボットと測距点の距離が縮まります。

## 5. ゲームパッドで走らせる

実際に前進と停止を確認した操作は次のとおりです。

1. ゲームパッドの**左肩の L ボタン**を押し続けます。
2. L を押したまま**十字キーの ↑ を約 2 秒**押します。ロボットが前進します。
3. **↑ を離す**と停止します。そのあと L も離します。十字キーだけを押した場合は入力の読み取りまでで、ロボットは停止したままです。

| 操作 | ロボットの動き |
| --- | --- |
| L ＋ 十字キー ↑ / ↓ | 前進 / 後退（0.10 m/s） |
| L ＋ 十字キー ← / → | 左旋回 / 右旋回（0.50 rad/s） |
| R ＋ 十字キー | 同じ方向に高速操作（0.15 m/s、0.75 rad/s） |
| L・R を両方離す | 停止 |

## 6. キーボード teleop に切り替える・終了する

1. 肩ボタンを離し、**WSL 端末 2** で Ctrl+C を押します。操作メニューに戻ったら `k` → Enter。
2. 同じ端末で `i` が前進、`,` が後退、`j`・`l` が左・右旋回、`k` が停止です。操作キーは Enter 不要です。
3. ゲームパッドに戻すには Ctrl+C → メニューで `g` → Enter。Gazebo は起動したまま切り替えられます。
4. 終了するときは停止後、Ctrl+C → メニューで `q` → Enter。Gazebo も終了する場合は **WSL 端末 1** で Ctrl+C を押します。

## 確認する

- `ros2 run joy joy_enumerate_devices` で iBuffalo、`ros2 topic echo /joy` で十字キーと肩ボタンの変化を確認します。
- Foxglove の Plot で速度指令は `/diff_drive_controller/cmd_vel.twist.linear.x`、Gazebo の応答は `/odom.twist.twist.linear.x` を選びます。旋回はそれぞれ末尾を `angular.z` に変更します。

この環境では WSL の event0 と ROS の /joy（2 軸・8 ボタン）で実機を認識しました。操作端末からキーボードに切り替え、0.10 m/s の指令、Gazebo のオドメトリの最大約 0.107 m/s、停止後のほぼ 0 m/s を確認し、ゲームパッドに戻しました。

## 最初に「パッドが反応しない」と見えた理由

申告時点で Windows は `Attached`、WSL は `Opened joystick` まで進んでいました。最初に押したボタンの組み合わせは記録されていませんが、その後の確認で次の二つを切り分けました。

- **操作**　十字キーの ↑ だけでも `/joy` の `axes[1]` は 1.0 になります。通常速度で走行するには左肩の L（`buttons[4]`）も押す必要があります。L＋↑ で速度指令が 0.10 m/s になり、`/odom` でも前進を確認しました。↑ を離すと両方とも停止を示しました。
- **表示**　Gazebo は `gui:=false` で起動していたため、走行しても Gazebo の画面には現れませんでした。冒頭の `gz sim -g` コマンドで同じシミュレーションに表示ウィンドウを接続した後、画面でも動きを確認できました。

## USB は接続済みなのに ROS の一覧に出ない場合

この WSL には、対象機種を plugdev グループで読み取るルールを設定済みです。別の WSL に同じ設定を用意するときはワークスペース直下で以下を実行し、USB を再接続して手順 2 に戻ります。

```bash
sudo install -m 0644 config/udev/99-articubot-gamepad.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules
```

[Microsoft の WSL USB 接続手順](https://learn.microsoft.com/ja-jp/windows/wsl/connect-usb)

## 終わりの確認

L＋↑で Gazebo のロボットが前進し、離すと停止し、Ctrl+C からキーボードへ切り替えられれば完了です。

うまくいかない場合は、windows の一覧が `Shared` なら WSL へ接続し直します。接続済みなら L と十字キーを同時に押します。
