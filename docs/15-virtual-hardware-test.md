# 補足 機材なしでゲームパッドと Arduino の操作経路を試す

## 何を確かめられるか

開発 PC だけで試せます。ゲームパッドを動かしたときに届く `/joy` を端末から送ります。走行先は、車体の動きを見たいときは **Gazebo**、実機用ドライバーの処理を試したいときは **擬似 Arduino** を選びます。

| 選ぶ方法 | 確認できること |
| --- | --- |
| 擬似ゲームパッド ＋ Gazebo | 許可ボタン、速度変換、前進・旋回・停止、Gazebo 上の車体と RViz の表示。 |
| 擬似ゲームパッド ＋ 擬似 Arduino | 実機用 launch、速度のシリアル送信、エンコーダーの読み取り、オドメトリ、停止指令。 |

ゲームパッドの USB・Bluetooth 接続、実機の配線・車輪の滑り・通信障害時の電源側の挙動には、実際の機材での試験が必要です。

## 始める前に

開発PCの ROS 2 Jazzy と Gazebo を使います。USB パッドや Arduino を持っていなくても試せます。

## このステップで何をしているか

テスト用のメッセージをパッドの代わりに送り、疑似端末を Arduino の代わりにします。機器が返す数字をまねることで、ソフトのどこまで指令が届くか調べられます。

## 共通の準備

開発PCの各端末で共通の ROS 設定を使います。初回にワークスペース直下で、以下の準備をします。

```bash
sudo apt install ros-jazzy-ros-gz ros-jazzy-gz-ros2-control ros-jazzy-ros2-controllers \
  ros-jazzy-joy ros-jazzy-teleop-twist-joy
source /opt/ros/jazzy/setup.bash
colcon build --packages-select articubot_one --symlink-install
```

以降は、同じワークスペースに移動した各端末で次を実行します。

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
export ROS_DOMAIN_ID=73 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
```

## 1. Gazebo で走らせる

端末 1 で Gazebo、端末 2 でゲームパッド用 launch を起動します。2 行目は別の端末で実行します。

```bash
# 端末 1
ros2 launch articubot_one sim.launch.py drive_mode:=ros2_control
# 端末 2
ros2 launch articubot_one joystick.launch.py
```

ゲームパッドが接続されていなくても、`teleop_node` は別の端末から送る `/joy` を処理します。[3. 擬似ゲームパッド入力を送る](#3-擬似ゲームパッド入力を送る)へ進みます。

## 2. Arduino を擬似シリアル端末で再現する

Gazebo と前の操作用 launch を終了します。擬似シリアルを使う試験では、**開発 PC** に `diffdrive_arduino` が必要です。ワークスペース直下で `ros2 pkg prefix diffdrive_arduino` を実行します。見つからない場合は、ドライバーがまだソースにないことを確認し、次の準備をします。

```bash
sudo apt install libserial-dev ros-jazzy-ros2-control ros-jazzy-ros2-controllers
mkdir -p src
git clone --branch humble https://github.com/joshnewans/diffdrive_arduino.git src/diffdrive_arduino
git -C src/diffdrive_arduino checkout --detach e5eddd2982f4eda21a88835f98bb2ea59e59ab6a
source /opt/ros/jazzy/setup.bash
colcon build --packages-select articubot_one diffdrive_arduino --symlink-install \
  --cmake-args -DPython3_EXECUTABLE=/usr/bin/python3
source install/setup.bash
```

ソースがすでにあれば clone は省き、作業中の変更とコミットを確認してからビルドします。

擬似端末を作る前に、ロボット用 launch を実行する端末でパッケージを確認します。

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
ros2 pkg prefix diffdrive_arduino
```

パスが表示されれば起動に進めます。`package 'diffdrive_arduino' not found` が出る場合は、ドライバーをビルドしたワークスペースの `install/setup.bash` を読み込んでから、このパッケージの `install/local_setup.bash` を読み込み直します。擬似 Arduino が `serial_port: /dev/pts/N` を表示していても、Arduino 用ドライバーは別途必要です。

端末 1 で次を実行すると、Linux が作った一時的なシリアル端末 `/dev/pts/N` を表示します。この端末を開いたままにします。擬似 Arduino は `m 左 右` で速度指令を受け取り、`e` にエンコーダーの値を返します。

