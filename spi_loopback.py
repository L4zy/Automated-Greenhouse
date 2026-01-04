import spidev
import time

spi = spidev.SpiDev()
spi.open(1, 0)   # bus 1, chip select 0
spi.max_speed_hz = 500000
spi.mode = 0

for i in range(10):
    tx = [0xAA, 0x55, 0xFF, 0x00]
    rx = spi.xfer2(tx)
    print("TX:", tx, "RX:", rx)
    time.sleep(0.2)
