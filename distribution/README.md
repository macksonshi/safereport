# Portable alpha candidate (not a signed standalone installer)

Python 3.12 and a modern browser are required. Node 20+ is needed only for evaluation and JS tests. Standard mode requires no Python packages. Advanced/hybrid require a compatible, locally installed transformer environment and a separately provisioned model and manifest. Never copy a virtual environment across OSes.

macOS/Linux (existing venv):
```sh
source ~/.safereport-ai/bin/activate
python distribution/launch.py
```

Windows PowerShell (existing native venv):
```powershell
& "$HOME\.safereport-ai\Scripts\python.exe" distribution/launch.py
```

Open http://127.0.0.1:8765 after startup. Standard-only launch: `python distribution/launch.py --standard-only`. Custom weights: `--model /path/to/model --manifest /path/to/manifest.json`. Stop with Ctrl+C. Do not expose the port to the network.

Build a portable source ZIP from a clean, reviewed Git checkout:
```sh
python distribution/package.py --output ../safereport-v0.2.0-alpha-candidate.zip
```
This is not a self-contained installer. To prepare an offline wheelhouse, first resolve and review a complete platform-specific dependency lock with hashes in a clean native Python environment. On a connected build machine, run the same packaging command with `--lock /path/to/requirements.lock`. The optional build insists on binary wheels, pinned hashes, and includes the native wheelhouse. On the matching offline target, create a new venv and run `python -m pip install --no-index --find-links wheelhouse --require-hashes -r requirements.lock` inside it. Provision the model separately on a connected machine after licensing review and transfer model and manifest through a trusted channel. Python and browser installation must be supplied separately.

No model weights, wheelhouse, Python or browser are redistributed in this source package. No signed/notarized installer or tested all-platform equivalent yet; validation on each OS and architecture and full dependency license/SBOM review remain release gates.
