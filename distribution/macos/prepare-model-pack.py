"""Copy an already provisioned, reviewed model into a private offline transfer pack."""
import argparse,pathlib,sys,shutil
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]/"advanced"))
from setup_runtime import MODEL,MANIFEST,verify_model
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",required=True,type=pathlib.Path)
    p.add_argument("--license-reviewed",action="store_true",help="Attest authorization to copy this checkpoint and its license")
    a=p.parse_args()
    if not a.license_reviewed:raise SystemExit("Review license and transfer authorization first")
    verify_model(MODEL,MANIFEST)
    if a.output.exists():raise SystemExit("Choose a new output folder")
    a.output.mkdir(mode=0o700)
    target=a.output/"afroxlmr-large";manifest=a.output/"afroxlmr-large.manifest.json"
    shutil.copytree(MODEL,target,symlinks=True);shutil.copyfile(MANIFEST,manifest)
    verify_model(target,manifest)
    print("Local model pack verified against existing local manifest:",a.output)
    print("Do not publish or redistribute weights without completed license and provenance review.")
if __name__=="__main__":main()
