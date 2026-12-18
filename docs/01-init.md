# ステップ 01 テンプレートの初期化

## 目標

ROS 2 パッケージ名を `articubot_one` にそろえ、最小構成のロボット記述を `robot_state_publisher` に読み込ませます。

## パッケージ名とファイルの配置

- [package.xml](../package.xml) と [CMakeLists.txt](../CMakeLists.txt) でパッケージ名を `articubot_one` に統一しました。
- CMake は `config/`、`description/`、`launch/`、`worlds/` をパッケージの共有ディレクトリにインストールします。
- [rsp.launch.py](../launch/rsp.launch.py) は共有ディレクトリから [robot.urdf.xacro](../description/robot.urdf.xacro) を探し、Xacro を URDF に展開して `robot_description` パラメータに渡します。このステップでは `base_link` だけのモデルから始めました。

## ビルドと確認

Ubuntu にパッケージでインストールした ROS 2 Jazzy では、このパッケージを置いたワークスペースのルートで実行します。CMake にシステムの Python を指定することで、ROS 2 のビルドに必要な `catkin_pkg` を読み込めます。

```bash
source /opt/ros/jazzy/setup.bash &&
  colcon build --packages-select articubot_one \
    --cmake-args -DPython3_EXECUTABLE=/usr/bin/python3 &&
  source install/setup.bash &&
  ros2 launch articubot_one rsp.launch.py
```

別の方法で ROS 2 をインストールした環境では、そのセットアップファイルと `catkin_pkg` を読み込める Python を使います。

起動中に別の端末で同じワークスペースのセットアップを読み込み、ノードがロボット記述を受け取ったことを確認します。

```bash
source install/setup.bash
ros2 param get /robot_state_publisher robot_description
```

出力された URDF に `base_link` が含まれていれば、ロボット記述がノードに渡っています。
