# Open-vocabulary object mapping & search (ROSbot, Gazebo)

## **Outline**

Master's thesis project (Warsaw University of Technology, Automation and Robotics).
A wheeled robot (Husarion ROSbot) in Gazebo builds a map with RTAB-Map while an object layer
(own C++ nodes) lifts detector masks to 3D and keeps an object map. A query ("find the backpack")
is resolved against that map; the robot navigates with Nav2.



# **Current status** 
Simulation, RTAB-Map and Nav2 run from one launch file. The detector and the object layer are not implemented yet.

## **Sensor pipeline** 

![Sensor pipeline](images/sensor_pipeline.png)

## Object layer creation pipeline

1. **Open-set detection & segmentation** An image tagger (e.g. RAM++) proposes object
   tags for each RGB frame; Grounding DINO detects them and SAM produces instance masks.
   The tag list can be replaced by a fixed prompt if only specific categories should be
   mapped. Each object stores a fine label, a CLIP embedding, and a loose category.

2. **Lifting to 3D** Masks are projected onto the point cloud to segment objects.
   New detections are associated with existing objects (3D overlap + semantic similarity).
   A VLM, running in a slower loop on top of the mapping loop, verifies labels
   and assigns coarse categories (e.g. sneakers, boots, sandals → *shoes*), while the fine
   label is kept for user's query.

3. **Anchoring** Each object is stored relative to the nearest RTAB-Map node, so it
   follows graph optimization after loop closures. Objects ares tored as segmented point clouds.

4. **Region layer.** Objects are grouped into *regions*: semantically coherent areas
   such as a bus stop (stop, bench, bin), a car park, or a room. Unlike room-only
   segmentation, regions also cover open environments. 
   
   Grouping combines:
   * a geometric constraint: objects can share a region only if they are connected
     through free space with a small geodesic/Euclidean distance ratio (walls split regions);
   * a semantic proposal: a VLM names the area in view; region hypotheses accumulate
     label votes across frames and merge when they overlap in 3D.
     
   This gives an object–region–map hierarchy, similar to the hierarchical 3D scene graphs
   of Hydra and the task-driven regions of Clio.

## Navigation & object search pipeline

1. An LLM parses the user query (e.g. *"Find me shoes to wear to tonight's prom"*) into a
   target category plus attributes (*shoes*, formal).
2. The object graph is filtered by category and ranked by embedding/attribute relevance,
   giving an ordered list of candidate goals.
3. If no candidate matches, the LLM picks the regions most likely to contain the object,
   and the robot explores the most promising frontier (VLM-scored, cf. VLFM).

## Requirements
- Ubuntu 24.04, ROS 2 Jazzy, Gazebo Harmonic
- `python3-vcstool`, `python3-rosdep`, `python3-colcon-common-extensions`
- NVIDIA GPU with a working driver (`nvidia-smi`) is recommended for Gazebo rendering and needed later for the detector
- Internet connection on the first sim run: Gazebo downloads furniture models from Fuel into `~/.gz/fuel`

## Setup
This repo contains only my own packages (`src/obj_*`). The Husarion ROSbot packages are fetched at
pinned commits from `thesis.repos`.

```bash
git clone <this repo> masters_ws && cd masters_ws
vcs import src < thesis.repos
sudo rosdep init            # only once per machine
rosdep update --rosdistro jazzy
rosdep install --from-paths src --ignore-src -y
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --packages-up-to obj_bringup --cmake-args -DCMAKE_BUILD_TYPE=Release  # optimization flagg
source install/setup.bash
```

## Run
```bash
ros2 launch obj_bringup sim.launch.py
```
Starts Gazebo with the ROSbot in the Husarion office world, RViz, RTAB-Map and Nav2.
Send a goal with **2D Goal Pose** in RViz.

| argument | default | meaning |
|---|---|---|
| `gz_gui` | true | Gazebo window. `false` = server only, sensors still render |
| `rviz` | true | run RViz |
| `rtabmap` | true | run RTAB-Map SLAM |
| `rtabmap_viz` | false |run RTAB-Map's own GUI |
| `nav2` | true | run Nav2 (needs RTAB-Map for `/map`) |
| `gz_world` | `worlds/husarion_office.sdf` | absolute `.sdf` path, or a name from `husarion_gz_worlds` |
| `config_dir` | `config/rosbot` | robot config dir, see [What is in `src/obj_bringup`](#what-is-in-srcobj_bringup) |
| `robot_model`, `configuration` | `rosbot`, `custom` | Husarion model and sensor set |

Example: `ros2 launch obj_bringup sim.launch.py gz_gui:=false nav2:=false`

Each part also runs alone: `ros2 launch obj_bringup rtabmap.launch.py` / `nav2.launch.py`.
RTAB-Map starts from a fresh database each time (`delete_db:=false` to keep it).

## What is in `src/obj_bringup`
- `launch/sim.launch.py` - whole stack with flags; `rtabmap.launch.py`, `nav2.launch.py` - single parts
- `config/rtabmap.yaml`, `config/nav2_params.yaml` - RTAB-Map and Nav2 parameters
  (Nav2: RPP controller, Navfn planner, no AMCL/map_server because RTAB-Map owns `/map` and `map->odom`)
- `config/rosbot/` - several separate Husarion config files, passed to the sim as `config_dir`
  (Husarion's launch files read all of them from that one folder):
  - `rosbot_description/config/rosbot/custom.yaml` - sensor set (LDR03 lidar + CAM01 camera), the one edited file
  - `rosbot_description/config/tf_namespace_bridge.yaml`
  - `rosbot_controller/config/rosbot/controllers.yaml` - drive controller and velocity mux
  - `rosbot_gazebo/config/{gz_bridge,rosbot_bridge}.yaml` - Gazebo <-> ROS topic bridges
  - `rosbot_localization/config/config.yaml` - EKF (wheel odometry + IMU)
  - `rosbot_joy/config/config.yaml` - copies of Husarion's files at the pinned `rosbot_ros` commit, generated with Husarion's
  `create_config_dir` tool (package `rosbot_utils`). To regenerate them or to see what else it offers,
  see the Husarion repo: https://github.com/husarion/rosbot_ros
- `worlds/husarion_office.sdf` - Husarion office

Velocity path: Nav2 `Twist` → `/nav2/cmd_vel` → `twist_stamper` → `/autonomous/cmd_vel` → the ROSbot's
`twist_mux_controller` (inside Gazebo; priorities manual 100 > autonomous 10).

## Conventions
- `obj_bringup` (launch/config) is Python. Everything from the detector interface onward (mask → 3D,
  association, object layer, query) is C++ (`ament_cmake`, rclcpp), in packages prefixed `obj_`.
- `use_sim_time: true` everywhere in simulation; no hardcoded topic names (launch args / remaps).

## To Do
* Dockerfile + compose for a reproducible run environment
* Object detector 
* Object layer
* Console query
* Frontier search
* Custom Blender world
* Experiments
