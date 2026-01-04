"""
read_adc_smbus.py — Driver for reading soil moisture via an ADS-series ADC over I²C.

This module provides the `SoilProbe` class, a thread‑safe wrapper around an
ADS-family analog‑to‑digital converter accessed through SMBus (I²C). It is used
to read a capacitive soil‑moisture probe connected to AIN0 of the ADC.

Key features:
- Opens and manages an SMBus connection to the ADC device.
- Triggers single‑shot conversions using the ADS configuration register.
- Reads raw 12‑bit ADC values, handling byte‑swapping and alignment.
- Converts raw readings into a normalized moisture percentage based on
  calibration values (`max_damp` and `max_dry`).
- Provides convenience helpers for retrieving both raw ADC values and
  calculated voltages.
- Includes a CLI test utility for interactive debugging and calibration.

This driver is used by higher‑level components (e.g., monitor.py) to obtain
moisture readings that are then published to Redis or displayed in the web UI.
"""

from smbus2 import SMBus
import time
import threading

class SoilProbe:
    """
    Simple wrapper for an ADS ADC used as a soil moisture probe.

    Usage:
        with SoilProbe(bus=2, addr=0x48) as probe:
            dryness = probe.read_probe()
    """

    # Default ADS registers and single-shot config
    CONV_REG = 0x00
    CONF_REG = 0x01
    SS_AN0 = 0xC385  # Single-shot, AIN0, FSR=4.096V, 1600SPS

    def __init__(self, bus=2, addr=0x48, max_damp=250, max_dry=2047, conv_delay=0.01):
        """
        :param bus: I2C bus number (e.g., 2)
        :param addr: I2C address of the ADS device
        :param max_damp: raw value corresponding to fully wet (maps to 0.0)
        :param max_dry: raw value corresponding to fully dry (maps to 1.0)
        :param conv_delay: seconds to wait after starting conversion
        """
        self.bus_num = bus
        self.addr = addr
        self.max_damp = float(max_damp)
        self.max_dry = float(max_dry)
        self.conv_delay = float(conv_delay)

        self._lock = threading.Lock()
        self._bus = None
        self._open_bus()

    def _open_bus(self):
        if self._bus is None:
            self._bus = SMBus(self.bus_num)

    def close(self):
        """Close the underlying SMBus if open."""
        if self._bus is not None:
            try:
                self._bus.close()
            finally:
                self._bus = None

    # Context manager support
    def __enter__(self):
        self._open_bus()
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()

    # Low-level helpers
    def read_config(self):
        """Read the ADS config register (returns raw 16-bit value)."""
        with self._lock:
            return self._bus.read_word_data(self.addr, self.CONF_REG)

    def write_config(self, config):
        """Write a 16-bit config word to the ADS config register."""
        with self._lock:
            self._bus.write_word_data(self.addr, self.CONF_REG, config)

    def read_raw12(self):
        """
        Read the conversion register and return a 12-bit raw value.
        The ADS returns a 16-bit word with bytes swapped on some platforms,
        so we swap bytes and shift to get the 12-bit result.
        """
        with self._lock:
            raw = self._bus.read_word_data(self.addr, self.CONV_REG)
        swapped = ((raw & 0xFF) << 8) | ((raw >> 8) & 0xFF)
        raw12 = (swapped >> 4) & 0x0FFF
        return raw12

    # Public API
    def read_probe(self):
        """
        Trigger a single-shot conversion on AIN0 and return a normalized dryness
        value in the range [0.0, 1.0] where 0.0 is fully wet and 1.0 is fully dry.
        """
        with self._lock:
            # start single-shot conversion on AIN0
            self._bus.write_word_data(self.addr, self.CONF_REG, self.SS_AN0)

        # wait for conversion to complete (small delay)
        time.sleep(self.conv_delay)

        raw12 = self.read_raw12()

        # normalize and clamp
        try:
            dryness = (raw12 - self.max_damp) / (self.max_dry - self.max_damp)
        except ZeroDivisionError:
            dryness = 0.0

        if dryness < 0.0:
            dryness = 0.0
        elif dryness > 1.0:
            dryness = 1.0

        inverted_percent = (1.0 - dryness) * 100.0
        return inverted_percent  # return as percentage moisture level

    def read_raw_and_voltage(self, vref=4.096):
        """
        Convenience helper returning (raw12, voltage).
        vref is the ADC full-scale reference used for conversion to volts.
        """
        raw12 = self.read_raw12()
        # 12-bit value over full-scale (0..4095) but ADS in this config is 12-bit left-aligned
        voltage = (raw12 / 4095.0) * vref
        return raw12, voltage


if __name__ == "__main__":
    """
    Simple CLI test: read and print raw and normalized values every second.
    Usage: python src/drivers/soil_probe.py
    """
    import argparse

    parser = argparse.ArgumentParser(description="SoilProbe test utility")
    parser.add_argument("--bus", type=int, default=2, help="I2C bus number (default: 2)")
    parser.add_argument("--addr", type=lambda x: int(x, 0), default=0x48, help="I2C address (default: 0x48)")
    parser.add_argument("--interval", type=float, default=1.0, help="Poll interval seconds (default: 1.0)")
    parser.add_argument("--max-damp", type=int, default=250, help="Calibration: wet raw value (default: 250)")
    parser.add_argument("--max-dry", type=int, default=2047, help="Calibration: dry raw value (default: 2047)")
    args = parser.parse_args()

    probe = SoilProbe(bus=args.bus, addr=args.addr, max_damp=args.max_damp, max_dry=args.max_dry)
    try:
        print("Starting SoilProbe test. Ctrl-C to stop.")
        while True:
            try:
                raw = probe.read_raw12()
                raw12, voltage = probe.read_raw_and_voltage()
                dryness = probe.read_probe()
                print(f"raw={raw:4d} raw12={raw12:4d} voltage={voltage:.3f} V dryness={dryness:.3f}")
            except Exception as e:
                print("Read error:", e)
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nInterrupted by user, exiting.")
    finally:
        probe.close()
