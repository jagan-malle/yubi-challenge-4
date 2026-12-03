from __future__ import annotations
import json, os, platform, sys, time, tracemalloc
from concurrent.futures import ThreadPoolExecutor
from threading import Event, Thread
try:
    from ..engine.auditor import Auditor
    from ..models.schemas import CallTranscript
    from ..simulator.workload_gen import generate_calls
except ImportError:
    from engine.auditor import Auditor
    from models.schemas import CallTranscript
    from simulator.workload_gen import generate_calls

def percentile(values, p):
    s = sorted(values)
    return s[min(len(s)-1, int((len(s)-1)*p))] if s else 0.0

def run(count=10_000, workers=4):
    records = list(generate_calls(count))
    init_start = time.perf_counter()
    auditor = Auditor()
    scorer_init_ms = (time.perf_counter() - init_start) * 1000
    scorer_mode = "tfidf_logistic_regression" if getattr(auditor.scorer, "_model", None) is not None else "rules_only_fallback"
    latencies = []
    truth = []; predicted = []; critical_truth = []; critical_predicted = []
    tracemalloc.start(); start = time.perf_counter()
    rss_peak = [0]
    try:
        import psutil
        process = psutil.Process()
        stop_sampler = Event()
        def sample_rss():
            while not stop_sampler.is_set():
                rss_peak[0] = max(rss_peak[0], process.memory_info().rss)
                stop_sampler.wait(.005)
        sampler = Thread(target=sample_rss, daemon=True); sampler.start()
        memory_source = "psutil peak resident set size"
    except ImportError:
        sampler = None; stop_sampler = None; memory_source = "tracemalloc peak allocation fallback"
    def one(pair):
        i, raw = pair; t0 = time.perf_counter()
        report = auditor.audit(CallTranscript.model_validate(raw))
        critical = any(f.severity == "CRITICAL" for f in report.findings)
        return (time.perf_counter()-t0)*1000, report, (i % 7 in (1,2,3,4)), bool(report.findings), (i % 7 in (1,2,3)), critical
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(one, enumerate(records)))
    elapsed = time.perf_counter()-start
    if sampler:
        stop_sampler.set(); sampler.join(); rss_peak[0] = max(rss_peak[0], process.memory_info().rss)
    for latency, report, expected, actual, expected_critical, actual_critical in results:
        latencies.append(latency); truth.append(expected); predicted.append(actual); critical_truth.append(expected_critical); critical_predicted.append(actual_critical)
    tp=sum(a and b for a,b in zip(truth,predicted)); fp=sum((not a) and b for a,b in zip(truth,predicted)); fn=sum(a and (not b) for a,b in zip(truth,predicted))
    precision=tp/(tp+fp) if tp+fp else 0; recall=tp/(tp+fn) if tp+fn else 0
    f1=2*precision*recall/(precision+recall) if precision+recall else 0
    _, peak=tracemalloc.get_traced_memory(); tracemalloc.stop()
    critical_fn=sum(a and (not b) for a,b in zip(critical_truth,critical_predicted))
    metrics={"calls":count,"workers":workers,"elapsed_seconds":round(elapsed,3),"scorer_init_ms":round(scorer_init_ms,3),"throughput_calls_per_sec":round(count/elapsed,1),"projection_100k_seconds":round(100000/(count/elapsed),1),"latency_ms":{"p50":round(percentile(latencies,.50),3),"p95":round(percentile(latencies,.95),3),"p99":round(percentile(latencies,.99),3),"max":round(max(latencies,default=0),3)},"detection":{"precision":round(precision,4),"recall":round(recall,4),"f1":round(f1,4),"critical_false_negative_rate":round(critical_fn/(sum(critical_truth) or 1),4)},"environment":{"cpu_count":os.cpu_count(),"python":sys.version.split()[0],"platform":platform.platform(),"scorer_mode":scorer_mode},"peak_rss_mb":round((rss_peak[0] if sampler else peak)/1024/1024,2),"memory_source":memory_source,"note":"Synthetic seeded workload; detection metrics are against generator labels, not production validation."}
    print(json.dumps(metrics, indent=2)); return metrics

if __name__ == "__main__": run()
