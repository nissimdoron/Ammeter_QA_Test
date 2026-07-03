import json
import statistics
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from Ammeters.client import request_current_from_ammeter
from ..utils.config import load_config
from ..utils.logger import TestLogger


class AmmeterTestFramework:
    """Config-driven test runner: samples an ammeter, analyzes the readings and archives the result."""

    def __init__(self, config_path: str = "config/config.yaml"):
        self.config = load_config(config_path)
        self.results_dir = Path(self.config["result_management"]["results_dir"])
        self.results_dir.mkdir(parents=True, exist_ok=True)
        self.logger = TestLogger("ammeter_tests")

    def run_test(self, ammeter_type: str) -> Dict:
        """Run a full sampling test against one ammeter type (unified API for all types)."""
        ammeter = self.config["ammeters"][ammeter_type]
        self.logger.info(f"Starting test for {ammeter_type} on port {ammeter['port']}")
        samples = self._collect_samples(ammeter["port"], ammeter["command"].encode())
        result = {
            "test_id": f"{datetime.now():%Y%m%d_%H%M%S}_{ammeter_type}_{uuid.uuid4().hex[:8]}",
            "ammeter": ammeter_type,
            "port": ammeter["port"],
            "timestamp": datetime.now().isoformat(),
            "sampling_config": self.config["testing"]["sampling"],
            "samples": samples,
            "statistics": self._analyze(samples),
        }
        self._save_result(result)
        return result

    def _collect_samples(self, port: int, command: bytes) -> List[float]:
        """Take measurements honoring count, total duration and frequency from the config."""
        cfg = self.config["testing"]["sampling"]
        interval = 1.0 / cfg["sampling_frequency_hz"]
        deadline = time.monotonic() + cfg["total_duration_seconds"]
        samples = []
        for _ in range(cfg["measurements_count"]):
            if time.monotonic() > deadline:
                self.logger.warning("Total test duration reached before all measurements were taken")
                break
            try:
                samples.append(request_current_from_ammeter(port, command))
            except (OSError, ValueError, ConnectionError) as e:
                self.logger.error(f"Measurement failed on port {port}: {e}")
            time.sleep(interval)
        return samples

    @staticmethod
    def _analyze(samples: List[float]) -> Dict:
        """Statistical metrics required by the spec."""
        if not samples:
            return {}
        return {
            "count": len(samples),
            "mean": round(statistics.mean(samples), 4),
            "median": round(statistics.median(samples), 4),
            "stdev": round(statistics.stdev(samples), 4) if len(samples) > 1 else 0.0,
            "min": round(min(samples), 4),
            "max": round(max(samples), 4),
        }

    def _save_result(self, result: Dict):
        """Archive the result as JSON under a unique test id."""
        path = self.results_dir / f"{result['test_id']}.json"
        path.write_text(json.dumps(result, indent=2))
        self.logger.info(f"Result archived to {path}")

    def load_results(self, ammeter_type: str = None) -> List[Dict]:
        """Retrieve archived results (newest first), optionally filtered by ammeter type."""
        results = [json.loads(f.read_text()) for f in sorted(self.results_dir.glob("*.json"), reverse=True)]
        return [r for r in results if ammeter_type is None or r["ammeter"] == ammeter_type]

    @staticmethod
    def compare_ammeters(results: Dict[str, Dict]) -> Dict:
        """Bonus: rank ammeters by relative precision (coefficient of variation - lower is steadier)."""
        cv = {name: round(r["statistics"]["stdev"] / r["statistics"]["mean"], 4)
              for name, r in results.items() if r["statistics"].get("mean")}
        return {"coefficient_of_variation": cv,
                "most_consistent": min(cv, key=cv.get) if cv else None}

    @staticmethod
    def ascii_chart(samples: List[float], width: int = 50) -> str:
        """Bonus: dependency-free visualization of the samples as a horizontal bar chart."""
        if not samples:
            return "(no samples)"
        top = max(samples)
        return "\n".join(f"{v:8.3f} A |{'#' * max(1, int(v / top * width))}" for v in samples)
