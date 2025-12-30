import qrcode

rooms = ["KITCHEN", "LIVINGROOM", "BEDROOM", "NURSERY", "HALLWAY", "DININGROOM"]

for room in rooms:
    data = f"ROOM={room}"
    img = qrcode.make(data)
    img.save(f"{room}.png")
