# articubot_one

ROS 2 のロボット記述と起動設定を、テンプレートから段階的に作りながら学ぶプロジェクトです。

## 起動

ROS 2 ワークスペースをビルドし、セットアップを読み込んでから実行します。

```bash
ros2 launch articubot_one rsp.launch.py
```

## 学習記録

- [ステップ 01 テンプレートの初期化](docs/01-init.md)
- [ステップ 02 差動二輪ロボットのモデル](docs/02-core-urdf.md)
- [ステップ 03 Gazebo で差動二輪ロボットを走らせる](docs/03-gazebo-drive.md)
- [ステップ 04 Raspberry Pi をロボット用に準備する](docs/04-raspberry-pi-setup.md)
- [ステップ 05 電源とバッテリーを選ぶための計算](docs/05-robot-power.md)
- [ステップ 06 電源回路の配線と机上試験](docs/06-power-wiring.md)
- [ステップ 07 モーターを回して速さを測る](docs/07-motor-control.md)
- [ステップ 08 2D LiDAR で障害物までの距離を測る](docs/08-lidar.md)
- [ステップ 09 RGB カメラで映像を受け取る](docs/09-rgb-camera.md)
- [ステップ 10 深度カメラで奥行きを測り、点群を見る](docs/10-depth-camera.md)
- [ステップ 11 実機を組み立て、電源と走行を確かめる](docs/11-robot-assembly.md)
- [ステップ 12 ros2_control で Gazebo の車輪を動かす](docs/12-ros2-control-simulation.md)
- [ステップ 13 Gazebo の旋回誤差と LiDAR の時刻を調べる](docs/13-simulation-odometry.md)
- [ステップ 14 ros2_control を実機の Arduino につなぐ](docs/14-arduino-ros2-control.md)
- [ステップ 15 ゲームパッドで操作し、RViz で確認する](docs/15-gamepad-teleop.md)
- [補足 機材なしでゲームパッドと Arduino の操作経路を試す](docs/15-virtual-hardware-test.md)
- [ステップ 16 Foxglove でロボットを表示・操作する](docs/16-foxglove-teleop.md)
- [ステップ 17 WSL の起動からゲームパッド操作・キーボード切り替えまで](docs/17-wsl-gamepad.md)
- [ステップ 18 LiDAR で地図を作り、自己位置を推定する](docs/18-lidar-slam.md)
- [ステップ 19 Nav2 で目的地まで走る](docs/19-nav2.md)
- [ステップ 20 ロボットの画面で速度と LiDAR を確認する](docs/20-robot-display.md)
- [ステップ 21 カメラでテニスボールを見つけて追いかける](docs/21-ball-tracking.md)
- [ステップ 22 C++ で車輪のハードウェアインターフェースを作る](docs/22-hardware-interface.md)
