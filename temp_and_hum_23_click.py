# Read SHT4x (SHT45) on BeagleBone Black via I2C using smbus2
# Assumes sensor address is 0x44 or 0x45 (ADDR pin selectable)

from smbus2 import SMBus, i2c_msg
import time

I2C_BUS = 2                # change if you use a different bus (e.g., 1 or 0)
POSSIBLE_ADDR = [0x44, 0x45]
# Single-shot measurement command (high repeatability, no clock stretching)
MEAS_CMD = bytes([0xFD])   # single-byte command; see datasheet for alternatives

def crc8(data: bytes) -> int:
    # CRC-8 with polynomial 0x31, init 0xFF (Sensirion CRC)
    crc = 0xFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc << 1) ^ 0x31 if (crc & 0x80) else (crc << 1)
            crc &= 0xFF
    return crc

def scan_bus(bus):
    found = []
    for addr in POSSIBLE_ADDR:
        try:
            # quick write then read to test presence
            bus.write_quick(addr)
            found.append(addr)
        except Exception:
            pass
    return found

def read_measurement(bus, addr):
    # send measurement command
    write = i2c_msg.write(addr, MEAS_CMD)
    bus.i2c_rdwr(write)
    # datasheet typical measurement time is a few ms; wait 5-10 ms
    time.sleep(0.01)
    # read 6 bytes: T(2) + CRC + RH(2) + CRC
    read = i2c_msg.read(addr, 6)
    bus.i2c_rdwr(read)
    data = bytes(read)
    # parse
    t_raw = (data[0] << 8) | data[1]
    t_crc = data[2]
    rh_raw = (data[3] << 8) | data[4]
    rh_crc = data[5]
    if crc8(data[0:2]) != t_crc or crc8(data[3:5]) != rh_crc:
        raise RuntimeError("CRC check failed")
    # convert per datasheet: T = -45 + 175 * raw/65535 ; RH = 100 * raw/65535
    temperature = -45.0 + 175.0 * (t_raw / 65535.0)
    humidity = 100.0 * (rh_raw / 65535.0)
    return temperature, humidity

def main():
    with SMBus(I2C_BUS) as bus:
        print("Scanning for SHT4x addresses...")
        found = scan_bus(bus)
        if not found:
            print("No SHT4x device found at 0x44/0x45. Check wiring and bus enable.")
            return
        addr = found[0]
        print(f"Found device at 0x{addr:02X}. Reading...")
        try:
            t, rh = read_measurement(bus, addr)
            print(f"Temperature: {t:.2f} °C")
            print(f"Humidity:    {rh:.2f} %RH")
        except Exception as e:
            print("Read failed:", e)

if __name__ == "__main__":
    main()
