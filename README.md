# Kullanılan Teknolojiler
- ROS1 Noetic
- TurtleBot3
- Gazebo
- SLAM (gmapping)
- Navigation (AMCL + move_base)
- QR Code Okuma (kamera tabanlı)

# Çalıştırma Komutları
roslaunch cleaning_robot house_with_qr.launch
roslaunch cleaning_robot house_nav.launch map_file:=/home/zehra/catkin_ws/src/cleaning_robot/maps/map.yaml
roslaunch cleaning_robot task_manager.launch 

# Süpürge Robotu / Oda Bazlı Temizlik ve QR Doğrulama
Bu projede TurtleBot3, Gazebo ev ortamında SLAM ile haritalama yaparak haritayı kaydeder,
kayıtlı harita üzerinde AMCL ile lokalize olur ve belirlenen odalara giderek QR kod ile
oda doğrulaması yaptıktan sonra temizlik turu gerçekleştirir.



