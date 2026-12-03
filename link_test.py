# link_test.py - Day 1: prove Python can talk to the CODESYS Modbus server
from pymodbus.client import ModbusTcpClient
from config import PLC_IP, PLC_PORT

client = ModbusTcpClient(PLC_IP, port=PLC_PORT)
if not client.connect():
    raise SystemExit(f"Could not connect to {PLC_IP}:{PLC_PORT} - is the PLC running?")

# Write three holding registers in one request: seq=1, grade=2, cam_pos=1234
w = client.write_registers(0, [1, 2, 1234])
print("write ok" if not w.isError() else f"write failed: {w}")

# The Day 1 test program copies holding registers 0-2 into input registers 0-2
r = client.read_input_registers(0, count=7)
print("input registers:", r.registers if not r.isError() else r)   # expect [1, 2, 1234, 0, 0, 0, 0]
client.close()
