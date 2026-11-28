"""
Kultura High-Frequency Joule Meter & Attribution Service
- Samples GPU power at ~10 Hz (using NVML when available).
- Computes active energy using the trapezoid rule: E = ∫ (P(t) - P_idle) dt [Joules].
- Separates idle baseline energy into the organization's Overhead Pool.
- Enforces strict method labeling: "measured" ONLY when hardware NVML sensor exists, else "estimated".
- Calculates financial cost using real-time tariff snapshots and optional GPU amortization.
"""

import asyncio
import collections
import logging
import math
import time
from dataclasses import dataclass
from typing import Optional, List, Dict, Any

from config import settings

logger = logging.getLogger("kultura.joule_meter")


@dataclass
class PowerSample:
    timestamp: float
    power_w: float
    method: str  # "measured" or "estimated"


def trapezoid_integrate(samples: List[PowerSample], start_time: float, end_time: float) -> float:
    """
    Computes total energy in Joules using trapezoidal integration over [start_time, end_time].
    Formula: E = ∑ ( (P_i + P_{i+1}) / 2 ) * (t_{i+1} - t_i)
    """
    if start_time >= end_time:
        return 0.0

    # Filter samples relevant to this interval
    relevant = [s for s in samples if start_time - 0.2 <= s.timestamp <= end_time + 0.2]
    if not relevant:
        # If no samples in window, return 0.0
        return 0.0

    # Sort strictly by timestamp
    relevant.sort(key=lambda s: s.timestamp)

    # If only 1 sample, assume constant power over duration
    if len(relevant) == 1:
        return relevant[0].power_w * (end_time - start_time)

    # Clip/interpolate endpoints to exact [start_time, end_time]
    pts: List[tuple[float, float]] = []

    # First point clamped to start_time
    if relevant[0].timestamp > start_time:
        pts.append((start_time, relevant[0].power_w))
    else:
        # Interpolate power at start_time
        p0 = relevant[0].power_w
        for i in range(len(relevant) - 1):
            if relevant[i].timestamp <= start_time <= relevant[i + 1].timestamp:
                dt = relevant[i + 1].timestamp - relevant[i].timestamp
                if dt > 0:
                    frac = (start_time - relevant[i].timestamp) / dt
                    p0 = relevant[i].power_w + frac * (relevant[i + 1].power_w - relevant[i].power_w)
                break
        pts.append((start_time, p0))

    # Intermediate points
    for s in relevant:
        if start_time < s.timestamp < end_time:
            pts.append((s.timestamp, s.power_w))

    # Last point clamped to end_time
    if relevant[-1].timestamp < end_time:
        pts.append((end_time, relevant[-1].power_w))
    else:
        p_end = relevant[-1].power_w
        for i in range(len(relevant) - 1):
            if relevant[i].timestamp <= end_time <= relevant[i + 1].timestamp:
                dt = relevant[i + 1].timestamp - relevant[i].timestamp
                if dt > 0:
                    frac = (end_time - relevant[i].timestamp) / dt
                    p_end = relevant[i].power_w + frac * (relevant[i + 1].power_w - relevant[i].power_w)
                break
        pts.append((end_time, p_end))

    # Apply Trapezoidal Rule
    energy_joules = 0.0
    for i in range(len(pts) - 1):
        t1, p1 = pts[i]
        t2, p2 = pts[i + 1]
        dt = t2 - t1
        if dt > 0:
            avg_p = (p1 + p2) / 2.0
            energy_joules += avg_p * dt

    return max(0.0, energy_joules)


