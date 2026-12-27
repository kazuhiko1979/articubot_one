# ステップ 11 実機を組み立て、電源と走行を確かめる

## 目標

机の上でカメラ、LiDAR、モーターを同時に動かし、電源と通信が安定していることを確かめます。そのあと車体に固定し、床の上で前進・後退・旋回・停止を低速で試します。

## 始める前に

組み立て前の車体、Pi、電源、カメラ、LiDAR、モーターを用意します。実機で使う部品の資料と、車輪を浮かせて固定できる台を用意します。

## このステップで何をしているか

車体に載せる前に部品を一つずつ確認しておくと、組み立て後に映像が消えたり車輪が回らなかったりしたとき、どこを調べるべきか絞れます。

## 動画の時間

左列は YouTube の公開チャプター、右列は提供された文字起こしの開始時刻です。 [Articulated Robotics の元動画](https://www.youtube.com/watch?v=RjhBRn6lDSM)

| YouTube | 文字起こし | 内容 |
| --- | --- | --- |
| [00:00](https://www.youtube.com/watch?v=RjhBRn6lDSM&t=0s) | 00:00 | 導入 |
| [00:24](https://www.youtube.com/watch?v=RjhBRn6lDSM&t=24s) | 00:24 | Raspberry Pi の低電圧を調べる |
| [04:50](https://www.youtube.com/watch?v=RjhBRn6lDSM&t=290s) | 04:54 | カメラ・LiDAR・モーターの机上試験 |
| [05:54](https://www.youtube.com/watch?v=RjhBRn6lDSM&t=354s) | 06:01 | GUI なしでの起動とパッケージのビルド |
| [08:37](https://www.youtube.com/watch?v=RjhBRn6lDSM&t=517s) | 08:40 | 車体の設計と取り付け |
| [13:33](https://www.youtube.com/watch?v=RjhBRn6lDSM&t=813s) | 13:35 | 前進・後退・旋回を試す |
| [14:33](https://www.youtube.com/watch?v=RjhBRn6lDSM&t=873s) | 14:34 | 冷却、配線の取り回し、スイッチ |
| [15:20](https://www.youtube.com/watch?v=RjhBRn6lDSM&t=920s) | 15:20 | 次の `ros2_control` に向けて |

## 1. Pi に届く電圧を確かめる

電源の出力が十分でも、ケーブルやコネクターには小さな抵抗があるため、電流が流れると途中で電圧が下がります。電圧降下は **電流（A）× 抵抗（Ω）** で求められます。センサーやモーターを追加したときだけ問題が出るなら、各機器を動かしているときの電源と配線を確認します。 [ステップ 06 の電源回路](06-power-wiring.md) · [Raspberry Pi の電源警告](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#power-supply-warnings)

| 測定箇所 | 動画の値 | 読み取れること |
| --- | --- | --- |
| 降圧器の出力 | 4.88 V | 電源側の実測値 |
| Pi 向けの給電ケーブル手前 | 4.86 V | ケーブルに入る直前の値 |
| Pi の基板側 | 4.68 V | ケーブル手前との差は **0.18 V** |
| 給電ケーブル交換と降圧器調整のあと | 手前 約 5.10 V、基板側 5.07 V | この試験条件では手前との差が **約 0.03 V** になった |

動画は給電ケーブルと降圧器の設定を両方変えています。切り分けるときは、まず機種に合う電源とケーブルで Pi 単体を確認し、接続を一つずつ戻します。電源を外して配線を交換し、定格に合う短いケーブルと確実に接続できるコネクターを使います。動画で調整した **5.15 V はその機材での設定例**です。給電は Pi の機種に合った USB-C などの電源入力と、メーカーの電源仕様を基準にします。 [Raspberry Pi の電源仕様](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#power-supply)

Pi の SSH 端末で、利用できる場合は `vcgencmd` を使います。Ubuntu でコマンドが見つからない場合は、カーネルログから低電圧の記録を探せます。

```bash
vcgencmd get_throttled
sudo journalctl -k -b | grep -iE 'under[- ]?voltage|voltage normal'
```

| 表示例 | 意味 |
| --- | --- |
| `0x0` | この起動で該当する状態や履歴のフラグが立っていない |
| `0x1` | 現在、低電圧を検出している |
| `0x10000` | この起動中に低電圧を検出した履歴がある |
| `0x10001` | 現在の低電圧と履歴の両方がある |

ほかのフラグと組み合わさる場合もあります。起動直後、センサー配信中、モーター始動後を比べます。ログの検索で該当行が出なければ、この起動のログに一致する記録が見つからなかったという意味です。 [Raspberry Pi の get_throttled 仕様](https://www.raspberrypi.com/documentation/computers/os.html#get_throttled)

## 2. 車体に載せる前にまとめて動かす

Pi が未準備なら、[ステップ 04](04-raspberry-pi-setup.md#3-pi-に-ros-2-jazzy-とビルドツールを入れる)を参考に ROS 2 Jazzy とワークスペースを用意します。パッケージの取得とビルドも同じページで確認できます。

Gazebo を終了し、実機で使うセンサーをテストします。Pi の別々の SSH 端末で、どちらも `source ~/ros2_ws/install/setup.bash` を実行してから起動します。

```bash
# 端末 1。パスは LiDAR を接続した実際のデバイス名に置き換える。
ros2 launch articubot_one rplidar_a1.launch.py serial_port:=/dev/serial/by-id/実際のデバイス名

# 端末 2。LiDAR 側で起動済みの robot_state_publisher を共有する。
ros2 launch articubot_one camera.launch.py publish_description:=false
```

1. **カメラ**。開発 PC の RViz の Image 表示で `/camera/image_raw` を選び、レンズ前で物を動かすと映像が変わることを確認します。 [ステップ 09 の実機カメラ](09-rgb-camera.md#4-raspberry-pi-で実機カメラを使う)
2. **LiDAR**。RViz で固定フレームを `laser_frame`、LaserScan のトピックを `/scan` にし、物の距離が変わると測定点も変わることを確認します。 [ステップ 08 の RPLIDAR](08-lidar.md#4-raspberry-pi-で-rplidar-a1-を使う)
3. **モーター**。車輪が床に触れないように車体を支持し、ステップ 07 の実機手順で片側ずつ小さな指令を出します。前進方向、後退方向、停止指令、エンコーダーの増減を確認します。 [ステップ 07 の実機確認](07-motor-control.md#4-実機で確かめる順序)
4. **同時動作**。カメラと LiDAR の配信中にモーターを低速で始動し、センサーが切断されないこと、Pi が再起動しないこと、低電圧のフラグが増えないことを確認します。

動画は最初の机上試験でモーターを片側だけ接続しています。組み立て後の試験では左右を個別に確認します。深度カメラは必要に応じて同じ試験に加えられます。

## 3. モニターを使わない Pi の起動を確認する

SSH 専用の Pi でディスプレイマネージャーの失敗が続く場合は、起動時の設定とログを確認します。Ubuntu Server などで `multi-user.target` が表示される場合、この変更は済んでいます。 [systemd の起動ターゲット](https://www.freedesktop.org/software/systemd/man/latest/systemd.special.html)

```bash
systemctl get-default
sudo journalctl -b -u display-manager.service --no-pager -n 30
```

画面付きで使っていた Pi を SSH 専用にする場合は、再接続できることを確かめ、ロボットを停止してから切り替えます。

```bash
sudo systemctl set-default multi-user.target
sudo systemctl reboot
```

再接続後に `systemctl get-default` が `multi-user.target` を返すことを確認します。以前の設定が `graphical.target` で、デスクトップ起動へ戻す場合は、`sudo systemctl set-default graphical.target` を実行して再起動します。 [systemctl の get-default と set-default](https://www.freedesktop.org/software/systemd/man/latest/systemctl.html)

## 4. 車体に固定し、床の上で試す

| 見る場所 | 確認すること |
| --- | --- |
| 左右の駆動輪 | 左右の車軸をそろえる。車輪が車体やケーブルに触れず、回転や旋回に必要なすき間がある。 |
| キャスターと重心 | 駆動輪とキャスターで車体を支える。バッテリーを含む重い部品を固定し、押しても車体がぐらつきにくい位置を選ぶ。 |
| 基板と配線 | 基板はスペーサーなどで固定し、裏面が車体に触れないようにする。配線は車輪や角から離し、コネクターに引っ張る力がかからないように留める。 |
| カメラと LiDAR | カメラの前方と LiDAR の測定面をフタや配線でふさがない。センサーの高さと向きを記録する。 |
| 冷却と電源スイッチ | ファンの吸排気とカメラケーブルの抜き差しに余裕を確保する。主スイッチはフタを外さず操作できる位置に置く。 |

差動二輪がその場で回るとき、左右輪の中点が旋回の中心です。動画は駆動輪を前寄り、キャスターを後ろに配置しています。このリポジトリの学習用モデルは駆動輪の前にキャスターがあります。実機を ROS 2 に統合するときに、左右輪の間隔・半径、カメラと LiDAR の取り付け位置・向きを測り、対応する設定に反映します。 [ステップ 02 の車体モデル](02-core-urdf.md) · [車体の Xacro](../description/robot_core.xacro)

車体を支持した状態で左右輪の向きと停止を確認できたら、周囲を空けた平らな床で **低速前進 → 停止 → 後退 → 停止 → 左右にその場旋回** の順に試します。映像とスキャンが走行中も更新され、停止後も SSH が使えることを確認します。次の `ros2_control` では、車体の前進・旋回の指令から左右輪の速度を計算します。

## 終わりの確認

車輪を浮かせて前進・後退・停止を確認し、カメラと LiDAR の両方が動けば机上試験は完了です。

うまくいかない場合は、負荷をかけたときに Pi が再起動する場合は、センサーやプログラムより先に Pi に届く電圧を測ります。
