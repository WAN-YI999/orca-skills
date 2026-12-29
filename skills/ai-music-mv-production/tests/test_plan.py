import copy, json, pathlib, sys, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from validate_plan import validate
class PlanTests(unittest.TestCase):
    def setUp(self):
        self.p=json.loads((ROOT/"assets"/"production-plan.json").read_text(encoding="utf-8"))
    def check_fail(self):
        self.assertTrue(validate(self.p,"review"))
    def test_example_review(self):
        self.assertEqual(validate(self.p,"review"),[])
    def test_unverified_asset(self):
        self.p["assets"][0]["rights"]="unknown";self.check_fail()
    def test_fetch_protected(self):
        self.p["assets"][0]["origin"]="external_protected";self.check_fail()
    def test_identifiable_voice(self):
        self.p["voice"]["identity_target"]=True;self.check_fail()
    def test_unconsented_voice(self):
        self.p["voice"]["consent"]="unknown";self.check_fail()
    def test_reconstruct_protected(self):
        self.p["protected_reconstruction"]=True;self.check_fail()
    def test_unrequested_provider(self):
        self.p["method"]="third_party_explicit";self.check_fail()
    def test_other_workflow_requires_basis(self):
        self.p["method"]="existing_other";self.check_fail()
    def test_unknown_audience(self):
        self.p["assets"][0]["scope"]="unknown";self.check_fail()
    def test_block_publish_example(self):
        self.assertTrue(validate(self.p,"publish"))
    def test_public_consent(self):
        self.p["assets"][0]["scope"]="private";self.assertTrue(validate(self.p,"publish"))
    def test_valid_publish_record(self):
        self.p["example"]=False
        self.p["assets"][0]["scope"]="public"
        self.p["voice"]["scope"]="public"
        self.p["qa"]={k:True for k in ["rights","lyrics","sync","audio","video","human"]}
        self.p["release"]={"master_sha256":"a"*64,"approved_master_sha256":"a"*64,"approved":True}
        self.assertEqual(validate(self.p,"publish"),[])
        self.p["release"]["master_sha256"]="b"*64
        self.assertTrue(validate(self.p,"publish"))
if __name__=="__main__":unittest.main()
