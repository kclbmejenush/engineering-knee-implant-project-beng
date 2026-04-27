# Knee Implant Sensor Project — Dissertation Code

**Engineering and Evaluating a Sensor-Integrated Knee Implant for Early Detection of Mechanical Failure**

This is the code repo for my final year engineering dissertation. The project looks at whether you can embed force sensing into a knee implant and use that data to catch mechanical failure before it becomes a serious problem. I built a test rig using a 6-DOF robot arm to apply repeatable compressive loads to an implant mock-up, with two different force sensors logging what's happening at the joint.

---

## What's in here

Everything I wrote or modified during the project sits in three folders. Nothing is bundled from third-party SDKs — just my own scripts plus the Bota sensor config file I had to tweak to get serial comms working.

```
knee-implant-project/
│
├── arduino/
│   └── hsfpar003a_force_sensor/
│       └── hsfpar003a_force_sensor.ino   ← my Arduino firmware for the HSFPAR003A sensor
│
├── xarm_control/
│   ├── 1001_move_line_z_loading.py       ← xArm loading script I modified for Z-axis cycles
│   └── XARM_SDK_INSTALL.txt              ← how to get the xArm SDK installed
│
├── bota_sensor/
│   ├── read_sensordata.py                ← reads live F/T data from the Bota and saves to Excel
│   ├── solve_data.py                     ← my post-processing script — filters, plots, detects events
│   └── bota_driver_config/
│       └── Bota_Binary.json              ← sensor config (binary serial mode, modified COM port)
│
├── requirements.txt
├── .gitignore
└── README.md
```

---

## How the test rig works

I'm using three bits of hardware together:

**HSFPAR003A** — a small piezoresistive force sensor I wired up to an ADS1115 ADC and an Arduino. It reads compressive load at the implant surface and streams it over serial as raw millivolts, delta millivolts, and calculated Newtons.

**Bota SensOne** — a 6-axis force/torque sensor I had on loan from the lab. This one connects to the PC over serial in binary mode and gives me Fx, Fy, Fz plus torques and IMU data at 100 Hz. The `read_sensordata.py` script logs everything to a timestamped Excel file.

**xArm 6-DOF robot** — I'm using this to push down on the implant in controlled Z-axis cycles. The original SDK example does XY sweeps across a workspace, so I stripped that out and replaced it with a simple down-hold-up loop I can tune per test session.

The rough workflow is: start the Bota logging, run the xArm loading script, then run `solve_data.py` on the resulting Excel file to see the force curves and flag any anomalies.

---

## Hardware wiring

### HSFPAR003A (Arduino)
- Sensor output goes into the **ADS1115** on pins A0/A1 in differential mode
- ADS1115 → Arduino via I²C (SDA/SCL)
- Running the sensor at **3.3 V** — the datasheet sensitivity at this supply works out to about 6.6 mV/N
- Gain set to **GAIN_SIXTEEN** (±0.256 V full scale) to get the most resolution out of that tiny signal range
- Arduino connected to PC over USB at **115200 baud**

### Bota SensOne
- USB-to-serial adapter (RS422) into the PC
- Config is in `bota_sensor/bota_driver_config/Bota_Binary.json` — you'll need to change the COM port in there to match whatever port Windows assigns it on your machine (mine was COM4)

### xArm
- Ethernet cable directly to my laptop, static IP set to **192.168.0.220** on the robot side
- My PC needs to be on the same subnet — I set mine to 192.168.0.100
- The SDK connects over TCP port 18333

---

## Getting set up

### Python (for the xArm and Bota scripts)

```bash
# clone the repo
git clone https://github.com/YOUR_USERNAME/knee-implant-project.git
cd knee-implant-project

# make a virtual environment — saves a lot of headaches
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Mac/Linux

# install dependencies
pip install -r requirements.txt

# xArm SDK isn't on PyPI so install it from GitHub directly
pip install git+https://github.com/xArm-Developer/xArm-Python-SDK.git
```

### Arduino

1. Open **Arduino IDE**
2. Go to `Tools → Manage Libraries`, search for **Adafruit ADS1X15** and install it
3. Open `arduino/hsfpar003a_force_sensor/hsfpar003a_force_sensor.ino`
4. Pick your board and COM port, hit **Upload**
5. Open Serial Monitor at **115200 baud** — you should see a `Raw_mV,Delta_mV,Force_N` header then data lines coming through. The first ~2 seconds it's doing the zero calibration so don't touch it yet.

---

## Running a test

### 1. Start the Bota logger first

```bash
cd bota_sensor
python read_sensordata.py
```

This records up to 100 seconds at 100 Hz and saves a file like `bota_log_20260319_135221.xlsx` in the same folder. If I need to stop it early I just hit **Ctrl+C** — it catches the interrupt and writes whatever it's got before exiting.

