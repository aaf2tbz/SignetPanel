#!/usr/bin/env python3
"""
SignetPanel - Live status display for your Signet agent.
Drives a Merkury MI-LNL62-999W 16x16 LED matrix over BLE.

Usage:
    python main.py              # Normal mode - polls every 60 minutes
    python main.py --interval 5 # Poll every 5 minutes
    python main.py --demo       # Demo mode - cycle through all animations
    python main.py --test       # Quick connection test
"""

import argparse
import asyncio
import math
import os
import signal
import sys
import time
from datetime import datetime

import config  # loads config.env into os.environ
from panel import PanelConnection
from status import (
    SignetStatus, poll, poll_repo_health,
    check_signet_update, apply_signet_update,
)
from art import (
    blank, checkmark, warning_icon, error_x, skull, heart, genie,
    genie_bob_up, genie_bob_down, genie_blink, smoke_shimmer,
    memory_icon, draw_number, pulse_frame, transition_frames, solid,
    repo_ok, repo_fail, wrench, time_display,
    GREEN, RED, YELLOW, PURPLE, BLUE, CYAN, OFF, DIM_GREEN, WHITE
)

# How long to show each status frame before transitioning
DISPLAY_HOLD_SECS = 8
# Refresh the display periodically to prevent blanking
KEEPALIVE_SECS = 30
# Check repo CI health every 35 minutes
REPO_CHECK_SECS = 35 * 60
# Show time every hour
TIME_DISPLAY_SECS = 60 * 60
# Check for Signet updates every 4 hours
UPDATE_CHECK_SECS = 4 * 60 * 60
# Max time any single animation sequence can take before we bail
ANIMATION_TIMEOUT_SECS = 90


def build_status_frame(status: SignetStatus) -> list[tuple[int, int, int]]:
    """Build the appropriate frame based on current Signet status."""
    if not status.daemon_running:
        # Daemon is down - show skull
        return skull()

    if not status.healthy:
        # Daemon running but unhealthy
        return error_x()

    # Healthy - show checkmark with memory count
    frame = checkmark()
    if status.memory_count > 0:
        draw_number(frame, status.memory_count, 1, 1, CYAN)
    return frame


def build_memory_frame(status: SignetStatus) -> list[tuple[int, int, int]]:
    """Build memory count display frame."""
    frame = memory_icon()
    if status.memory_count > 0:
        draw_number(frame, status.memory_count, 2, 11, WHITE)
    return frame


async def play_transition(panel: PanelConnection,
                          from_frame: list[tuple[int, int, int]],
                          to_frame: list[tuple[int, int, int]],
                          steps: int = 5) -> None:
    """Crossfade between two frames."""
    frames = transition_frames(from_frame, to_frame, steps)
    for f in frames:
        await panel.send_frame(f)
        await asyncio.sleep(0.15)


async def play_pulse(panel: PanelConnection,
                     frame: list[tuple[int, int, int]],
                     cycles: int = 2) -> None:
    """Gentle pulse animation on a frame."""
    for _ in range(cycles):
        for step in range(20):
            t = step / 20
            brightness = 0.4 + 0.6 * (0.5 + 0.5 * math.sin(t * 2 * math.pi))
            await panel.send_frame(pulse_frame(frame, brightness))
            await asyncio.sleep(0.1)


async def show_startup(panel: PanelConnection) -> None:
    """Startup animation - Boogy appears."""
    boogy = genie()
    # Fade in from black
    for step in range(10):
        brightness = step / 10
        await panel.send_frame(pulse_frame(boogy, brightness))
        await asyncio.sleep(0.1)
    # Hold
    await asyncio.sleep(1.0)
    # Pulse once
    await play_pulse(panel, boogy, cycles=1)


async def show_status_cycle(panel: PanelConnection,
                            status: SignetStatus) -> None:
    """Show the full status cycle: status icon -> memory count -> genie."""
    current = blank()

    # Frame 1: Status indicator
    status_frame = build_status_frame(status)
    await play_transition(panel, current, status_frame)
    await asyncio.sleep(DISPLAY_HOLD_SECS)

    # Frame 2: Memory count (if daemon is healthy)
    if status.healthy and status.memory_count > 0:
        mem_frame = build_memory_frame(status)
        await play_transition(panel, status_frame, mem_frame)
        await asyncio.sleep(DISPLAY_HOLD_SECS)
        current = mem_frame
    else:
        current = status_frame

    # Frame 3: Boogy
    boogy = genie()
    await play_transition(panel, current, boogy)
    await asyncio.sleep(DISPLAY_HOLD_SECS)


