# ステップ 04 Raspberry Pi をロボット用に準備する

## 目標

開発 PC からモニターなしで Raspberry Pi に SSH 接続し、Pi 上で `articubot_one` をビルドして `/robot_description` を確認します。Gazebo と RViz を使った学習は開発 PC で続けられます。

動画の制作時は ROS 2 Foxy と Ubuntu 20.04 が使われていました。このプロジェクトの手順は **ROS 2 Jazzy と Ubuntu Server 24.04 LTS（ARM64）** に合わせています。 [ROS 2 Jazzy の対応 OS](https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html)

## 始める前に

Raspberry Pi、対応電源、書き込み可能なストレージ、同じネットワーク上のPCを用意します。使用するストレージのデータは先に退避します。

## このステップで何をしているか

Raspberry Pi はロボットに載せる小型PCです。SSH を使うと、Pi に画面やキーボードをつながなくても、開発PCの端末から操作できます。

## 1. 本体、ストレージ、電源を選ぶ

| 項目 | このステップでの目安 |
| --- | --- |
| 本体 | Raspberry Pi 4 Model B を基準にする。Pi 5 を使う場合も Ubuntu Server 24.04 LTS の ARM64 イメージを選ぶ。 |
| メモリ | 4 GB を目安にする。 |
| ストレージ | microSD 32 GB を目安にする。OS、ROS、ビルド成果物のための余裕を取る。 |
| 電源 | Pi 4 は 5 V／3 A の USB-C 電源。Pi 5 は 5 V／5 A に対応する推奨電源を使う。 |

