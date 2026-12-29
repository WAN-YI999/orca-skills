"""Metadata-only checks. No network or media operations."""
import argparse,json,re,pathlib
ORIGINS={"original","user_provided","authorized_library","public_domain_score"}
METHODS={"sound_default","third_party_explicit","existing_other","sound_unavailable","edit_only","silent_visual"}
QA={"rights","lyrics","sync","audio","video","human"}
def validate(p,stage):
    errors=[]
    def require(ok,msg):
        if not ok:errors.append(msg)
    method=p.get("method")
    require(method in METHODS,"unrecognized method")
    if method=="third_party_explicit":
        require(bool(p.get("explicit_provider")),"explicit user-selected provider required")
    if method in {"existing_other","sound_unavailable"}:
        require(bool(p.get("method_basis")),"method basis required")
    require(p.get("protected_reconstruction") is False,"protected reconstruction forbidden")
    voice=p.get("voice",{})
    require(voice.get("identity_target") is False,"identifiable voice target forbidden")
    require(voice.get("consent") in {"verified","not_applicable"},"voice consent unverified")
    seen=set()
    assets=p.get("assets",[])
    require(bool(assets),"asset ledger missing")
    for a in assets:
        key=a.get("id")
        require(bool(key) and key not in seen,"missing or duplicate asset ID")
        seen.add(key)
        require(a.get("origin") in ORIGINS,"asset origin not allowed")
        require(a.get("rights")=="verified" and bool(a.get("evidence")),"asset rights unverified")
        require(a.get("scope") in {"private","public","commercial"},"asset scope unknown")
        if stage=="publish":
            require(a.get("scope") in {"public","commercial"},"private asset cannot publish")
        if a.get("origin")=="public_domain_score":
            require(bool(a.get("edition")) and a.get("edition_age_years",0)>=95,"public domain score edition unverified")
    if stage=="publish":
        require(p.get("example") is False,"example cannot publish")
        require(voice.get("scope") in {"public","commercial"} or voice.get("consent")=="not_applicable","voice release scope unverified")
        qa=p.get("qa",{})
        require(all(qa.get(k) is True for k in QA),"QA not complete")
        r=p.get("release",{})
        sha=r.get("master_sha256","")
        require(isinstance(sha,str) and bool(re.fullmatch(r"[0-9a-fA-F]{64}",sha)),"master hash missing")
        require(r.get("approved") is True and r.get("approved_master_sha256")==sha,"specific master approval missing or stale")
    return errors
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("plan",type=pathlib.Path)
    ap.add_argument("--stage",choices=["review","publish"],required=True)
    a=ap.parse_args()
    e=validate(json.loads(a.plan.read_text(encoding="utf-8")),a.stage)
    for msg in e: print("ERROR:",msg)
    print(f"{a.stage}: {len(e)} error(s); metadata only, verify rights and media separately")
    return int(bool(e))
if __name__=="__main__":raise SystemExit(main())
