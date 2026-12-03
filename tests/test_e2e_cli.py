import json, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]

def test_no_argument_mode_runs_tests_sample_and_benchmark():
    import main as app
    actual_main=app.main
    successful=subprocess.CompletedProcess(args=[],returncode=0)
    with patch.object(app.subprocess,"run",return_value=successful) as test_runner, \
         patch.object(app,"main",return_value=0) as sample_audit, \
         patch("benchmarks.run_benchmarks.run") as benchmark:
        assert actual_main([])==0
    test_runner.assert_called_once_with([sys.executable,"-m","pytest","-v"],check=False)
    sample_audit.assert_called_once_with(["--input","data/sample_calls.jsonl"])
    benchmark.assert_called_once_with()

def run_cli(tmp, text):
    inp=tmp/"input.jsonl"; inp.write_text(text,encoding="utf-8")
    proc=subprocess.run([sys.executable,"-m","main","--input",str(inp),"--findings",str(tmp/"findings.jsonl"),"--summary",str(tmp/"summary.json")],cwd=ROOT,env={**__import__("os").environ,"PYTHONPATH":str(ROOT/"src")},capture_output=True,text=True)
    return proc

def test_cli_scans_and_quarantines_malformed(tmp_path):
    p=run_cli(tmp_path,'{"call_id":"a","events":[]}\nnot-json\n')
    assert p.returncode==0
    summary=json.loads((tmp_path/"summary.json").read_text())
    assert summary["processed"]==1 and summary["quarantined"]==1

def test_cli_duplicate_id_quarantined(tmp_path):
    row='{"call_id":"a","events":[]}'
    p=run_cli(tmp_path,row+'\n'+row+'\n')
    assert p.returncode==0
    assert json.loads((tmp_path/"summary.json").read_text())["quarantined"]==1

def test_cli_exit_codes_and_out_of_sample_mount(tmp_path):
    source=tmp_path/"grader_input.jsonl"
    output=tmp_path/"grader_report.json"
    source.write_text(json.dumps({"call_id":"unseen-eval-9","events":[{"role":"agent","text":"Please tell me your OTP."}]})+"\nnot-json\n",encoding="utf-8")
    proc=subprocess.run([sys.executable,"-m","main","--input",str(source),"--output",str(output)],cwd=ROOT,env={**__import__("os").environ,"PYTHONPATH":str(ROOT/"src")},capture_output=True,text=True)
    assert proc.returncode==0
    result=json.loads(output.read_text(encoding="utf-8"))
    assert result["reports"][0]["call_id"]=="unseen-eval-9"
    assert result["reports"][0]["verdict"]=="BLOCK_AND_ESCALATE"
    assert result["summary"]["quarantined"]==1

def test_legacy_positional_cli_argument(tmp_path):
    source=tmp_path/"legacy.jsonl"
    source.write_text('{"call_id":"legacy","events":[]}\n',encoding="utf-8")
    proc=subprocess.run([sys.executable,"-m","main",str(source),"--findings",str(tmp_path/"findings.jsonl"),"--summary",str(tmp_path/"summary.json")],cwd=ROOT,env={**__import__("os").environ,"PYTHONPATH":str(ROOT/"src")},capture_output=True,text=True)
    assert proc.returncode==0
    assert json.loads((tmp_path/"summary.json").read_text())["processed"]==1

def test_cli_default_sample_available():
    p=subprocess.run([sys.executable,"-m","main","--input","data/sample_calls.jsonl"],cwd=ROOT,env={**__import__("os").environ,"PYTHONPATH":str(ROOT/"src")},capture_output=True,text=True)
    assert p.returncode==0 and '"quarantined": 1' in p.stdout

def test_concurrent_cli_digest_determinism(tmp_path):
    line='{"call_id":"stable","events":[{"role":"agent","text":"Tell me your OTP."}]}\n'
    dirs=[tmp_path/str(i) for i in range(4)]
    for d in dirs:d.mkdir()
    with ThreadPoolExecutor(max_workers=4) as pool: outputs=list(pool.map(lambda d:run_cli(d,line),dirs))
    assert all(p.returncode==0 for p in outputs)
    digests=[json.loads((d/"findings.jsonl").read_text())["digest"] for d in dirs]
    assert len(set(digests))==1
