# The hand model

`blood/hand.bin` is the left hand of `models/WVRLeftHand_1106_ASCII.fbx`, as Godot imported it. It only has to be made
again if the model changes. That needs Godot 4.6.1 and this repository at tag `v2.1.0`, which still has the model and the
Godot project:

```sh
godot --headless --path VHI-AT-v2.1.0 --script "$PWD/tools/hand/bake.gd" -- "$PWD/hand.json"
uv run --no-project --with numpy python tools/hand/pack.py hand.json blood/hand.bin blood/testdata/bones.bin
```

`pack.py` describes both files.

The front page of the website shows the same hand. After a change, make its smaller file `docs/home/hand.bin` again:

```sh
uv run --no-project --with numpy python tools/hand/web.py
```
