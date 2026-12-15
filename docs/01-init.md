# ステップ 01 テンプレートの初期化

## 目標

ROS 2 パッケージ名を `articubot_one` にそろえ、最小構成のロボット記述を `robot_state_publisher` に読み込ませます。

## パッケージ名とファイルの配置

- [package.xml](../package.xml) と [CMakeLists.txt](../CMakeLists.txt) でパッケージ名を `articubot_one` に統一しました。
- CMake は `config/`、`description/`、`launch/`、`worlds/` をパッケージの共有ディレクトリにインストールします。
- [rsp.launch.py](../launch/rsp.launch.py) は共有ディレクトリから [robot.urdf.xacro](../description/robot.urdf.xacro) を探し、Xacro を URDF に展開して `robot_description` パラメータに渡します。現在のモデルは `base_link` ひとつです。

## ビルドと確認

ROS 2 の環境を読み込み、このパッケージを置いたワークスペースのルートで実行します。

```bash
colcon build --packages-select articubot_one
source install/setup.bash
ros2 launch articubot_one rsp.launch.py
```

起動中に別の端末で同じワークスペースのセットアップを読み込み、ノードがロボット記述を受け取ったことを確認します。

```bash
source install/setup.bash
ros2 param get /robot_state_publisher robot_description
```

出力された URDF に `base_link` が含まれていれば、ロボット記述がノードに渡っています。
