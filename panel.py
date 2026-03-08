"""
BLE driver for Merkury MI-LNL62-999W 16x16 LED Matrix Display.
Handles discovery, connection, reconnection, and frame rendering.

Protocol reverse-engineered from: https://github.com/offe/mi-led-display
"""

import asyncio
import os
import struct
from typing import Optional

from bleak import BleakClient, BleakScanner
from bleak.exc import BleakError

DEVICE_NAME = "MI Matrix Display"
SERVICE_UUID = "0000ffd0-0000-1000-8000-00805f9b34fb"
CHAR_UUID = "0000ffd1-0000-1000-8000-00805f9b34fb"

# Commands
CMD_INIT_PICTURE = bytes([0xBC, 0x0F, 0xF1, 0x08, 0x08, 0x55])
CMD_FINALIZE = bytes([0xBC, 0x0F, 0xF2, 0x08, 0x09, 0x55])
CMD_POWER_ON = bytes([0xBC, 0xFF, 0x01, 0x00, 0x55])
CMD_POWER_OFF = bytes([0xBC, 0xFF, 0x00, 0xFF, 0x55])

# BLE address is cached to .panel_address after first discovery
_ADDR_CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".panel_address")


def _load_cached_address() -> Optional[str]:
    try:
        with open(_ADDR_CACHE) as f:
            addr = f.read().strip()
            return addr if addr else None
    except FileNotFoundError:
        return None


def _save_cached_address(addr: str) -> None:
    with open(_ADDR_CACHE, "w") as f:
        f.write(addr)

BLOCK_DELAY_MS = 25
PIXELS_PER_BLOCK = 32
TOTAL_PIXELS = 256
NUM_BLOCKS = 8


class PanelConnection:
    """Manages BLE connection to the Merkury LED panel."""

    def __init__(self) -> None:
        self.client: Optional[BleakClient] = None
        self.connected = False

    async def discover(self, timeout: float = 15.0, retries: int = 3) -> Optional[str]:
        """Scan for the panel with retries."""
        for attempt in range(1, retries + 1):
            print(f"Scanning for '{DEVICE_NAME}' (attempt {attempt}/{retries})...")
            devices = await BleakScanner.discover(timeout=timeout)
            for d in devices:
                if d.name and DEVICE_NAME in d.name:
                    print(f"Found panel: {d.name} [{d.address}]")
                    return d.address
            if attempt < retries:
                print("  Not found, retrying in 3s...")
                await asyncio.sleep(3)
        print("Panel not found. Make sure it's plugged in and powered on.")
        return None

    async def connect(self, address: Optional[str] = None) -> bool:
        """Connect to the panel. Tries cached address first, then scans."""
        targets = []
        if address:
            targets.append(address)
        else:
            cached = _load_cached_address()
            if cached:
                targets.append(cached)

        for addr in targets:
            print(f"Connecting to [{addr}]...")
            try:
                self.client = BleakClient(addr)
                await self.client.connect(timeout=15.0)
                self.connected = True
                print(f"Connected to panel [{addr}]")
                _save_cached_address(addr)
                await self._write(CMD_POWER_ON)
                await asyncio.sleep(0.2)
                return True
            except (BleakError, TimeoutError, OSError) as e:
                print(f"  Direct connect failed: {e}")

        # Cached address didn't work — fall back to scan
        print("Falling back to BLE scan...")
        scanned = await self.discover()
        if scanned is None:
            return False

        try:
            self.client = BleakClient(scanned)
            await self.client.connect(timeout=15.0)
            self.connected = True
            print(f"Connected to panel [{scanned}]")
            _save_cached_address(scanned)
            await self._write(CMD_POWER_ON)
            await asyncio.sleep(0.2)
            return True
        except (BleakError, TimeoutError, OSError) as e:
            print(f"Connection failed: {e}")
            self.connected = False
            return False

    async def disconnect(self) -> None:
        """Disconnect from the panel."""
        if self.client and self.connected:
            try:
                await self._write(CMD_POWER_OFF)
                await self.client.disconnect()
            except (BleakError, TimeoutError):
                pass
            self.connected = False
            print("Disconnected from panel.")

    async def _write(self, data: bytes) -> bool:
        """Write data to the BLE characteristic."""
        if not self.client or not self.connected:
            return False
        try:
            await self.client.write_gatt_char(CHAR_UUID, data)
            return True
        except (BleakError, TimeoutError):
            self.connected = False
            return False

    async def send_frame(self, pixels: list[tuple[int, int, int]]) -> bool:
        """
        Send a full 16x16 frame to the display.

        Args:
            pixels: List of 256 (r, g, b) tuples, row-major order.
                    pixel[0] = top-left, pixel[255] = bottom-right.
        """
        if len(pixels) != TOTAL_PIXELS:
            print(f"Expected {TOTAL_PIXELS} pixels, got {len(pixels)}")
            return False

        if not self.connected:
            return False

        # Send init command
        if not await self._write(CMD_INIT_PICTURE):
            return False
        await asyncio.sleep(BLOCK_DELAY_MS / 1000)

        # Send 8 blocks of 32 pixels each
        for block_idx in range(NUM_BLOCKS):
            start = block_idx * PIXELS_PER_BLOCK
            end = start + PIXELS_PER_BLOCK
            block_pixels = pixels[start:end]

            # Build 100-byte packet: header(3) + rgb_data(96) + terminator(1)
            packet = bytearray(100)
            packet[0] = 0xBC
            packet[1] = 0x0F
            packet[2] = (block_idx + 1) & 0xFF  # 1-indexed

            for i, (r, g, b) in enumerate(block_pixels):
                offset = 3 + (i * 3)
                packet[offset] = r & 0xFF
                packet[offset + 1] = g & 0xFF
                packet[offset + 2] = b & 0xFF

            packet[99] = 0x55

            if not await self._write(bytes(packet)):
                return False
            await asyncio.sleep(BLOCK_DELAY_MS / 1000)

        # Send finalize
        if not await self._write(CMD_FINALIZE):
            return False

        return True

    async def reconnect(self, address: Optional[str] = None) -> bool:
        """Attempt to reconnect to the panel."""
        print("Attempting reconnect...")
        if self.client:
            try:
                await self.client.disconnect()
            except (BleakError, TimeoutError):
                pass
        self.connected = False
        return await self.connect(address)
