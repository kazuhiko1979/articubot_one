# ステップ 10 深度カメラで奥行きを測り、点群を見る

## 目標

Gazebo の前方カメラを RGB-D に切り替え、RViz でカラー画像・深度画像・色付き点群を見比べます。シミュレーションだけで試せます。通常起動ではステップ 09 と同じ RGB カメラを使います。

## 始める前に

仮想実験には開発PCの ROS 2 Jazzy、Gazebo、RViz を使います。OAK-D Lite は実機の節で使います。 仮想実験に必要なものが未導入なら、開発PCで `sudo apt install ros-jazzy-ros-gz ros-jazzy-teleop-twist-keyboard ros-jazzy-rviz2` を実行します。

## このステップで何をしているか

深度画像では、各マスに「何 m 先か」が入ります。距離を画面上の向きと組み合わせると、空間の点の集まりである点群として表示できます。

## 動画の時間

時刻は提供された文字起こしの区切りに合わせています。 [Articulated Robotics の元動画](https://www.youtube.com/watch?v=T9xZ22i9-Ys)

| 時刻 | 内容 |
| --- | --- |
| [00:00](https://www.youtube.com/watch?v=T9xZ22i9-Ys&t=0s) | 導入 |
| [01:15](https://www.youtube.com/watch?v=T9xZ22i9-Ys&t=75s) | 深度カメラの仕組み |
| [03:21](https://www.youtube.com/watch?v=T9xZ22i9-Ys&t=201s) | ROS の深度画像と点群 |
| [04:34](https://www.youtube.com/watch?v=T9xZ22i9-Ys&t=274s) | Gazebo でのシミュレーション |
| [09:49](https://www.youtube.com/watch?v=T9xZ22i9-Ys&t=589s) | OAK-D Lite とドライバーの準備 |
| [16:02](https://www.youtube.com/watch?v=T9xZ22i9-Ys&t=962s) | 実機の画像・深度・点群を見る |
| [18:51](https://www.youtube.com/watch?v=T9xZ22i9-Ys&t=1131s) | 点群への色付け |
| [22:30](https://www.youtube.com/watch?v=T9xZ22i9-Ys&t=1350s) | まとめ |

## 1. 画像の各ピクセルで奥行きを測る

RGB 画像の各ピクセルには色が入ります。深度画像の各ピクセルには、その方向に写った物体の奥行きが入ります。両方を受け取れるカメラを **RGB-D カメラ**と呼びます。ステップ 08 の 2D LiDAR が一つの高さで周囲を測るのに対し、前方の RGB-D カメラは画像の縦方向にも測るので、床と壁のように高さが違うものを見分けられます。

| 方式 | 奥行きの測り方 |
| --- | --- |
| 構造化光 | 赤外線の模様を投影し、物体の表面で模様がどれだけずれたかを見る。 |
| ToF（飛行時間） | 光を出してから反射が戻るまでの時間などから測る。 |
| ステレオ | 左右二つの画像を見比べ、同じ物体の見える位置がどれだけずれたかを使う。OAK-D Lite はこの方式。 |

ROS 2 の標準では、`32FC1` なら浮動小数点数のメートル、`16UC1` なら整数のミリメートルで表されます。たとえば 1.2 m はそれぞれ `1.2` と `1200` です。値は光学座標の前向き Z 方向の奥行きです。画面の端ではカメラから物体までを斜めに結んだ長さのほうが大きくなります。 [ROS の深度画像規約 REP 118](https://github.com/ros-infrastructure/rep/blob/master/rep-0118.rst)

たとえば、壁が画像中央より右にあって奥行きが 2 m だと分かれば、カメラ情報でピクセルの位置を方向に直し、その方向と奥行きから空間内の点を求められます。これを有効なピクセルごとに行うと **点群**になり、RGB 画像と同じ場所を写したピクセルの色を点に付けると、立体的な様子が見えます。実機でカラー用と深度用のレンズが異なる場合は、キャリブレーションでレンズの性質や位置関係を求め、両画像が同じ場所を指すようにそろえます。 [ROS 2 Jazzy の depth_image_proc](https://docs.ros.org/en/jazzy/p/depth_image_proc/)

## 2. Gazebo で RGB-D に切り替える

[カメラの Xacro](../description/camera.xacro) で同じ取り付け位置と光学座標を使い、[シミュレーションの起動ファイル](../launch/sim.launch.py) の `camera_mode` でセンサーを切り替えます。解像度は 640 × 480、設定上はシミュレーション時間で毎秒 10 枚、描画範囲は前方 0.05〜8 m です。

```bash
source /opt/ros/jazzy/setup.bash &&
  colcon build --packages-select articubot_one --symlink-install \
    --cmake-args -DPython3_EXECUTABLE=/usr/bin/python3 &&
  source install/setup.bash &&
  ros2 launch articubot_one sim.launch.py camera_mode:=rgbd \
    world:="$(ros2 pkg prefix --share articubot_one)/worlds/obstacles.world"
```

| ROS 2 トピック | データ | 座標フレーム |
| --- | --- | --- |
| `/camera/image_raw` | RGB 画像 | `camera_link_optical` |
| `/camera/camera_info` | カメラ情報 | `camera_link_optical` |
| `/camera/depth/image_raw` | 深度画像（`32FC1`） | `camera_link_optical` |
| `/camera/points` | 色付き点群（`PointCloud2`） | `camera_link` |

光学フレームは X が右、Y が下、Z が前です。Gazebo Harmonic の点群は X が前、Y が左、Z が上なので、[深度用ブリッジ](../config/gazebo_depth_bridge.yaml) が ROS へ渡す点群のヘッダーを `camera_link` に合わせます。画像と点群が同じ撮影時刻なら、位置と色を照合できます。LiDAR の `/scan` も引き続き利用できます。

## 3. RViz で奥行きと点群を見比べる

別の端末で次を実行します。

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
rviz2 -d "$(ros2 pkg prefix --share articubot_one)/config/depth_camera.rviz" \
  --ros-args -p use_sim_time:=true
```

別の開発PC端末で、同じワークスペースに移動して実行します。

```bash
source /opt/ros/jazzy/setup.bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

操作端末で `i` は前進、`,` は後退、`j`・`l` は左・右旋回、`k` は停止です。

[深度カメラ用 RViz 設定](../config/depth_camera.rviz) は固定フレームを `odom` に設定します。**RGB Image** と **Depth Image** で同じ障害物を探し、**Point Cloud** でその側面や高さを確認します。深度画像の **Normalize Range** は有効な値の範囲に合わせて明るさを変えます。明暗から遠近を見比べやすくなり、配信される深度のメートル値はそのままです。[ステップ 03 のキーボード操作](03-gazebo-drive.md#操作と表示)で障害物に近づけると、カラー画像に大きく写り、深度値も小さくなります。

表示が空の場合は、Gazebo の一時停止、`camera_mode:=rgbd`、RViz の `use_sim_time` を確かめます。深度のトピックとフレームは端末でも確認できます。

```bash
ros2 topic echo /camera/depth/image_raw sensor_msgs/msg/Image \
  --qos-reliability best_effort --field encoding --once
ros2 topic echo /camera/points sensor_msgs/msg/PointCloud2 \
  --qos-reliability best_effort --field header --once
```

## 4. OAK-D Lite を実機で試す

Gazebo を終了し、Ubuntu 24.04 と ROS 2 Jazzy を入れた開発 PC の USB 3 ポートへ OAK-D Lite を接続します。接続が切れるときは、USB 3 対応の短いケーブルや電源付き USB 3 ハブを確認します。動画では Raspberry Pi の低電圧が出たため、開発 PC に切り替えています。 [Luxonis の USB 接続ガイド](https://docs.luxonis.com/hardware/platform/deploy/usb-deployment-guide)

```bash
lsusb
sudo apt update
sudo apt install ros-jazzy-depthai-ros-v3
source /opt/ros/jazzy/setup.bash
ros2 launch depthai_ros_driver_v3 rgbd_pcl.launch.py use_rviz:=true
```

この起動ファイルは RGB-D と点群を表示するメーカーのサンプルです。別の端末で `ros2 topic list -t` を実行し、`/oak/` 配下の画像・カメラ情報・点群を確認します。同梱の RViz 設定は既定の点群 `/oak/rgbd/points` を参照します。実機にはメーカーのキャリブレーションと実機時刻を使います。この手順はドライバーの配布パッケージと起動設定を確認したもので、実機での取得は未確認です。 [Luxonis の DepthAI ROS ドライバー](https://docs.luxonis.com/software-v3/depthai/ros/driver)

## 終わりの確認

同じ障害物をカラー画像、深度画像、点群の3つで見つけられれば完了です。

うまくいかない場合は、カラー画像だけ見えるときは `camera_mode:=rgbd` で起動したか確認します。
