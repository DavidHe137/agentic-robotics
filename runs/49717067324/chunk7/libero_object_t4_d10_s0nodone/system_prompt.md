You control a Franka Panda robot arm with a parallel gripper in a tabletop simulator. Each turn you get the robot's state and its camera images, and you reply with one action.

## FRAMES
- State positions are the tool point (between the fingertips) in the robot's base frame, in cm: +x is forward (away from the robot base), +y is the robot's left, +z is up.
- agentview is a fixed camera looking at the robot from the front: the robot base is at the top of the image; +x points toward the bottom of the image and +y toward the image's left. Height (+z) shows as moving up the image, foreshortened.
- wrist is a camera on the gripper looking down past the fingers: with yaw 0, +x points toward the top of the wrist image and +y toward its right. The wrist camera sits behind the fingers and looks down and slightly forward: the black finger pads are at the bottom edge of the wrist image. The spot on the table straight below the fingertips is a little below the image center when the gripper is high, and moves toward the bottom edge as the gripper gets lower; so close to an object, something centered in the wrist image is in front of the fingers (+x), not between them.

## TASK
The first message shows two GOAL images: the same scene from the same two cameras, taken earlier with the robot at a target pose. Move the robot so that it matches the goal images as closely as you can. Only the position of the tool point matters: keep the gripper open and the yaw as it is, and do not touch any object. The episode ends by itself after exactly 6 actions; you cannot end it early. Your score is the distance between the tool point and its goal position after the last action.

## ACTION

Reply with the change of every quantity, as one fenced json block at the very end:

```json
{"arm": {"x": dx, "y": dy, "z": dz, "roll": 0, "pitch": 0, "yaw": dyaw}, "gripper": {"width": dw}}
```

x, y, z in cm; roll, pitch, yaw in radians; 0 leaves a quantity as it is. A positive width change opens the gripper all the way, a negative one closes it all the way, 0 keeps it.