async def idle_animate(panel: PanelConnection, duration: float = 30.0) -> None:
    """
    Boogy idle animation - bobs up and down with shimmering smoke.
    Occasional blink for personality.
    """
    # Animation sequence: center -> up -> center -> down (with smoke shimmer)
    bob_frames = [genie, genie_bob_up, genie, genie_bob_down]
    frame_duration = 1.6  # seconds per bob position (slow and chill)
    phase = 0
    elapsed = 0.0
    blink_counter = 0

    while elapsed < duration:
        for bob_fn in bob_frames:
            if elapsed >= duration:
                break

            base = bob_fn()
            blink_counter += 1

            # Blink every ~8 frames (roughly every 6 seconds)
            if blink_counter % 8 == 0 and bob_fn == genie:
                # Blink animation: close eyes briefly
                blink_frame = genie_blink()
                shimmer = smoke_shimmer(blink_frame, phase)
                await panel.send_frame(shimmer)
                await asyncio.sleep(0.15)

            # Apply smoke shimmer to current bob frame
            shimmer = smoke_shimmer(base, phase)
            await panel.send_frame(shimmer)
            phase += 1

            await asyncio.sleep(frame_duration)
            elapsed += frame_duration


async def show_repo_check(panel: PanelConnection,
                          repo_healthy: bool) -> None:
    """Show repo CI health result: green check or red X with 'REPO' text."""
    frame = repo_ok() if repo_healthy else repo_fail()
    current = genie()
    await play_transition(panel, current, frame)
    await asyncio.sleep(DISPLAY_HOLD_SECS)
    await play_transition(panel, frame, genie())


async def show_time(panel: PanelConnection) -> None:
    """Show current time on the panel."""
    now = datetime.now()
    frame = time_display(now.hour, now.minute, CYAN)
    current = genie()
    await play_transition(panel, current, frame)
    await asyncio.sleep(DISPLAY_HOLD_SECS)
    await play_transition(panel, frame, genie())


async def show_updating(panel: PanelConnection, success: bool) -> None:
    """Show wrench while updating, then checkmark or X for result."""
    current = genie()
    wrench_frame = wrench()
    await play_transition(panel, current, wrench_frame)
    # Pulse the wrench while update runs (visual feedback)
    await play_pulse(panel, wrench_frame, cycles=2)
    # Show result
    result_frame = checkmark() if success else error_x()
    await play_transition(panel, wrench_frame, result_frame)
    await asyncio.sleep(DISPLAY_HOLD_SECS)
    await play_transition(panel, result_frame, genie())


async def demo_mode(panel: PanelConnection) -> None:
    """Cycle through all art to showcase the display."""
    frames = [
        ("Boogy", genie()),
        ("Healthy", checkmark()),
        ("Warning", warning_icon()),
        ("Error", error_x()),
        ("Skull", skull()),
        ("Heart", heart()),
        ("Memory", memory_icon()),
        ("Repo OK", repo_ok()),
        ("Repo Fail", repo_fail()),
    ]

    current = blank()
    for name, frame in frames:
        print(f"  Showing: {name}")
        await play_transition(panel, current, frame)
        await asyncio.sleep(3.0)
        current = frame

    # End with Boogy
    await play_transition(panel, current, genie())
    print("  Demo complete!")


async def safe_animate(coro) -> None:
    """Run an animation with timeout to prevent BLE hangs."""
    try:
        await asyncio.wait_for(coro, timeout=ANIMATION_TIMEOUT_SECS)
    except asyncio.TimeoutError:
        print("  Animation timed out, continuing...")
    except (OSError, Exception) as e:
        print(f"  Animation error: {e}")


