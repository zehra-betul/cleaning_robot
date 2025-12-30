#!/usr/bin/env python3
import rospy
import actionlib
import yaml
import os
from enum import Enum
from move_base_msgs.msg import MoveBaseAction, MoveBaseGoal
from actionlib_msgs.msg import GoalStatus
from tf.transformations import quaternion_from_euler
from std_msgs.msg import String


class State(Enum):
    INIT = 0
    GO_TO_ENTRY = 1
    QR_VERIFY = 2
    CLEANING = 3
    REPORT = 4
    FINISH = 5


class TaskManager:
    def __init__(self):
        rospy.init_node("task_manager")

        rospy.loginfo("Task Manager started")

        self.client = actionlib.SimpleActionClient("move_base", MoveBaseAction)
        self.client.wait_for_server()

        self.current_qr = None
        rospy.Subscriber("/qr_data", String, self.qr_callback)

        self.report_pub = rospy.Publisher("/cleaning_report", String, queue_size=10)
        self.report_log = []

        self.load_mission()

        rospy.sleep(1.0)
        self.run()

    def load_mission(self):
        self.room_order = rospy.get_param("/rooms")

        self.mission = {}
        for room in self.room_order:
            self.mission[room] = rospy.get_param(f"/{room}")

        rospy.loginfo(f"Mission loaded from ROS params: {self.room_order}")

    def qr_callback(self, msg):
        self.current_qr = msg.data
        rospy.loginfo_throttle(2.0, f"Qr received : {self.current_qr}")

    def run(self):
        for room in self.room_order:
            rospy.loginfo(f"\nROOM: {room} ")

            self.current_room = room
            self.room_data = self.mission[room]
            self.room_result = "UNKNOWN"

            self.state = State.GO_TO_ENTRY
            self.room_start_time = rospy.Time.now()

            while self.state != State.REPORT and not rospy.is_shutdown():
                self.step()

            self.publish_report(room, self.room_result)

        self.state = State.FINISH
        self.save_report()
        rospy.loginfo("*****ALL ROOMS COMPLETED*****")

    def step(self):
        if (rospy.Time.now() - self.room_start_time).to_sec() > 90:
            rospy.logwarn("ROOM TIMEOUT")
            self.room_result = "SKIPPED"
            self.state = State.REPORT
            return

        if self.state == State.GO_TO_ENTRY:
            rospy.loginfo("-->Going to room entry")
            ok = self.go_to_goal(**self.room_data["entry_goal"])
            if ok:
                self.state = State.QR_VERIFY
            else:
                self.room_result = "FAIL"
                self.state = State.REPORT

        elif self.state == State.QR_VERIFY:
            rospy.loginfo("QR VERIFICATION")
            if self.wait_for_qr(self.room_data["qr_expected"]):
                self.state = State.CLEANING
            else:
                self.room_result = "SKIPPED"
                self.state = State.REPORT

        elif self.state == State.CLEANING:
            rospy.loginfo("Cleaning started")
            for goal in self.room_data["cleaning_goals"]:
                if not self.go_to_goal(**goal):
                    self.room_result = "FAIL"
                    self.state = State.REPORT
                    return
            self.room_result = "SUCCESS"
            self.state = State.REPORT

    def wait_for_qr(self, expected, timeout=10.0, retries=3):
        for i in range(retries):
            rospy.loginfo(f"QR TRY {i+1}/{retries}")
            start = rospy.Time.now()

            while (rospy.Time.now() - start).to_sec() < timeout:
                if self.current_qr == expected:
                    rospy.loginfo("Qr verified")
                    return True
                rospy.sleep(0.2)

            self.micro_adjust(0.25 if i % 2 == 0 else -0.25)

        rospy.logwarn("Qr verification failed...")
        return False

    def micro_adjust(self, dx):
        goal = MoveBaseGoal()
        goal.target_pose.header.frame_id = "base_link"
        goal.target_pose.header.stamp = rospy.Time.now()
        goal.target_pose.pose.position.x = dx
        goal.target_pose.pose.orientation.w = 1.0

        self.client.send_goal(goal)
        self.client.wait_for_result()

    def go_to_goal(self, x, y, yaw):
        goal = MoveBaseGoal()
        goal.target_pose.header.frame_id = "map"
        goal.target_pose.header.stamp = rospy.Time.now()

        goal.target_pose.pose.position.x = x
        goal.target_pose.pose.position.y = y

        q = quaternion_from_euler(0, 0, yaw)
        goal.target_pose.pose.orientation.x = q[0]
        goal.target_pose.pose.orientation.y = q[1]
        goal.target_pose.pose.orientation.z = q[2]
        goal.target_pose.pose.orientation.w = q[3]

        self.client.send_goal(goal)
        self.client.wait_for_result()

        return self.client.get_state() == GoalStatus.SUCCEEDED

    def publish_report(self, room, result):
        msg = f"{room}: {result}"
        rospy.loginfo(f"REPORT → {msg}")
        self.report_pub.publish(msg)
        self.report_log.append(msg)

    def save_report(self):
        pkg_path = os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))
        )
        report_dir = os.path.join(pkg_path, "reports")

        if not os.path.exists(report_dir):
            os.makedirs(report_dir)

        path = os.path.join(report_dir, "cleaning_report.txt")

        with open(path, "w") as f:
            for r in self.report_log:
                f.write(r + "\n")

        rospy.loginfo(f"Report saved.")



if __name__ == "__main__":
    TaskManager()
    rospy.spin()

