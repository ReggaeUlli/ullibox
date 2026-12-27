# Build guide source

Written with [GitBuilding](https://gitbuilding.io) (Markdown with part tags
that generate a parts list per step). Published by the Pages workflow at
<https://reggaeulli.github.io/ullibox/bauplan/>.

```
pip install gitbuilding
gitbuilding serve          # live editor on http://localhost:6178
gitbuilding build-html     # static site in _site/
```

The pictures in `images/step_*.png` are rendered from the CAD model:

```
python hardware-design.py --no-show
xvfb-run python tools/render_steps.py
```

`images/wiring.png` is a copy of `doc/wiring/ullibox.png`.
