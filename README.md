# Fruit Grader: Python vision + CODESYS soft PLC

A miniature apple-grading line on one PC. Python and OpenCV grade apple photos on a simulated conveyor. A CODESYS soft PLC tracks every apple along the belt and fires the right diverter, talking to Python over Modbus TCP. A CODESYS HMI shows the line and lets an operator start, stop, reset and E-stop it.

**Demo video:** 

https://github.com/user-attachments/assets/f9abef01-c431-451f-9ba7-bce1a1e0c287



![Conveyor running on the CODESYS PLC](docs/conveyor.png)
![CODESYS HMI](docs/hmi.png)

## How it works

```mermaid
flowchart LR
    PY["<b>Python</b><br/>Pygame conveyor<br/>+ OpenCV grader"]
    PLC["<b>CODESYS soft PLC</b><br/>belt encoder<br/>lane FIFOs, diverters"]
    HMI["<b>HMI</b><br/>CODESYS<br/>visualisation"]
    PY <-->|"Modbus TCP"| PLC
    PLC <-->|"GVL_IO"| HMI
```

Python sends each apple's sequence number, grade and camera position. The PLC sends back belt position, diverter bits, an acknowledgement, status and counts (see the register map below). The HMI reads and writes the PLC's global variables directly.

1. **Belt:** the PLC runs a virtual encoder (belt position in mm, 10 ms cycle). Python draws every apple from that position, so the picture and the PLC's tracking can never drift apart.
2. **Camera:** when an apple reaches the camera box, Python crops it from the screen and `grader.py` measures it in HSV colour space.
3. **Handshake:** Python sends `[sequence number, grade, camera position]` in one Modbus write. The PLC acts when the sequence number changes and echoes it back, so no apple is lost or counted twice.
4. **Tracking:** the PLC queues the apple in a FIFO for its outlet (`FB_LaneFifo`), holding the belt position where it will arrive.
5. **Diverter:** when the belt reaches that position, the PLC fires a 300 ms pulse. Python sees the diverter bit and drops the apple into its chute.

## Grading rules

| Grade | Rule |
|---|---|
| 3 Reject | Area < 3500 px², or any rot check fails: defect > 0.08, blemish > 0.15, dull brown > 0.15, texture > 7.5, orange > 0.60 |
| 1 Premium | Red ≥ 0.75, area ≥ 4700 px² and blemish ≤ 0.06 |
| 2 Standard | Everything else |

Tuned on 30 photos (10 fresh, 10 part-green, 10 rotten); all 30 grade as intended at full size. The thresholds are hand-tuned to this small set, so new images may need retuning.

## Repository layout

| Path | What it does |
|---|---|
| `config.py` | Register map and belt layout shared by all scripts |
| `link_test.py` | Checks Python can read and write the PLC's Modbus registers |
| `prepare_images.py` | Cuts apples out of photos in `images/raw` into sprites in `images/sprites` |
| `grader.py` | Measures one apple image and returns grade 1, 2 or 3 |
| `test_grader.py` | Prints every measurement for every sprite at 60, 80 and 100 px |
| `conveyor.py` | The Pygame conveyor, camera, grading and Modbus link |
| `mock_plc.py` | A small PLC simulator for running the Python side without CODESYS |
| `plc/GVL_IO.st` | Global variables shared by the PLC code, Modbus mapping and HMI |
| `plc/FB_LaneFifo.st` | Ring-buffer FIFO, one per outlet (methods Push, Due, Pop, Clear) |
| `plc/PLC_PRG.st` | Main PLC program: belt encoder, handshake, diverters, statistics |

## Modbus register map

| Address | Area | Written by | Meaning |
|---|---|---|---|
| 0 | Holding | Python | Sequence number, +1 per graded apple |
| 1 | Holding | Python | Grade: 1 Premium, 2 Standard, 3 Reject |
| 2 | Holding | Python | Belt position (mm) when the apple was under the camera |
| 0 | Input | PLC | Belt position in mm, wraps at 65536 |
| 1 | Input | PLC | Diverter bits: bit 0 = lane 1, bit 1 = lane 2, bit 2 = lane 3 |
| 2 | Input | PLC | Last sequence number accepted (acknowledgement) |
| 3 | Input | PLC | Status bits: bit 0 = running, bit 1 = fault |
| 4–6 | Input | PLC | Counts: Premium, Standard, Reject |

## Running it

**Python side** (Windows, macOS or Linux):

```
pip install -r requirements.txt
python prepare_images.py      # once, after adding photos to images/raw (see Image credits)
python test_grader.py         # optional: check the grades
python conveyor.py            # the demo
```

**PLC side** (Windows): CODESYS V3.5 with CODESYS Control Win SL. Add an Ethernet adapter and a Modbus TCP Server device (10 holding, 10 input registers, port 502), map them to `GVL_IO.awHolding` and `GVL_IO.awInput`, set MainTask to 10 ms, and paste in the code from `plc/`. Without a licence the soft PLC runs for 2 hours in demo mode.

**Without CODESYS:** run `python mock_plc.py` and set `PLC_PORT = 5020` in `config.py`. The mock runs the same tracking logic as `PLC_PRG`.

## My role, and how this was built

This project was built with AI assistance. Claude (Anthropic) wrote most of the Python and PLC code from my brief, and I directed and integrated it. My part:

- defined the project and its goal: a demo of a fruit grading line like the ones MAF-RODA builds;
- sourced and organised the 30 test photos;
- installed and configured CODESYS, the soft PLC, the Ethernet adapter and the Modbus TCP server, and mapped the registers;
- built the HMI in CODESYS visualisation;
- tested the whole chain end to end on the soft PLC, and debugged setup problems along the way;
- reviewed the grades and found faults, including rotten apples graded Premium and a leaf skewing one apple's size, then had the rules reworked and set the final thresholds myself;
- worked through every line of the code so I can explain how it works.

## Limitations and next steps

- Grading thresholds are hand-tuned on 30 images. A production grader would train a classifier on thousands.
- The belt encoder is simulated. Next would be a real encoder input, a camera, and an Arduino or PLC output driving a physical diverter.
- Size is simulated by scaling the photos, so area is in screen pixels, not millimetres.

## Image credits

Apple photos come from the Kaggle dataset [Fruits fresh and rotten for classification](https://www.kaggle.com/datasets/sriramr/fruits-fresh-and-rotten-for-classification) by Sriram Reddy Kalluri. Its licence is listed as "Unknown", so the photos are not included in this repository. To run the project, download the dataset, copy about 10 fresh, 10 part-green and 10 rotten apple photos into `images/raw`, and run `python prepare_images.py`.
