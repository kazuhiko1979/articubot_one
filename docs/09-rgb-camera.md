# ステップ 09 RGB カメラで映像を受け取る

## 目標

ロボットの前に RGB カメラを付け、Gazebo で見える映像を ROS 2 で受け取ります。画像がどの向きから撮られたかを座標で確かめ、必要に応じて通信量を減らすために JPEG に変換します。Raspberry Pi の実機でも同じ名前のトピックを使います。

## 始める前に

仮想実験には開発PCの ROS 2 Jazzy、Gazebo、RViz を使います。実機の節では Pi と対応するカメラを使います。 仮想実験に必要なものが未導入なら、開発PCで `sudo apt install ros-jazzy-ros-gz ros-jazzy-teleop-twist-keyboard ros-jazzy-rviz2` を実行します。

## このステップで何をしているか

画像はピクセルという小さなマスの集まりです。各マスの赤・緑・青の強さで色を表します。画像を圧縮すると送るデータが減り、離れたPCで見やすくなる場合があります。

## 動画の時間

左列は YouTube の公開チャプター、右列は提供された文字起こしの開始時刻です。 [Articulated Robotics の元動画](https://www.youtube.com/watch?v=A3nw2M47K50)

| YouTube | 文字起こし | 内容 |
| --- | --- | --- |
| [00:00](https://www.youtube.com/watch?v=A3nw2M47K50&t=0s) | 00:00 | 導入 |
| [01:22](https://www.youtube.com/watch?v=A3nw2M47K50&t=82s) | 01:28 | ピクセル、色、圧縮、視野角 |
| [06:18](https://www.youtube.com/watch?v=A3nw2M47K50&t=378s) | 06:25 | ROS の画像と光学座標 |
| [09:53](https://www.youtube.com/watch?v=A3nw2M47K50&t=593s) | 09:55 | Gazebo にカメラを追加する |
| [19:40](https://www.youtube.com/watch?v=A3nw2M47K50&t=1180s) | 19:42 | RViz での表示と画像の圧縮 |
| [26:00](https://www.youtube.com/watch?v=A3nw2M47K50&t=1560s) | 26:06 | Raspberry Pi に実機カメラをつなぐ |
| [31:02](https://www.youtube.com/watch?v=A3nw2M47K50&t=1862s) | 31:09 | まとめ |

## 1. 画像と座標を読む

RGB 画像は、赤・緑・青の値を持つピクセルを並べたものです。`rgb8` では1色につき 0〜255 の値を1バイトで持ちます。640 × 480 の画像1枚は `640 × 480 × 3 = 921,600 バイト`。毎秒10枚なら、画像データだけで毎秒約 **9.2 MB** を送ることになります。

| トピック | 内容 |
| --- | --- |
| `/camera/image_raw` | そのままの画像。大きさや色の並び方と、各ピクセルの値が入る。 |
| `/camera/camera_info` | 焦点距離や画像の中心など、ピクセルがどの方向を見ているかを計算するための情報。レンズのゆがみを補正するための値も入る。 |
| `/camera/image_raw/compressed` | JPEG などで小さくした画像。この手順では必要なときに追加する。 |

生画像の `raw` は、この文書ではカメラが送る処理前の画像を指します。 [ROS の Image の定義](https://github.com/ros2/common_interfaces/blob/jazzy/sensor_msgs/msg/Image.msg) · [CameraInfo の定義](https://github.com/ros2/common_interfaces/blob/jazzy/sensor_msgs/msg/CameraInfo.msg)

カメラは車体の前に取り付けます。位置は同じでも、車体に合わせた座標と画像に合わせた座標では、軸の向きが異なります。

| 座標 | X | Y | Z |
| --- | --- | --- | --- |
| `camera_link` | 前 | 左 | 上 |
| `camera_link_optical` | 右 | 下 | 前 |

Gazebo では `camera_link` の前を撮影し、ROS の画像とカメラ情報のヘッダーには `camera_link_optical` を付けます。これで、たとえば画像の右側のピクセルを、カメラから見て右にある点として扱えます。 [カメラの Xacro](../description/camera.xacro) · [ROS の座標規約 REP 103](https://github.com/ros-infrastructure/rep/blob/master/rep-0103.rst)

## 2. Gazebo と RViz で確認する

仮想カメラは **640 × 480、シミュレーション時間で毎秒10枚、水平視野角約62°** に設定しています。実際に受け取れる枚数は、描画や画像変換の負荷で減ることがあります。カメラから 5 cm より近いものと 8 m より遠いものは描画範囲の外です。ステップ 08 の LiDAR は測定を続け、Gazebo 上のスキャン線だけを非表示にしています。 [Gazebo Harmonic のカメラ設定](https://gazebosim.org/docs/harmonic/migrating_gazebo_classic_ros2_packages/#libgazebo-ros-camera-so)

開発 PC のパッケージディレクトリでビルドし、障害物コースを開きます。

```bash
source /opt/ros/jazzy/setup.bash &&
  colcon build --packages-select articubot_one --symlink-install \
    --cmake-args -DPython3_EXECUTABLE=/usr/bin/python3 &&
  source install/setup.bash &&
  ros2 launch articubot_one sim.launch.py \
    world:="$(ros2 pkg prefix --share articubot_one)/worlds/obstacles.world"
```

別の端末で画像とカメラ情報を確認します。画像のヘッダーとカメラ情報の `frame_id` は、どちらも `camera_link_optical` です。

```bash
source install/setup.bash
ros2 topic echo /camera/image_raw sensor_msgs/msg/Image \
  --qos-reliability best_effort --field header --once
ros2 topic echo /camera/camera_info sensor_msgs/msg/CameraInfo \
  --qos-reliability best_effort --once
rviz2 -d "$(ros2 pkg prefix --share articubot_one)/config/drive_robot.rviz" \
  --ros-args -p use_sim_time:=true
```

別の開発PC端末で、同じワークスペースに移動して実行します。

```bash
source /opt/ros/jazzy/setup.bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

操作端末で `i` は前進、`,` は後退、`j`・`l` は左・右旋回、`k` は停止です。

RViz の **RGB Image** は映像をそのまま表示します。**Camera Projection** をオンにすると、カメラ情報と座標のつながりを使って、画像にグリッドなどを重ねて確認できます。ステップ 03 のキーボード操作で車輪を動かすと、画像内の障害物の位置が変わります。 [走行用 RViz の設定](../config/drive_robot.rviz) · [ステップ 03 のキーボード操作](03-gazebo-drive.md#操作と表示)

## 3. 画像を圧縮して送る

JPEG は画像の細かい情報を一部省いてデータを小さくします。PNG のように展開後も元の画素がすべて同じ形式を**可逆圧縮**、JPEG のように一部の情報が変わる形式を**非可逆圧縮**と呼びます。

プラグインとビューアーが未導入の場合は、Jazzy 用のものを入れます。次のコマンドは生画像から `/camera/image_raw/compressed` を作ります。

```bash
sudo apt install ros-jazzy-image-transport ros-jazzy-compressed-image-transport ros-jazzy-rqt-image-view
source /opt/ros/jazzy/setup.bash
ros2 run image_transport republish --ros-args \
  -r __node:=camera_compress -p in_transport:=raw -p out_transport:=compressed \
  -r in:=/camera/image_raw -r out/compressed:=/camera/image_raw/compressed
```

別の端末で `ros2 run rqt_image_view rqt_image_view` を実行し、圧縮形式の映像を選びます。生画像を受け取るソフトに渡したい場合は、JPEG を別の画像トピックに展開できます。

```bash
ros2 run image_transport republish --ros-args \
  -r __node:=camera_decompress -p in_transport:=compressed -p out_transport:=raw \
  -r in/compressed:=/camera/image_raw/compressed -r out:=/camera/image_decoded
```

Jazzy では、変換元と変換先の形式を `in_transport` と `out_transport` で指定します。 [Jazzy の image_transport の実装](https://github.com/ros-perception/image_common/blob/jazzy/image_transport/src/republish.cpp)

## 4. Raspberry Pi で実機カメラを使う

Camera Module V2 は、Pi の電源を外した状態で CSI のリボンケーブルを接続します。ケーブルの向きと種類は Pi の機種ごとに公式手順で確認します。動画の古いカメラ用コマンドに代わり、ここでは `libcamera` による検出と ROS ドライバーの起動を確認します。 [Raspberry Pi のカメラ接続手順](https://www.raspberrypi.com/documentation/accessories/camera-software.html)

```bash
sudo apt install libcamera-tools ros-jazzy-camera-ros
cam -l
```

実機で検出できるかは Pi の機種と `libcamera` の対応状況に依存します。V2 の `imx219` が一覧に出ない場合は、Pi の構成に対応するカメラスタックを確認します。 [Ubuntu の Raspberry Pi カメラ資料](https://ubuntu.com/hardware/docs/boards/how-to/special_hardware/rpi-camera/) · [camera_ros の対応環境とビルド手順](https://github.com/christianrauch/camera_ros#installation)

Gazebo を終了し、Pi でこのステップを含むワークスペースをビルドしてから起動します。カメラが複数ある場合は `camera_index:=0` の値を ROS ドライバーが列挙した番号に合わせます。

```bash
source ~/ros2_ws/install/setup.bash
ros2 launch articubot_one camera.launch.py
```

実機でも `/camera/image_raw` と `/camera/camera_info` を使います。この起動ファイルの 640 × 480 は要求値で、実際の解像度はカメラが選べる設定に応じて決まります。RPLIDAR 用の launch などで `robot_state_publisher` がすでに動いている場合は、カメラ起動時に `publish_description:=false` を指定します。実機映像を表示するときは実機時刻を使い、カメラの取り付け位置やカメラ情報は実測に合わせます。 [実機カメラの起動ファイル](../launch/camera.launch.py)

## 終わりの確認

RViz の RGB Image に前方が映り、走行すると見える位置が変われば完了です。

うまくいかない場合は、映像が空なら `/camera/image_raw` を確認し、Gazebo を使う場合は RViz をシミュレーション時刻で起動します。
