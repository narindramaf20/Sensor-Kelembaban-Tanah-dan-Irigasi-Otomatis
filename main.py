from machine import Pin, ADC
import time

# --- Konfigurasi ---
ADC_PIN = 34
PUMP_PIN = 25
BATAS_KERING = 40  # persentase

# ADC / sampling
ADC_SAMPLES = 5
SAMPLE_DELAY = 0.01  # detik antar sample
SENSOR_ATTEN = ADC.ATTN_11DB

# Kalibrasi (sesuaikan dengan pembacaan sensor nyata)
# nilai mentah ketika tanah sangat kering (lebih besar)
DRY_RAW = 3000
# nilai mentah ketika tanah sangat basah (lebih kecil)
WET_RAW = 1500

# Opsi relay: True jika relay aktif-high (pin=1 menyalakan),
# False jika relay aktif-low (pin=0 menyalakan)
RELAY_ACTIVE_HIGH = True

# Histeresis untuk mencegah pompa sering nyala/mati di sekitar ambang
HYSTERESIS = 5
ON_THRESHOLD = BATAS_KERING
OFF_THRESHOLD = BATAS_KERING + HYSTERESIS

print("=============================================")
print("Sistem IoT Penyiram Otomatis Lahan Aktif!")
print("=============================================")

# Inisialisasi sensor dan pompa
sensor_kelembaban = ADC(Pin(ADC_PIN))
try:
    sensor_kelembaban.width(ADC.WIDTH_12BIT)
except Exception:
    # Beberapa port MicroPython/board tidak punya width(), abaikan jika error
    pass
try:
    sensor_kelembaban.atten(SENSOR_ATTEN)
except Exception:
    # Beberapa build/board mungkin tidak mendukung atten(), abaikan jika error
    pass

pompa = Pin(PUMP_PIN, Pin.OUT)
try:
    # Pastikan pompa dalam keadaan MATI saat awal program
    pompa.value(0 if RELAY_ACTIVE_HIGH else 1)
except Exception:
    pass


def read_raw_avg(samples=ADC_SAMPLES):
    s = 0
    for _ in range(samples):
        s += sensor_kelembaban.read()
        time.sleep(SAMPLE_DELAY)
    return s / samples


def raw_to_percent(raw):
    # Map raw antara WET_RAW..DRY_RAW ke 100..0
    if DRY_RAW == WET_RAW:
        return 0.0
    pct = (DRY_RAW - raw) / (DRY_RAW - WET_RAW) * 100
    if pct < 0:
        pct = 0
    if pct > 100:
        pct = 100
    return pct


def set_pump(on):
    try:
        if RELAY_ACTIVE_HIGH:
            pompa.value(1 if on else 0)
        else:
            pompa.value(0 if on else 1)
    except Exception:
        # Jika ada kesalahan akses pin, jangan crash
        pass


def main_loop():
    pompa_menyala = False
    try:
        while True:
            nilai_mentah = read_raw_avg()
            persentase_kelembaban = raw_to_percent(nilai_mentah)

            print("Raw: {:.0f}, Kelembaban: {:.1f}%".format(nilai_mentah, persentase_kelembaban))

            if persentase_kelembaban < ON_THRESHOLD and not pompa_menyala:
                print("[AKSI] Lahan Kering! Pompa Air NYALA...")
                set_pump(True)
                pompa_menyala = True
            elif persentase_kelembaban >= OFF_THRESHOLD and pompa_menyala:
                print("[AKSI] Selesai menyiram, mematikan pompa.")
                set_pump(False)
                pompa_menyala = False
            else:
                if pompa_menyala:
                    print("[STATUS] Pompa masih menyala, menunggu kelembaban naik.")
                else:
                    print("[STATUS] Kelembaban Cukup. Lahan aman, pompa MATI.")

            print("")
            time.sleep(3)
    finally:
        set_pump(False)
        print('\nProgram berhenti; pompa dimatikan.')


if __name__ == '__main__':
    main_loop()