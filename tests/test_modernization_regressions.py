"""Disposable fixtures for queue replay, command deadlines and addon registration."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
import subprocess
from pathlib import Path
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from runtime import bridge_server as b, queue_core as q, execution_core as e
from runtime.external_addons import ExternalAddonRegistry

class ModernizationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
    def test_all_deployed_core_schemas_remain_immutable(self):
        fixture=Path(__file__).parent/"fixtures/core_contract_v1_2_38.json"
        old=json.loads(fixture.read_text())
        current={t["name"]:t["inputSchema"] for t in b.TOOLS}
        self.assertEqual(len(old),31)
        self.assertEqual({name:current.get(name) for name in old},old)
    def test_legacy_queue_schema_immutable(self):
        tools={t["name"]:t["inputSchema"] for t in b.TOOLS}
        self.assertEqual(tools["queue_submit"],b.schema({
            "task":{"type":"string","enum":["health","script"]},
            "script":{"type":"string"},
            "priority":{"type":"integer","minimum":0,"maximum":9,"default":5}},["task"]))
        self.assertEqual(tools["queue_submit_idempotent"]["required"],["task","idempotency_key"])
        with patch.object(q,"submit",return_value={"id":"fixture"}) as submit:
            b.call("queue_submit",{"task":"health"})
            submit.assert_called_once_with("health",None,5)
            submit.reset_mock()
            b.call("queue_submit_idempotent",{"task":"health","idempotency_key":"a"*32})
            submit.assert_called_once_with("health",None,5,idempotency_key="a"*32)
            with self.assertRaises(ValueError):
                b.call("queue_submit_idempotent",{"task":"health"})
    def test_queue_replay_after_lost_reply_and_missing_script(self):
        path=self.root/"test.sh"; path.write_text("exit 0\n")
        key="a"*32
        first=q.submit("script","test.sh",root=self.root,idempotency_key=key)
        path.unlink()
        second=q.submit("script","test.sh",root=self.root,idempotency_key=key)
        self.assertEqual(second["id"],first["id"])
        self.assertTrue(second["reused"])
        self.assertEqual(q.listing(root=self.root)["counts"],{"QUEUED":1})
        with self.assertRaises(ValueError):
            q.submit("script","test.sh",priority=9,root=self.root,idempotency_key=key)
    def test_concurrent_queue_deduplication(self):
        key="b"*32
        with ThreadPoolExecutor(4) as pool:
            result=list(pool.map(lambda _:q.submit("health",root=self.root,idempotency_key=key),range(8)))
        self.assertEqual(len({r["id"] for r in result}),1)
        self.assertEqual(q.listing(root=self.root)["counts"],{"QUEUED":1})
    def test_fresh_queue_cross_process_initialization(self):
        # Exercise the actual cross-generation initialization boundary.
        program=("import json,sys;from runtime import queue_core as q;"
                 "print(json.dumps(q.submit('health',root=sys.argv[1],idempotency_key='c'*32)))")
        procs=[subprocess.Popen([os.sys.executable,"-c",program,str(self.root)],
                    stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(6)]
        results=[]
        try:
            for proc in procs:
                out,err=proc.communicate(timeout=12)
                self.assertEqual(proc.returncode,0,err)
                results.append(json.loads(out))
        finally:
            for proc in procs:
                if proc.poll() is None:
                    proc.terminate();proc.communicate(timeout=3)
        self.assertEqual(len({r["id"] for r in results}),1)
        self.assertEqual(q.listing(root=self.root)["counts"],{"QUEUED":1})
    def test_retry_resets_previous_timestamps_and_capacity(self):
        old=q.submit("health",root=self.root)
        q.claim(self.root); q.finish(old["id"],{"exit_code":1},root=self.root)
        new=q.submit("health",root=self.root)
        with patch.object(q,"MAX_QUEUED",1):
            with self.assertRaises(RuntimeError):
                q.retry(old["id"],root=self.root)
        q.cancel(new["id"],root=self.root)
        result=q.retry(old["id"],root=self.root)
        self.assertIsNone(result["started_at"])
        self.assertIsNone(result["finished_at"])
        self.assertEqual(result["state"],"QUEUED")
    def test_health_rejects_script(self):
        with self.assertRaises(ValueError):
            q.submit("health","unused.sh",root=self.root)
    def test_deadline_when_descendant_holds_stdout_open(self):
        started=time.monotonic()
        command="import subprocess,sys;subprocess.Popen([sys.executable,'-c','import time;time.sleep(2.5)'])"
        result=e.execute([os.sys.executable,"-c",command],str(self.root),timeout=1)
        self.assertTrue(result["timed_out"])
        self.assertTrue(result["output_incomplete"])
        self.assertLess(time.monotonic()-started,2.2)
    def test_deadline_after_stdout_closed(self):
        command="import os,time;os.close(1);os.close(2);time.sleep(3)"
        result=e.execute([os.sys.executable,"-c",command],str(self.root),timeout=1)
        self.assertTrue(result["timed_out"])
        self.assertNotEqual(result["exit_code"],0)
    def test_concurrent_background_logs_are_distinct(self):
        jobs=self.root/"jobs"; barrier=threading.Barrier(2)
        def launch(argv,**kwargs):
            marker=argv[0]
            kwargs["stdout"].write(marker.encode())
            barrier.wait(timeout=2)
            return SimpleNamespace(pid=100001 if marker=="first" else 100002)
        with patch.object(b,"JOBS",jobs),patch.object(b,"ROOT",self.root), \
             patch.object(b.subprocess,"Popen",side_effect=launch),patch.object(b,"process_identity",return_value=123):
            with ThreadPoolExecutor(2) as pool:
                results=list(pool.map(lambda marker:b.start([marker],str(self.root)),["first","second"]))
        self.assertEqual([Path(x["log"]).read_text() for x in results],["first","second"])
        self.assertEqual(list(jobs.glob("pending-*")),[])
    def test_failed_background_launch_cleans_pending_log(self):
        jobs=self.root/"jobs"
        with patch.object(b,"JOBS",jobs),patch.object(b.subprocess,"Popen",side_effect=FileNotFoundError):
            with self.assertRaises(FileNotFoundError):
                b.start(["invalid"],str(self.root))
        self.assertEqual(list(jobs.iterdir()),[])
    def test_failed_addon_leaves_no_virtual_handler(self):
        addon=self.root/"bad-addon"/"current";addon.mkdir(parents=True)
        (addon/"addon.json").write_text(json.dumps({"name":"bad-addon","version":"1.0.0","abi":1,"bridge_major":1,"namespace":"bad_","entrypoint":"adapter.py"}))
        (addon/"adapter.py").write_text("TOOLS={}\nVIRTUAL_SCHEMES={'good':'read','other':'missing'}\ndef read(*a): return 'fixture'\n")
        reg=ExternalAddonRegistry(self.root)
        self.assertEqual(reg.discover(),[])
        self.assertEqual(reg.status()["bad-addon"]["status"],"FAILED_LOAD")
        self.assertFalse(reg.can_virtual("good://test"))
        self.assertFalse(reg.status()["bad-addon"]["process_isolation"])
