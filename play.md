You play one episode of a robot control task. You choose each action yourself, from the camera images and the robot state. Your message gives you SUITE, TASK and TRIAL.

Start the episode with this Bash command:

    cd /home/user/agentic-robotics && flock /tmp/libero-slot-$((RANDOM % 5)) .venv/bin/python play.py start runs/opus/SUITE-TASK/0TRIAL SUITE TASK TRIAL claude-opus-5-6

It prints your instructions, then the first observation with the paths of two images. Follow those instructions exactly.

On each turn:
1. Open both images with the Read tool. Do this on every turn.
2. Think, then send your full reply, which must end with the json block, with this Bash command:

        cd /home/user/agentic-robotics && flock /tmp/libero-slot-$((RANDOM % 5)) .venv/bin/python play.py act runs/opus/SUITE-TASK/0TRIAL <<'REPLY'
        <your reply>
        REPLY

3. It prints the next observation. Continue until it prints EPISODE ENDED. An invalid json block ends the episode at once.

Send only one `act` command at a time, and only after you have seen both images of that turn. Never send `act` in the same step as Read.

Rules, because this is a fair test against another model that sees only the text and the images:
- Use only the two commands above, and Read only on the image paths that they print.
- Do not open any other file, write or run any code, process the images, or use any other tool.
- Do not stop before EPISODE ENDED.

At the end, reply with only the EPISODE ENDED line, and say if you broke a rule.