### 2. Run the xArm loading protocol

```bash
cd xarm_control
python 1001_move_line_z_loading.py
```

The robot goes home first, reads its current position, then runs through **5 Z-axis push cycles** — 20 mm down at 50 mm/s, holds for 2 seconds, comes back up. The variables at the top of the file (`Z_PUSH_MM`, `N_CYCLES`, `SPEED_MM_S`, `HOLD_SECS`) are the ones I change between test sessions depending on the load I'm trying to simulate.

**Keep the workspace clear before running this — the robot will move without any further prompts.**

### 3. Process the data

```bash
cd bota_sensor
python solve_data.py
```

Change `FILE_PATH` at the top to point at your Excel or CSV file. It'll low-pass filter the three force axes, compute the resultant, show me where contact was detected based on a force threshold, and plot the force derivative which is what I'm using to flag mechanical events.

---

## What I changed vs the original SDKs

| File | Starting point | What I actually changed |
|---|---|---|
| `xarm_control/1001_move_line_z_loading.py` | xArm SDK `1001-move_line.py` | Hardcoded the IP so it doesn't ask for input every time, added `do_not_open=True` + explicit `connect()`, swapped out the XY sweep for a Z-axis down/hold/up loop, added `clean_error()` and `clean_warn()` on init, added cycle count and hold time variables at the top |
| `bota_sensor/read_sensordata.py` | Bota SDK `example3_read_from_buffer_printings.py` | Added a `records` list that stores every frame, exports to a timestamped `.xlsx` at the end using pandas, added a SIGINT handler so Ctrl+C still saves the data |
| `bota_sensor/solve_data.py` | Written from scratch | Loads CSV or Excel, interpolates missing values, runs a Butterworth low-pass filter on each force axis, computes resultant force, calculates dF/dt for event detection, plots everything with matplotlib |
| `arduino/.../hsfpar003a_force_sensor.ino` | Written from scratch | Reads differential voltage from the ADS1115, does a 200-sample zero calibration on boot, averages 10 samples per reading to reduce noise, outputs CSV-formatted lines to serial |

---

## Parameters I tweak between tests

**xArm loading script**

| Variable | My default | What it does |
|---|---|---|
| `ip` | `192.168.0.220` | robot IP — change if yours is different |
| `Z_PUSH_MM` | `20` | how far down the robot pushes (mm) |
| `SPEED_MM_S` | `50` | speed of the push — keep this low near contact |
| `HOLD_SECS` | `2` | how long it dwells at full load |
| `N_CYCLES` | `5` | number of load/unload cycles per run |

**Bota logger**

| Variable | My default | What it does |
|---|---|---|
| `EXAMPLE_DURATION` | `100.0` | max recording time in seconds |
| `READING_FREQUENCY` | `100.0` | polling rate — match to sensor sample rate |

**Data analysis**

| Variable | My default | What it does |
|---|---|---|
| `FILE_PATH` | `Botanewnew.csv` | path to the log file I want to process |
| `CUTOFF_FREQ` | `5` Hz | low-pass filter cutoff |
| `FS` | `100` Hz | sample rate of the input data |
| `CONTACT_THRESHOLD` | `1.5` N | force level I treat as "in contact" |

---

## Dependencies

| Library | Version | What it's for |
|---|---|---|
| `bota_driver` | ≥1.1.6 | Bota SensOne driver (Windows only, binary wheel) |
| `pandas` | ≥2.0 | writing the Excel logs |
| `numpy` | ≥1.24 | array maths in the analysis script |
| `scipy` | ≥1.10 | Butterworth filter |
| `matplotlib` | ≥3.7 | plotting |
| `openpyxl` | ≥3.1 | needed by pandas to actually write `.xlsx` |
| xArm-Python-SDK | latest | robot control — install from GitHub (see above) |
| Adafruit ADS1X15 | Arduino lib | ADC driver for the force sensor sketch |

---

## A few things worth knowing before you run anything

- The HSFPAR003A sketch zeroes itself on boot using 200 samples — don't put any load on it for the first couple of seconds or your calibration will be off for the whole session.
- The Bota sensor gets tared automatically at the start of `read_sensordata.py`. If you skip that or rerun mid-session without restarting the script, the baseline will drift.
- I keep `SPEED_MM_S` at 50 or below whenever the robot is anywhere near the sensor. The force cell has a 200 N limit and the robot can hit that surprisingly fast if you're not careful.
- Always let the xArm go home (`move_gohome`) before disconnecting — if you kill the script mid-cycle the robot stays where it is and the next run will try to move from a weird starting position.

---

## About

Final year dissertation — Engineering.  
*Engineering and Evaluating a Sensor-Integrated Knee Implant for Early Detection of Mechanical Failure*
