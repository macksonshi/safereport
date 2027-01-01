"""Tests for setup validation, model import, and no-overwrite behavior (synthetic bytes only)."""
import hashlib, json, pathlib, sys, tempfile, unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"distribution/macos"),str(ROOT/"advanced")]
import setup_runtime as s
import provision_writer as w
class SetupTests(unittest.TestCase):
    def test_hash_lock_rejects_network_directives_and_unpinned(self):
        with tempfile.TemporaryDirectory() as d:
            lock=pathlib.Path(d)/"requirements.lock"
            good="\n".join(f"{n}==1.0 --hash=sha256:"+"a"*64 for n in s.PACKAGES)
            lock.write_text(good)
            self.assertEqual(len(s.validate_lock(lock)),5)
            for bad in ("--index-url https://example.invalid","torch @ https://example.invalid/wheel","torch>=1","-r remote.txt","torch==2.0 --hash=sha256:"+"a"*64):
                lock.write_text(good+"\n"+bad)
                with self.assertRaises(ValueError):s.validate_lock(lock)
    def test_model_import_valid_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            base=pathlib.Path(d); source=base/"pack"; source.mkdir()
            model=source/"afroxlmr-large";model.mkdir()
            (model/"config.json").write_text("{}")
            (model/"model.safetensors").write_bytes(b"fictional")
            manifest={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in model.iterdir()}
            (source/"afroxlmr-large.manifest.json").write_text(json.dumps(manifest))
            target=base/"target"
            with patch.multiple(s,MODEL_ROOT=target,MODEL=target/"afroxlmr-large",MANIFEST=target/"afroxlmr-large.manifest.json",PROVENANCE=target/"afroxlmr-large.provenance.json"):
                s.import_model(source)
                s.verify_model(s.MODEL,s.MANIFEST)
                with self.assertRaises(ValueError):s.import_model(source)
    def test_invalid_manifest_and_pickle(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)/"model";root.mkdir()
            (root/"config.json").write_text("{}")
            (root/"model.safetensors").write_bytes(b"fictional")
            (root/"bad.pkl").write_bytes(b"no")
            m=root.parent/"manifest.json"
            m.write_text(json.dumps({f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in root.iterdir()}))
            with self.assertRaises(ValueError):s.verify_model(root,m)
            (root/"bad.pkl").unlink()
            with self.assertRaises(ValueError):s.verify_model(root,m)
    def test_pinned_writer_pack_checks_weights_and_no_overwrite(self):
        def fake(**kw):
            self.assertEqual(kw["repo_id"],w.REPO);self.assertEqual(kw["revision"],w.REVISION)
            self.assertIs(kw["token"],False)
            for f in kw["allow_patterns"]:(pathlib.Path(kw["local_dir"])/f).write_bytes(b"synthetic")
        with tempfile.TemporaryDirectory() as d:
            output=pathlib.Path(d)/"pack"
            with self.assertRaises(ValueError):w.build(output,fake)
            self.assertFalse(output.exists())
            with patch.object(w,"WEIGHT_SHA",hashlib.sha256(b"synthetic").hexdigest()):
                w.build(output,fake)
                s.verify_model(output/"report-writer",output/"report-writer.manifest.json")
                self.assertTrue((output/"provenance.json").is_file())
                with self.assertRaises(ValueError):w.build(output,fake)
    def test_existing_runtime_refused(self):
        with tempfile.TemporaryDirectory() as d,patch.object(s,"RUNTIME",pathlib.Path(d)):
            with self.assertRaises(ValueError):s.local_runtime()
if __name__=="__main__":unittest.main()
