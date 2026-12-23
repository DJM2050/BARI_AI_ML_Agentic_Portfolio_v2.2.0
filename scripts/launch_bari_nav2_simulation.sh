#!/usr/bin/env bash
set -euo pipefail

ROS_DISTRO="${ROS_DISTRO:-lyrical}"
source "/opt/ros/$ROS_DISTRO/setup.bash"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
source "$ROOT/ros2_ws/install/setup.bash"

: "${BARI_PI_API_KEY:?Set BARI_PI_API_KEY before launching the simulation worker}"
export BARI_PI_SIMULATION_ONLY=1
export TURTLEBOT3_MODEL="${TURTLEBOT3_MODEL:-waffle}"
export BARI_PI_API_BASE_URL="${BARI_PI_API_BASE_URL:-http://127.0.0.1:8000}"

exec ros2 launch bari_pi_nav2_bridge bari_pi_nav2_simulation.launch.py \
  "headless:=${HEADLESS:-False}" \
  "api_base_url:=$BARI_PI_API_BASE_URL" \
  "robot_id:=${BARI_PI_ROBOT_ID:-bari-tb3-sim-01}"
