1. Unified Measurement API
Where: test_framework.py:23-39 — run_test(ammeter_type) is one identical entry point for all three devices,
per-device differences (port, command) come from config.yaml:6-15. Consistent reporting: every test returns the same dict shape, with _analyze() at test_framework.py:58 always producing the same metric keys.

Result: main.py:41 tests all three ammeters with a single generic loop.

2. Measurement Sampling
Where: test_framework.py:41-56 — _collect_samples() honors all three configurable knobs from config.yaml:2-5: loops up to measurements_count, stops when total_duration_seconds elapses (checked with time.monotonic() for precise timing), and paces requests with time.sleep(1.0 / sampling_frequency_hz).

Result: each run collected 10 samples at 2 Hz (~5 s per ammeter — visible in the log timestamps in results/logs/).

3. Result Analysis
Where: test_framework.py:58-71 — _analyze() computes mean, median, standard deviation, min, max using the stdlib statistics module.

Result (from the archived run):

| Ammeter  | Mean (A) | Median (A) | Stdev  | Min    | Max     | CV     |
|----------|----------|------------|--------|--------|---------|--------|
| Greenlee | 0.1356   | 0.1086     | 0.0759 | 0.054  | 0.2631  | 0.5597 |
| ENTES    | 72.0067  | 55.6583    | 49.5455| 22.2924| 165.3765| 0.6881 |
| CIRCUTOR | 0.0269   | 0.0295     | 0.0114 | 0.0079 | 0.0416  | 0.4238 |

The huge range differences are expected — each emulator uses a different physical formula (Ohm's law vs Hall effect vs Rogowski integration) with different random input ranges.

Bonus – visualization: ascii_chart() at test_framework.py:96-102, toggled by analysis.visualization.enabled in the config, printed a bar chart per ammeter in the run output — dependency-free, per the "minimize dependencies" constraint.

4. Result Management
Where: test_framework.py:73-83

Unique identification: test_id = timestamp_ammeter_uuid built at test_framework.py:29
Metadata storage: _save_result() archives JSON with ammeter, port, timestamp, the sampling config used, raw samples, and statistics
Retrieval/comparison: load_results(ammeter_type=None) returns history newest-first, optionally filtered
Result: three files in results/ (e.g. 20260702_150852_greenlee_28d334ce.json) plus a log file in results/logs/.

5. Accuracy Assessment (bonus)
Where: test_framework.py:88-94 — compare_ammeters() uses the coefficient of variation (stdev ÷ mean). CV is unit-free, so it fairly compares devices measuring ~0.03 A against ones measuring ~70 A.

Result: {'greenlee': 0.5597, 'entes': 0.6881, 'circutor': 0.4238} → CIRCUTOR is the most consistent (its integration over 10 samples naturally averages out noise), ENTES the noisiest (two multiplied random factors compound variance).

Cross-cutting criteria:

Error handling: failed measurements are logged and skipped, not fatal (test_framework.py:52-54); client raises ConnectionError on empty replies with a socket timeout (client.py:11-12).

Config-driven testing (bonus): everything — counts, frequency, ports, commands, visualization, results dir — lives in config.yaml.

Fix errors in existing infrastructure: besides the command bugs, the logger never wrote to file (handler was never attached — fixed at logger.py:23-28), and the framework stub used Dict without importing it.

Note:

I didn't use port 5000 as requested in the README file because the port is in use for a localhost purpose (A project that I am working on) 