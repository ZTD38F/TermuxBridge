import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from runtime import toolkit_core as t
from runtime import bridge_server as b

class ToolkitTests(unittest.TestCase):
    def setUp(self):
        self.tools=[{"name":"termux_status"},{"name":"phone_health"}]
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.calls=[]
    def call(self,name,args):
        self.calls.append(name)
        return {"ok":True,"name":name}
    def dispatch(self,name,args,call=None):
        return t.dispatch(name,args,call=call or self.call,tools=self.tools,root=self.root,version="test")
    def test_discovery_digest_stable_and_not_probed(self):
        first=self.dispatch("toolkit_discover",{})
        self.tools.reverse()
        self.assertEqual(first["catalog_sha256"],self.dispatch("toolkit_discover",{})["catalog_sha256"])
        self.assertTrue(all(x["availability"]=="NOT_PROBED" for x in first["operations"]))
        self.assertEqual(self.calls,[])
    def test_batch_order_and_unavailable(self):
        result=self.dispatch("toolkit_batch",{"requests":[{"operation":"bridge.status"},{"operation":"gallery.health"},{"operation":"storage.volume"}]})
        self.assertEqual([x["status"] for x in result["items"]],["OK","UNAVAILABLE","OK"])
        self.assertEqual(result["ok_count"],2)
        self.assertEqual(self.calls,["termux_status"])
    def test_entire_batch_validated_before_call(self):
        for bad in [{"operation":"run_command"},{"operation":"bridge.status","argv":["id"]},{"operation":[]},None]:
            with self.assertRaises(ValueError):
                self.dispatch("toolkit_batch",{"requests":[{"operation":"bridge.status"},bad]})
        self.assertEqual(self.calls,[])
    def test_failure_is_sanitized_and_does_not_stop_batch(self):
        def fail(name,args):
            if name=="termux_status": raise RuntimeError("private diagnostic detail")
            return {"ok":True}
        result=self.dispatch("toolkit_batch",{"requests":[{"operation":"bridge.status"},{"operation":"phone.health"}]},fail)
        self.assertEqual([x["status"] for x in result["items"]],["FAILED","OK"])
        self.assertNotIn("private diagnostic detail",str(result))
    def test_limits_and_false_result(self):
        with self.assertRaises(ValueError):
            self.dispatch("toolkit_batch",{"requests":[{"operation":"bridge.status"}]*9})
        self.assertEqual(self.dispatch("toolkit_run",{"request":{"operation":"bridge.status"}},lambda *_:{"ok":False})["status"],"FAILED")
        self.assertEqual(self.dispatch("toolkit_run",{"request":{"operation":"bridge.status"}},lambda *_:"x"*64001)["reason"],"RESULT_LIMIT")
    def test_mcp_registration(self):
        tools=b.respond({"id":1,"method":"tools/list"})["result"]["tools"]
        self.assertTrue(t.TOOL_NAMES.issubset({x["name"] for x in tools}))
        response=b.respond({"id":2,"method":"tools/call","params":{"name":"toolkit_run","arguments":{"request":{"operation":"storage.volume"}}}})
        self.assertFalse(response["result"]["isError"])
        self.assertEqual(json.loads(response["result"]["content"][0]["text"])["status"],"OK")
    def test_chunk_default_no_hash(self):
        f=self.root/"file.txt"; f.write_text("test data")
        with patch.object(b,"ROOT",self.root), patch.object(b,"ALLOWED_ROOTS",(self.root,)):
            self.assertIsNone(b.call("read_text_chunk",{"path":str(f)})["sha256"])
            self.assertIsNotNone(b.call("read_text",{"path":str(f)})["sha256"])
    def test_search_shared_root_and_skip_symlink(self):
        shared=self.root/"shared"; shared.mkdir()
        (shared/"file").write_text("needle")
        outside=self.root/"other"; outside.write_text("needle")
        (shared/"link").symlink_to(outside)
        home=self.root/"home"; home.mkdir()
        with patch.object(b,"ROOT",home),patch.object(b,"ALLOWED_ROOTS",(home,shared)):
            result=b.call("search_text",{"path":str(shared),"query":"needle"})
        self.assertEqual(len(result["hits"]),1)
        self.assertEqual(result["hits"][0]["path"],str(shared/"file"))
    def test_job_status_uses_birth_identity(self):
        jobs=self.root/"jobs"; jobs.mkdir()
        (jobs/"a.json").write_text(json.dumps({"pid":1,"start_ticks":123}))
        (jobs/"b.json").write_text(json.dumps({"pid":2,"start_ticks":456}))
        with patch.object(b,"JOBS",jobs),patch.object(b,"process_identity",side_effect=lambda pid:123 if pid==1 else 999):
            self.assertEqual(b.call("termux_status",{})["active_jobs"],1)
