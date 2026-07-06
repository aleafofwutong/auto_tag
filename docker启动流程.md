```bash
sudo systemctl start docker
xhost +local:docker
cd ~/FoundationPose
sudo bash docker/run_container.sh
cd FoundationPose
python run_demo.py
python run_demo.py --mesh_file kfs_model.obj --test_scene_dir my_d455_dataset_1
```