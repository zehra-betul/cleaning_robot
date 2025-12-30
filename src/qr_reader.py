#!/usr/bin/env python3
import rospy
import cv2
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
from std_msgs.msg import String


class QRReader:
    def __init__(self):
        rospy.init_node("qr_reader")

        self.bridge = CvBridge()
        self.detector = cv2.QRCodeDetector()

        self.last_qr = None
        self.pub = rospy.Publisher("/qr_data", String, queue_size=10)

        rospy.Subscriber(
            "/camera/rgb/image_raw",
            Image,
            self.image_callback,
            queue_size=1
        )

        rospy.loginfo("QR Reader started")

    def image_callback(self, msg):
        try:
            frame = self.bridge.imgmsg_to_cv2(msg, "bgr8")
        except Exception:
            return

        try:
            data, bbox, _ = self.detector.detectAndDecode(frame)
        except cv2.error:
            return

        if not data:
            return

        if data != self.last_qr:
            rospy.loginfo(f"QR FOUND: {data}")
            self.pub.publish(data)
            self.last_qr = data


if __name__ == "__main__":
    QRReader()
    rospy.spin()