async def run_service(panel: PanelConnection, interval_minutes: int) -> None:
    """Main service loop - poll and display status on interval."""
    print(f"\nSignetPanel service started.")
    print(f"  Daemon poll:  every {interval_minutes}m")
    print(f"  Repo check:   every {REPO_CHECK_SECS // 60}m")
    print(f"  Time display: every {TIME_DISPLAY_SECS // 60}m")
    print(f"  Update check: every {UPDATE_CHECK_SECS // 3600}h")
    print("Press Ctrl+C to stop.\n")

    # Show startup animation
    await show_startup(panel)

    last_poll = 0.0  # Force immediate daemon check
    last_repo_check = time.time()  # Don't repo-check immediately
    last_time_display = time.time()  # Don't show time immediately
    last_update_check = time.time()  # Don't update-check immediately

    while True:
        now = time.time()

        # --- Connection guard ---
        if not panel.connected:
            print("  Connection lost, reconnecting...")
            if not await panel.reconnect():
                print("  Reconnect failed. Retrying in 30s...")
                await asyncio.sleep(30)
                continue

        # --- Priority 1: Daemon status check ---
        if now - last_poll >= interval_minutes * 60:
            ts = datetime.now().strftime('%H:%M')
            print(f"[{ts}] Polling Signet daemon...")
            status = poll()

            if status.daemon_running:
                print(f"  Healthy: {status.healthy} | "
                      f"Memories: {status.memory_count} | "
                      f"Sessions: {status.active_sessions}")
            else:
                print(f"  Daemon not responding: {status.error_message}")

            await safe_animate(show_status_cycle(panel, status))
            last_poll = time.time()
            continue  # Re-check all timers

        # --- Priority 2: Repo health check ---
        if now - last_repo_check >= REPO_CHECK_SECS:
            ts = datetime.now().strftime('%H:%M')
            print(f"[{ts}] Checking repo main branch CI...")
            repo_healthy = poll_repo_health()

            if repo_healthy is True:
                print("  Repo main: All checks passing")
            elif repo_healthy is False:
                print("  Repo main: Checks FAILING!")
            else:
                print("  Repo main: Pending/unknown (skipping animation)")

            # Only animate for definitive results
            if repo_healthy is not None:
                await safe_animate(show_repo_check(panel, repo_healthy))

            last_repo_check = time.time()
            continue  # Re-check all timers

        # --- Priority 3: Hourly time display ---
        if now - last_time_display >= TIME_DISPLAY_SECS:
            ts = datetime.now().strftime('%H:%M')
            print(f"[{ts}] Showing time")
            await safe_animate(show_time(panel))
            last_time_display = time.time()
            continue  # Re-check all timers

        # --- Priority 4: Signet auto-update check ---
        if now - last_update_check >= UPDATE_CHECK_SECS:
            ts = datetime.now().strftime('%H:%M')
            print(f"[{ts}] Checking for Signet updates...")
            new_version = check_signet_update()

            if new_version:
                print(f"  Update available: {new_version} — installing...")
                success = apply_signet_update()
                if success:
                    print(f"  Updated to {new_version} and daemon restarted!")
                else:
                    print(f"  Update failed — will retry in 4h")
                await safe_animate(show_updating(panel, success))
            else:
                print("  Signet is up to date")

            last_update_check = time.time()
            continue  # Re-check all timers

        # --- Idle: Boogy bobs between polls ---
        # Cap idle duration so we don't overshoot the next poll window
        next_event = min(
            last_poll + interval_minutes * 60,
            last_repo_check + REPO_CHECK_SECS,
            last_time_display + TIME_DISPLAY_SECS,
            last_update_check + UPDATE_CHECK_SECS,
        )
        time_until_next = max(1.0, next_event - time.time())
        idle_duration = min(KEEPALIVE_SECS, time_until_next)

        await safe_animate(idle_animate(panel, duration=idle_duration))


async def main() -> None:
    parser = argparse.ArgumentParser(
        description="SignetPanel - LED status display for your Signet agent"
    )
    parser.add_argument(
        "--interval", type=int, default=60,
        help="Polling interval in minutes (default: 60)"
    )
    parser.add_argument(
        "--demo", action="store_true",
        help="Demo mode - cycle through all animations"
    )
    parser.add_argument(
        "--test", action="store_true",
        help="Quick connection test - show Boogy and exit"
    )
    args = parser.parse_args()

    print("=" * 40)
    print("  SignetPanel")
    print("  Merkury MI-LNL62-999W LED Matrix")
    print("=" * 40)

    panel = PanelConnection()

    # Handle Ctrl+C gracefully
    loop = asyncio.get_event_loop()
    stop_event = asyncio.Event()

    def handle_signal() -> None:
        print("\nShutting down...")
        stop_event.set()

    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, handle_signal)

    # Connect
    if not await panel.connect():
        print("\nCould not connect to panel. Make sure it's plugged in!")
        sys.exit(1)

    try:
        if args.test:
            print("\nConnection test - showing Boogy...")
            await show_startup(panel)
            await asyncio.sleep(3)
            print("Test passed!")

        elif args.demo:
            print("\nDemo mode - showing all animations...")
            await demo_mode(panel)

        else:
            # Run the service until stopped
            service_task = asyncio.create_task(
                run_service(panel, args.interval)
            )
            await stop_event.wait()
            service_task.cancel()
            try:
                await service_task
            except asyncio.CancelledError:
                pass

    finally:
        await panel.disconnect()
        print("SignetPanel stopped.")


if __name__ == "__main__":
    asyncio.run(main())