RAM と容量はこの学習用の目安です。最初の起動とビルドの確認には、機種に合った USB-C 電源を使います。 [Raspberry Pi の機種別電源仕様](https://www.raspberrypi.com/documentation/computers/getting-started.html#power-supply)

## 2. Ubuntu を書き込んで SSH 接続する

1. Raspberry Pi Imager で機種と **Ubuntu Server 24.04 LTS（64-bit）** を選び、microSD に書き込みます。
2. Pi を開発 PC と同じ LAN につなぎます。初回は有線 LAN を使うと、無線 LAN の設定を済ませる前に確認できます。
3. OS の初回セットアップが終わったら、Pi のユーザー名と IP アドレスを確認します。IP はルーターの接続機器一覧や、Pi の画面で `hostname -I` を実行して確認できます。 [Ubuntu の Raspberry Pi セットアップ手順](https://ubuntu.com/hardware/docs/boards/how-to/ubuntu_supported/raspberry-pi/)

Pi のコンソールで Git と SSH サーバーを用意します。パッケージ一覧を更新できれば、Pi から Ubuntu のパッケージ配信元へ接続できています。 [Ubuntu の OpenSSH ガイド](https://documentation.ubuntu.com/server/how-to/security/openssh-server/)

```bash
sudo apt update
sudo apt install git openssh-server
```

開発 PC から接続します。`your_user` と IP アドレスは実際の値に置き換えます。

```bash
ssh your_user@192.168.1.42
```

このあとのコマンドは Pi の SSH 端末で実行します。OS が `24.04`、アーキテクチャが `arm64` と表示されることを確認します。

```bash
. /etc/os-release
printf '%s\n' "$VERSION_ID"
dpkg --print-architecture
```

Arduino IDE と VS Code は、後でマイコンを書き込んだりコードを編集したりするときに開発 PC で使えます。

## 3. Pi に ROS 2 Jazzy とビルドツールを入れる

ROS 2 公式手順で UTF-8 ロケール、Ubuntu Universe、`ros2-apt-source` を設定します。このステップでは、GUI を含まない `ros-jazzy-ros-base` と、`colcon` や `rosdep` を含む開発用ツールを使います。 [ROS 2 Jazzy の Ubuntu インストール手順](https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html)

```bash
sudo apt update
sudo apt install ros-jazzy-ros-base ros-dev-tools \
  ros-jazzy-robot-state-publisher ros-jazzy-xacro
source /opt/ros/jazzy/setup.bash
```

この Pi を Jazzy 専用にする場合は、最後の `source` 行を `~/.bashrc` に入れると、SSH で入り直したときにも ROS 2 のコマンドが使えます。

## 4. ワークスペースを作成してビルドする

Pi 上にワークスペースを作り、GitHub からパッケージを取得します。試したいステップが公開先に反映済みであることを確認し、そのブランチを使います。公開リポジトリを以下の HTTPS URL でクローンする場合、GitHub 用の SSH 鍵は不要です。

```bash
mkdir -p ~/ros2_ws/src
cd ~/ros2_ws
git clone https://github.com/kazuhiko1979/articubot_one.git src/articubot_one
```

新しい Pi で `rosdep` を初めて使うときは `sudo rosdep init` を一度実行し、そのあと一般ユーザーで `rosdep update` を実行します。ここでは Pi で `rsp.launch.py` を確認するため、Gazebo とステップ 12 の制御用パッケージはインストール対象から外します。 [rosdep の使用方法](https://docs.ros.org/en/jazzy/Tutorials/Intermediate/Rosdep.html)

```bash
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths src --ignore-src --rosdistro jazzy \
  --skip-keys "ros_gz_bridge ros_gz_sim gz_ros2_control controller_manager diff_drive_controller joint_state_broadcaster" -y &&
  colcon build --packages-select articubot_one --symlink-install \
    --cmake-args -DPython3_EXECUTABLE=/usr/bin/python3
```

システムの Python を指定して、ROS のビルドツールに必要な `catkin_pkg` を読み込めるようにしています。 [ステップ 01 のビルド設定](01-init.md#ビルドと確認)

## 5. モニターなしで動作を確認する

Pi の SSH 端末で `robot_state_publisher` を起動します。

```bash
cd ~/ros2_ws
source /opt/ros/jazzy/setup.bash &&
  source install/setup.bash &&
  ros2 launch articubot_one rsp.launch.py
```

そのまま別の端末から Pi に SSH 接続し、Pi 上でノードとロボット記述を確認します。

```bash
source /opt/ros/jazzy/setup.bash
source ~/ros2_ws/install/setup.bash
ros2 node list
ros2 topic echo /robot_description std_msgs/msg/String \
  --qos-durability transient_local --qos-reliability reliable --full-length --once
```

`/robot_state_publisher` が一覧にあり、ロボット記述に `base_link` が含まれていれば、このステップの起動確認は完了です。開発 PC の ROS 2 から Pi のノードも見たい場合は、両方で `ROS_DOMAIN_ID` が一致し、ROS 2 の探索範囲が同じ LAN の機器を許可しているか確認します。 [ROS 2 の探索範囲](https://docs.ros.org/en/jazzy/Tutorials/Advanced/Improved-Dynamic-Discovery.html)

## 6. 冷却と USB 機器を確認する

- **冷却**。長時間のビルドや運転で動作が遅くなる場合は、ヒートシンクやファンを検討します。ケースを取り付ける前に、カメラ端子とケーブルを通す場所に余裕があるか確認します。 [Raspberry Pi の冷却ガイド](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#temperature-control)
- **USB ハブ**。LiDAR やカメラなどを追加して USB ポート数や電源容量が足りなくなる場合は、外部電源付きの USB ハブを検討します。接続後に機器が安定して認識されるか確認します。 [Raspberry Pi の USB 電源仕様](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#usb-power)
- **電源を切る**。確認後に電源を外す場合は、Pi で `sudo poweroff` を実行し、シャットダウンが完了してから外します。

## 終わりの確認

開発PCから SSH で入り、Pi 上でロボット記述を起動できれば完了です。

うまくいかない場合は、つながらない場合は、Pi の起動とネットワーク、ホスト名またはIPアドレス、SSH の設定を確認します。