class JouleMeterService:
    def __init__(
        self,
        idle_power_w: Optional[float] = None,
        tariff_per_kwh: Optional[float] = None,
        currency: Optional[str] = None,
        amort_per_hour: Optional[float] = None,
        sample_interval_sec: Optional[float] = None,
    ):
        self.idle_power_w: float = idle_power_w if idle_power_w is not None else settings.IDLE_POWER_WATTS
        self.tariff_per_kwh: float = tariff_per_kwh if tariff_per_kwh is not None else settings.TARIFF_PER_KWH
        self.currency: str = currency if currency is not None else settings.CURRENCY
        self.amort_per_hour: float = amort_per_hour if amort_per_hour is not None else settings.GPU_AMORT_PER_HOUR
        self.sample_interval_sec: float = (
            sample_interval_sec if sample_interval_sec is not None else settings.POWER_SAMPLE_INTERVAL_SEC
        )

        # Buffer: 300 seconds at 10 Hz = 3000 samples
        self._samples: collections.deque[PowerSample] = collections.deque(maxlen=3000)
        self._is_calibrated: bool = False
        self._active_requests: int = 0
        self._cumulative_idle_joules: float = 0.0
        self._sampling_task: Optional[asyncio.Task] = None
        self._nvml_initialized: bool = False
        self._nvml_handle = None

        self._init_nvml()

    def _init_nvml(self) -> None:
        """Attempt to initialize hardware NVML sensor."""
        try:
            try:
                import nvidia_ml_py as pynvml
            except ImportError:
                import warnings
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", category=FutureWarning)
                    import pynvml

            pynvml.nvmlInit()
            device_count = pynvml.nvmlDeviceGetCount()
            if device_count > 0:
                self._nvml_handle = pynvml.nvmlDeviceGetHandleByIndex(0)
                self._nvml_initialized = True
                dev_name = pynvml.nvmlDeviceGetName(self._nvml_handle)
                if isinstance(dev_name, bytes):
                    dev_name = dev_name.decode("utf-8")
                logger.info(f"⚡ [JOULE METER] Hardware NVML initialized on {dev_name} (Sampling @ 10 Hz)")
            else:
                logger.info("⚡ [JOULE METER] No NVML devices detected. Defaulting to estimated power model.")
        except Exception as e:
            logger.info(f"⚡ [JOULE METER] NVML hardware sensor unavailable ({e}). Falling back to 'estimated' mode.")
            self._nvml_initialized = False
            self._nvml_handle = None

    def _has_hardware_sensor(self) -> bool:
        """Strict check whether a physical hardware sensor is reading power."""
        return self._nvml_initialized and (self._nvml_handle is not None)

    def _read_nvml_power_watts(self) -> float:
        """Read instantaneous GPU power in Watts from NVML."""
        try:
            import nvidia_ml_py as pynvml
        except ImportError:
            import pynvml
        # nvmlDeviceGetPowerUsage returns power in milliwatts
        mw = pynvml.nvmlDeviceGetPowerUsage(self._nvml_handle)
        return mw / 1000.0

    def read_power_sample(self) -> PowerSample:
        """
        Samples the current power draw.
        Labels method as 'measured' ONLY if hardware sensor produced it; otherwise 'estimated'.
        """
        now = time.time()
        if self._has_hardware_sensor():
            try:
                watts = self._read_nvml_power_watts()
                return PowerSample(timestamp=now, power_w=watts, method="measured")
            except Exception as e:
                logger.warning(f"Error reading NVML power sensor: {e}")

        # Fallback estimated model
        # Base idle power + dynamic load based on active requests
        active_load = 65.0 if self._active_requests > 0 else 0.0
        est_power = self.idle_power_w + active_load
        return PowerSample(timestamp=now, power_w=est_power, method="estimated")

    def register_sample(self, sample: Optional[PowerSample] = None) -> PowerSample:
        """Register a new sample in the sliding buffer."""
        s = sample or self.read_power_sample()
        self._samples.append(s)
        return s

    async def start_sampling(self) -> None:
        """Start background 10 Hz sampling and calibration loop."""
        if self._sampling_task and not self._sampling_task.done():
            return

        self._sampling_task = asyncio.create_task(self._sampling_loop())
        logger.info(f"⚡ [JOULE METER] Background power sampling loop started (interval={self.sample_interval_sec}s)")

    async def stop_sampling(self) -> None:
        """Stop background sampling loop."""
        if self._sampling_task:
            self._sampling_task.cancel()
            try:
                await self._sampling_task
            except asyncio.CancelledError:
                pass
            self._sampling_task = None

    async def _sampling_loop(self) -> None:
        """Periodic power sampling loop at ~10 Hz with idle overhead accumulation."""
        last_time = time.time()
        while True:
            try:
                sample = self.register_sample()
                now = sample.timestamp
                dt = now - last_time
                last_time = now

                # If no active inference requests, sample's energy belongs to overhead pool
                if self._active_requests == 0 and dt > 0:
                    self._cumulative_idle_joules += sample.power_w * dt

                await asyncio.sleep(self.sample_interval_sec)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.debug(f"Sampling loop tick warning: {e}")
                await asyncio.sleep(self.sample_interval_sec)

    async def calibrate_idle_power(self, duration_sec: Optional[int] = None) -> float:
        """
        Auto-calibrates baseline idle power P_idle over duration_sec.
        Stores calibration in memory and overhead pool.
        """
        dur = duration_sec if duration_sec is not None else settings.IDLE_CALIBRATION_SEC
        if dur <= 0:
            self._is_calibrated = True
            return self.idle_power_w

        logger.info(f"⚡ [JOULE METER] Starting idle power calibration ({dur}s)...")
        calibration_samples: List[float] = []
        start = time.time()
        while time.time() - start < dur:
            s = self.read_power_sample()
            calibration_samples.append(s.power_w)
            await asyncio.sleep(self.sample_interval_sec)

        if calibration_samples:
            self.idle_power_w = sum(calibration_samples) / len(calibration_samples)
            self._is_calibrated = True
            method = "measured" if self._has_hardware_sensor() else "estimated"
            logger.info(
                f"⚡ [JOULE METER] Idle calibration complete: P_idle = {self.idle_power_w:.2f} W ({method})"
            )
        return self.idle_power_w

    def touch_request_start(self) -> None:
        """Notify meter that a request has started."""
        self._active_requests += 1

    def touch_request_end(self) -> None:
        """Notify meter that a request has ended."""
        self._active_requests = max(0, self._active_requests - 1)

    def calculate_cost(self, energy_j: float, duration_s: float) -> float:
        """
        Financial cost calculation:
        cost = (energy_j / 3,600,000) * tariff_per_kwh + (duration_s / 3600) * amort_per_hour
        """
        kwh = energy_j / 3600000.0
        electricity_cost = kwh * self.tariff_per_kwh
        amort_cost = (duration_s / 3600.0) * self.amort_per_hour
        return electricity_cost + amort_cost

    def compute_request_energy(
        self,
        start_time: float,
        end_time: float,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
    ) -> Dict[str, Any]:
        """
        Attributes energy to a completed inference request using trapezoid rule.
        - Calculates total energy in interval
        - Subtracts baseline idle energy: E_active = max(0, E_total - E_idle)
        - Computes financial cost
        - Returns structured payload with method strictly labeled
        """
        duration_s = max(0.001, end_time - start_time)
        samples_list = list(self._samples)

        # Total energy consumed during request duration
        total_interval_energy_j = trapezoid_integrate(samples_list, start_time, end_time)

        # If buffer had insufficient samples (e.g. at cold start), fallback to instantaneous
        if total_interval_energy_j <= 0.0:
            sample = self.read_power_sample()
            total_interval_energy_j = sample.power_w * duration_s

        # Baseline idle energy during this interval
        idle_share_j = self.idle_power_w * duration_s

        # Attributed active inference energy
        active_energy_j = max(0.0, total_interval_energy_j - idle_share_j)

        # Financial cost
        cost = self.calculate_cost(active_energy_j, duration_s)

        method = "measured" if self._has_hardware_sensor() else "estimated"

        return {
            "energy_j": round(active_energy_j, 4),
            "idle_share_j": round(idle_share_j, 4),
            "total_interval_energy_j": round(total_interval_energy_j, 4),
            "cost": round(cost, 8),
            "currency": self.currency,
            "tariff_snapshot": self.tariff_per_kwh,
            "method": method,
            "idle_power_w": round(self.idle_power_w, 2),
            "duration_s": round(duration_s, 4),
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
        }

    def get_overhead_pool_summary(self) -> Dict[str, Any]:
        """Returns the current idle overhead pool metrics."""
        idle_kwh = self._cumulative_idle_joules / 3600000.0
        idle_cost = idle_kwh * self.tariff_per_kwh
        return {
            "idle_energy_j": round(self._cumulative_idle_joules, 2),
            "idle_kwh": round(idle_kwh, 6),
            "idle_cost": round(idle_cost, 6),
            "currency": self.currency,
            "idle_power_w": round(self.idle_power_w, 2),
            "tariff_per_kwh": self.tariff_per_kwh,
            "method": "measured" if self._has_hardware_sensor() else "estimated",
            "is_calibrated": self._is_calibrated,
        }


# Global Joule Meter Service instance
joule_meter = JouleMeterService()
