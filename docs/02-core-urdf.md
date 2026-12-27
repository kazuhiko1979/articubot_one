# ステップ 02 差動二輪ロボットのモデル

## 目標

シャーシ、左右の駆動輪、前方キャスターを URDF で記述し、RViz で関節と形状を確認します。左右の駆動輪が同じ速さで同方向に回ると直進し、同じ速さで逆方向に回るとその場で旋回します。今回は構造の記述までを扱い、Gazebo での駆動とキャスターの摩擦設定は次のステップです。

## 始める前に

開発PCで ROS 2 Jazzy、RViz、joint_state_publisher_gui を使います。まずこのページのビルドを実行します。

## このステップで何をしているか

ロボットの設計図では、車体やタイヤのような部品をリンク、部品のつなぎ目を関節と呼びます。Xacro は同じ車輪の設定を左右で使い回せる設計図の書き方です。

## モデルの構成

[robot.urdf.xacro](../description/robot.urdf.xacro) が [robot_core.xacro](../description/robot_core.xacro) を読み込みます。`base_link` は左右の駆動輪の中心を結ぶ軸の中点に置き、X を前方、Y を左、Z を上とします。寸法は m、質量は kg、角度は rad で記述します。 [REP 103](https://raw.githubusercontent.com/ros-infrastructure/rep/master/rep-0103.rst) · [REP 105](https://raw.githubusercontent.com/ros-infrastructure/rep/master/rep-0105.rst)

| 部品 | 形状と質量 | 関節と配置 |
| --- | --- | --- |
| シャーシ | 0.30 × 0.30 × 0.15 m の箱、0.5 kg | `base_link` に固定。シャーシの原点は後端下面中央で、駆動軸の 0.10 m 後方 |
| 左右の駆動輪 | 半径 0.05 m、幅 0.04 m の円柱、各 0.1 kg | `base_link` から Y = ±0.175 m に配置し、`continuous` 関節で接続 |
| 前方キャスター | 半径 0.05 m の球、0.1 kg | シャーシ原点から X = 0.24 m に固定。駆動輪と最下点がそろう |

- シャーシの箱はリンク原点から前へ 0.15 m、上へ 0.075 m ずらします。`visual`、`collision`、`inertial` に同じ中心を使います。
- 円柱の軸はローカル Z です。左右でロールを `−π/2` と `+π/2` にし、関節軸を `+Z` と `−Z` にすることで、正の回転がどちらも `base_link` の `+Y` 軸まわりになります。
- [inertial_macros.xacro](../description/inertial_macros.xacro) は一様な箱、円柱、球の質量と寸法から重心まわりの慣性を計算します。固定キャスターは接地点の配置を確認するための近似です。

## ビルドと表示

Ubuntu の ROS 2 Jazzy で、パッケージディレクトリから実行します。RViz と Joint State Publisher GUI が未導入の場合は、`ros-jazzy-rviz2` と `ros-jazzy-joint-state-publisher-gui` をインストールします。

```bash
source /opt/ros/jazzy/setup.bash &&
  colcon build --packages-select articubot_one --symlink-install \
    --cmake-args -DPython3_EXECUTABLE=/usr/bin/python3 &&
  source install/setup.bash &&
  ros2 launch articubot_one rsp.launch.py
```

別の端末で関節角の入力を起動します。各端末は同じパッケージディレクトリで開始します。

```bash
source install/setup.bash
ros2 run joint_state_publisher_gui joint_state_publisher_gui
```

さらに別の端末で RViz を起動します。

```bash
source install/setup.bash
rviz2 -d "$(ros2 pkg prefix --share articubot_one)/config/view_robot.rviz"
```

- [RViz 設定](../config/view_robot.rviz) は固定フレームを `base_link` にし、`/robot_description` を表示します。両輪の TF は関節角が `/joint_states` に届いてから配信されます。 [robot_state_publisher の仕様](https://github.com/ros/robot_state_publisher/tree/jazzy)
- 片側ずつスライダーを動かして、RViz の `TF` 表示で対応する車輪の軸が回ることを確認します。円柱は回転対称なので、回転角は車輪の見た目よりも座標軸で確認しやすくなります。
- `RobotModel` の `Visual Enabled` をオフ、`Collision Enabled` をオンにすると衝突形状を確認できます。今回は両方に同じ形状を使っています。
- `--symlink-install` でビルド済みなら、既存 Xacro の編集後は `robot_state_publisher` を再起動して記述を読み直します。Xacro ファイルを追加したときは再ビルドします。

### URDF の構文とリンク構造を確認

```bash
source /opt/ros/jazzy/setup.bash
robot_urdf=$(mktemp --suffix=.urdf)
xacro description/robot.urdf.xacro > "$robot_urdf" && check_urdf "$robot_urdf"
rm -f -- "$robot_urdf"
```

`base_link` の子に `chassis` と左右の車輪があり、`caster_wheel` は `chassis` の子として表示されます。

## 終わりの確認

RViz に車体と両輪が出て、関節のスライダーで車輪の向きが変われば完了です。

うまくいかない場合は、車輪だけ消えるときは、関節の値を送る GUI が動いているか確認します。
