import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import butter, filtfilt

# =========================
# 参数设置（你可以调）
# =========================
FILE_PATH = "Botanewnew.csv"  # 或 CSV
BASELINE_SAMPLES = 100
CUTOFF_FREQ = 5       # Hz
FS = 100              # 采样频率（根据你的ROS设置）
CONTACT_THRESHOLD = 1.5  # N

# =========================
# 读取数据
# =========================
def load_data(path):
    if path.endswith(".csv"):
        df = pd.read_csv(path)
    else:
        df = pd.read_excel(path)

    # 排序（如果有时间列）
    time_cols = [c for c in df.columns if 'time' in c.lower()]
    if time_cols:
        df = df.sort_values(time_cols[0])

    return df


# =========================
# 插值
# =========================
def interpolate_data(df):
    return df.interpolate(method='linear')


# =========================
# 自动找力列
# =========================
def get_force_columns(df):
    cols = df.columns

    Fx = [c for c in cols if 'force' in c.lower() and 'x' in c.lower()][0]
    Fy = [c for c in cols if 'force' in c.lower() and 'y' in c.lower()][0]
    Fz = [c for c in cols if 'force' in c.lower() and 'z' in c.lower()][0]

    return df[Fx], df[Fy], df[Fz]


# =========================
# 去 bias
# =========================
def remove_bias(Fx, Fy, Fz, n):
    Fx_bias = Fx.iloc[:n].mean()
    Fy_bias = Fy.iloc[:n].mean()
    Fz_bias = Fz.iloc[:n].mean()

    print("\n=== Bias ===")
    print(f"Fx_bias = {Fx_bias:.3f}")
    print(f"Fy_bias = {Fy_bias:.3f}")
    print(f"Fz_bias = {Fz_bias:.3f}")

    return Fx - Fx_bias, Fy - Fy_bias, Fz - Fz_bias


# =========================
# 低通滤波
# =========================
def lowpass(data, cutoff, fs):
    b, a = butter(2, cutoff/(fs/2))
    return filtfilt(b, a, data)


# =========================
# 主流程
# =========================
def process(file_path):
    df = load_data(file_path)
    df = interpolate_data(df)

    Fx, Fy, Fz = get_force_columns(df)

    # 去bias
    #Fx_c, Fy_c, Fz_c = remove_bias(Fx, Fy, Fz, BASELINE_SAMPLES)

    # 滤波
    Fx_f = lowpass(Fx, CUTOFF_FREQ, FS)
    Fy_f = lowpass(Fy, CUTOFF_FREQ, FS)
    Fz_f = lowpass(Fz, CUTOFF_FREQ, FS)

    # 合力
    F_total = np.sqrt(Fx_f**2 + Fy_f**2 + Fz_f**2)

    # 力变化率
    dF = np.gradient(F_total)

    # 接触检测
    contact = F_total > CONTACT_THRESHOLD

    print("\n=== Force Stats ===")
    print(f"Mean force: {F_total.mean():.3f} N")
    print(f"Max force: {F_total.max():.3f} N")

    # =========================
    # 可视化
    # =========================
    plt.figure()
    plt.plot(F_total, label='Total Force')
    plt.plot(contact * F_total.max(), '--', label='Contact')
    plt.title("Force & Contact Detection")
    plt.xlabel("Sample")
    plt.ylabel("Force (N)")
    plt.legend()
    plt.grid()

    plt.figure()
    plt.plot(dF, label='dF/dt')
    plt.title("Force Derivative (Event Detection)")
    plt.xlabel("Sample")
    plt.ylabel("dF")
    plt.legend()
    plt.grid()

    plt.show()


# =========================
# 运行
# =========================
if __name__ == "__main__":
    process(FILE_PATH)