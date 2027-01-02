import hashlib,tempfile,unittest
from pathlib import Path
from ruff_scope_gate import checked,validate_config,run

class GateTests(unittest.TestCase):
    def test_config_profile(self):
        validate_config(b'line-length=20\nlint.select=["E501","F401"]\n')
        for raw in (b'line-length=20\nextend="../ruff.toml"\nlint.select=["E501"]',
                    b'line-length=20\nlint.select=["E501"]\nfix=true',
                    b'line-length=20\nlint.select=[]'):
            with self.assertRaises(ValueError):validate_config(raw)
    def test_paths_and_identity(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();file=root/"a.py";file.write_bytes(b"x=1\n")
            pin=hashlib.sha256(file.read_bytes()).hexdigest()
            self.assertEqual(checked(root,"a.py",pin,".py")[0],file)
            for name in ("../a.py","./a.py","C:/a.py","a.py\0"):
                with self.assertRaises(ValueError):checked(root,name,pin,".py")
            with self.assertRaises(ValueError):checked(root,"a.py","0"*64,".py")
    def test_preflight_refuses_duplicate_without_running(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()
            def put(n,v):
                p=root/n;p.write_bytes(v);return hashlib.sha256(v).hexdigest()
            row={"file":"a.py","file_sha256":put("a.py",b"x=1\n"),"config":"ruff.toml","config_sha256":put("ruff.toml",b'line-length=20\nlint.select=["E501"]')}
            with self.assertRaises(ValueError):run(root,{"files":[row,row]},"nonexistent")
