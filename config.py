# config.py - shared settings for the fruit grader demo
PLC_IP = "127.0.0.1"      # your PC's IP if 127.0.0.1 is refused
PLC_PORT = 502            # 5020 when using mock_plc.py

# Holding registers (Python writes, PLC reads)
HR_FRUIT_SEQ = 0          # +1 for every graded apple
HR_GRADE = 1              # 1 Premium, 2 Standard, 3 Reject
HR_CAM_POS = 2            # belt position (mm) when the apple was at the camera

# Input registers (PLC writes, Python reads), read as one block of 7
IR_BELT_POS = 0           # belt position in mm, wraps at 65536
IR_DIVERTERS = 1          # bit0 = lane 1, bit1 = lane 2, bit2 = lane 3
IR_ACK_SEQ = 2            # last FruitSeq the PLC accepted
IR_STATUS = 3             # bit0 = running, bit1 = fault (e-stop)
IR_COUNTS = 4             # 4, 5, 6 = Premium, Standard, Reject counts
IR_BLOCK_LEN = 7

# Belt layout in mm (1 mm = 1 pixel on screen). Must match the PLC constants.
CAMERA_X = 250
OUTLET_X = {1: 500, 2: 700, 3: 900}   # PLC: LANE_DIST = outlet - camera = 250, 450, 650