```bash
/usr/bin/python3 -u - <<'PY'
import os
import pty
import tty

master, slave = pty.openpty()
tty.setraw(slave)
print("serial_port:", os.ttyname(slave))

target = (0, 0)
counts = [0, 0]
pending = b""
while True:
    pending += os.read(master, 1024)
    while b"\r" in pending:
        line, pending = pending.split(b"\r", 1)
        fields = line.split()
        if fields == [b"e"]:
            counts = [position + step for position, step in zip(counts, target)]
            reply = f"{counts[0]} {counts[1]}\r\n"
        elif len(fields) == 3 and fields[0] == b"m":
            next_target = (int(fields[1]), int(fields[2]))
            if next_target != target:
                print("m", *next_target)
            target = next_target
            reply = "OK\r\n"
        else:
            reply = "OK\r\n"
        os.write(master, reply.encode("ascii"))
PY
```

端末 2 で、`/dev/pts/N` を端末 1 が表示した値に置き換えて起動します。`3000` はこの試験用の仮のカウント数です。

```bash
ros2 launch articubot_one robot.launch.py serial_port:=/dev/pts/N encoder_cpr:=3000
```

端末 3 で、車輪状態の配信が `active`、走行コントローラーが `inactive` であることを確かめます。走行を有効にしてから、ゲームパッド用 launch を実機時刻で起動します。

```bash
ros2 control list_controllers
ros2 control set_controller_state diff_drive_controller active
ros2 launch articubot_one joystick.launch.py use_sim_time:=false
```

## 3. 擬似ゲームパッド入力を送る

空いている端末で、次のコマンドを**一つずつ**実行します。`axes: [0.0, 1.0]` は左スティックを前へ倒した状態です。`buttons` は 0 番から並び、次の例では通常速度の **9 番**だけを押しています。

```bash
# 通常ボタンを押しながら前進。
ros2 topic pub --rate 20 --times 40 /joy sensor_msgs/msg/Joy \
  '{axes: [0.0, 1.0], buttons: [0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0]}'

# スティックを倒したまま許可ボタンを離す。
ros2 topic pub --once /joy sensor_msgs/msg/Joy \
  '{axes: [0.0, 1.0], buttons: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]}'

# 通常ボタンを押して左へその場旋回。
ros2 topic pub --rate 20 --times 40 /joy sensor_msgs/msg/Joy \
  '{axes: [1.0, 0.0], buttons: [0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0]}'
```

許可ボタンを離したときのゼロ指令を見たい場合は、動作中に別の端末から 2 つ目のコマンドを送れるように、前進の `--times 40` を `--times 200` に伸ばし、前進の送信を止めてから送ります。入力途絶を試す場合は、前進の送信だけを Ctrl+C で止め、ゼロの入力を送らずに待ちます。

## 合格の目安

- `ros2 topic echo /diff_drive_controller/cmd_vel` で、前進時に `linear.x` が 0.10、左旋回時に `angular.z` が 0.50。スティックを倒しても、許可ボタンを押していなければ非ゼロの速度指令は出ない。
- Gazebo では前進・その場旋回を目視でき、入力が途絶えると減速して止まる。
- 擬似 Arduino では前進で左右が正の `m`、左旋回で左が負・右が正の `m` が表示される。停止後は **`m 0 0`** に戻る。`/joint_states` の角度と `/odom` の位置・向きも変化する。

擬似シリアル試験を終えるときは、先にゲームパッド用 launch とロボット用 launch を終了し、最後に擬似 Arduino を終了します。

開発環境の ROS 2 Jazzy で、このページの擬似 Arduino を起動し、擬似ゲームパッドの前進・旋回指令が `m` に変換され、`/joint_states` と `/odom` に反映されることを確認しました。ボタンを離す入力と、入力そのものが途絶える場合の両方で停止指令が出ました。

### 擬似 Arduino のログ例

`encoder_cpr:=3000` で試したときは、次の指令が表示されました。`m` の後ろは左輪・右輪それぞれの **Arduino の制御 1 周期あたりの目標カウント数**です。

| 表示 | 意味 |
| --- | --- |
| `m 5 5` から `m 31 31` | 両輪に同じ正の指令が出て、加速しながら前進する。 |
| `m -3 3` から `m -27 27` | 左輪は後退、右輪は前進の指令を受け、左にその場旋回する。 |
| `m 0 0` | 減速後、左右とも目標値がゼロになった。 |

停止後に擬似 Arduino の端末へ新しい行が出なくなるのは通常の動作です。このスクリプトは値が変わったときだけ表示します。擬似 Arduino を Ctrl+C で終了すると `KeyboardInterrupt` が表示され、シリアル接続も閉じます。

## 終わりの確認

Gazebo の速度と、疑似 Arduino が受け取った指令をそれぞれ確認できれば完了です。

うまくいかない場合は、前の実験を終了してから次を始め、同じ速度指令を送るノードが重なっていないか確認します。
