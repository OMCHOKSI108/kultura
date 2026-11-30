# Hardware Joule Meter & Energy Telemetry

Kultura measures real GPU-time and electricity cost per request, per user, and per API key—without inventing numbers.

---

## How Energy Attribution Works

1. **10 Hz Hardware Sampling**: Kultura queries the NVIDIA GPU via `nvidia-ml-py` / NVML (`nvmlDeviceGetPowerUsage()`) every `0.1s` (`POWER_SAMPLE_INTERVAL_SEC`).
2. **Idle Baseline Calibration**: On startup, Kultura calibrates the GPU's idle wattage ($P_{\text{idle}}$) over `IDLE_CALIBRATION_SEC` (default `60s`).
3. **Trapezoidal Integration**: For every request window $[t_{\text{start}}, t_{\text{end}}]$, total energy is integrated via the trapezoidal rule and idle baseline is subtracted:
   $$E_{\text{active}} = \max\left(0, \int_{t_{\text{start}}}^{t_{\text{end}}} P(t)\,dt - P_{\text{idle}} \cdot \Delta t\right)$$
4. **Electricity + Amortization Cost**:
   $$\text{Cost} = \left(\frac{E_{\text{active}}}{3.6 \times 10^6}\right) \times \text{Tariff}_{\text{kWh}} + \text{Amortization}$$
5. **Measured vs. Estimated Honesty**:
   - **MEASURED**: Tagged strictly when physical NVML sensors produced the wattage samples.
   - **ESTIMATED**: Tagged whenever NVML hardware is absent (e.g., CPU-only hosts).

---

## Chat Footer Chip & Ledger

Every assistant reply includes an interactive telemetry footer:

```text
⚡ [J] energy · [cost] · [tok/s] · TTFT [ms] ⓘ
```

Clicking `ⓘ` opens **"How is this calculated?"** showing the formula, electricity tariff (`$/kWh`), calibrated idle power (`W`), and the **MEASURED / ESTIMATED** badge.

---

## Prometheus `/metrics` Endpoint

Kultura exports standard Prometheus metrics at `GET /metrics`:

- `kultura_gpu_power_watts{method="measured|estimated"}`
- `kultura_idle_overhead_joules_total`
- `kultura_idle_overhead_cost_total`
- `kultura_gpu_idle_baseline_watts`
