# soundview

Sound visualization focused on the physical motion of the medium, not only
frequency-domain plots.

The first milestone is a small 2D time-domain acoustic solver with pressure
`p` and particle velocity `u`, plus a browser demo that renders displacement,
compression, spring stretch, and wavefront propagation.

## Run

```powershell
$env:PYTHONPATH="src"
.\.venv\Scripts\python -m soundview.export_demo
.\.venv\Scripts\python -m http.server 8000 -d public
```

Open `http://localhost:8000`.

## Test

```powershell
$env:PYTHONPATH="src"
.\.venv\Scripts\python -m unittest discover -s tests
```
