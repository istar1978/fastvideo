#!/usr/bin/env python3
"""Batch add shots for SOSO project."""
import subprocess, sys, os

BASE = os.path.expandvars(r"%USERPROFILE%\.claude\skills\av-studio")
PROJ = os.path.expandvars(r"%USERPROFILE%\projects\soso_short")
SCRIPT = os.path.join(BASE, "scripts", "project.py")

STYLE_SUFFIX = "3D Pixar-style animation, soft subsurface scattering, expressive large eyes, warm cinematic lighting, shallow depth of field, Pixar quality rendering"
SOSO = "a fluffy smoke-gray Maine Coon cat with golden amber eyes, large tufted ears with lynx tips, bushy tail, plush coat"
OWNER = "a young Asian woman with round face, dark hair in loose bun, warm gentle expression, wearing casual home clothes"
NEG = "extra fingers, morphing, flickering"

shots = [
    # s002: owner approaches, SOSO ears perk up
    dict(id="s002", dur=5, refs="char_soso,char_owner,scene_living_room",
         recipe="reaction", action="SOSO ears perk up as owner approaches",
         start="SOSO stretched on windowsill", end="SOSO alert, ears forward, looking at owner",
         scene="scene_living_room", tod="morning", prev="s001", trans="cut",
         cs='{"char_soso": {"emotion": "alert", "pose": "sitting", "position": "windowsill"}, "char_owner": {"emotion": "warm", "pose": "walking", "position": "doorway"}}',
         prompt=f"{SOSO}, ears perk up and turns head toward {OWNER} approaching in a cozy living room with warm morning light, {STYLE_SUFFIX}"),

    # s003: SOSO jumps down and walks to owner
    dict(id="s003", dur=5, refs="char_soso,char_owner,scene_living_room",
         recipe="action", action="SOSO jumps down from windowsill and trots to owner",
         start="SOSO on windowsill", end="SOSO at owner's feet, looking up",
         scene="scene_living_room", tod="morning", prev="s002", trans="cut",
         cs='{"char_soso": {"emotion": "excited", "pose": "walking", "position": "floor"}, "char_owner": {"emotion": "warm", "pose": "standing", "position": "center"}}',
         prompt=f"{SOSO}, jumps down from windowsill and trots across wooden floor toward {OWNER}, tail up high, {STYLE_SUFFIX}"),

    # s004: SOSO rubs against owner's legs
    dict(id="s004", dur=5, refs="char_soso,char_owner,scene_living_room",
         recipe="action", action="SOSO rubs against owner's legs, looks up purring",
         start="SOSO at owner's feet", end="SOSO rubbing legs, head tilted up",
         scene="scene_living_room", tod="morning", prev="s003", trans="cut",
         cs='{"char_soso": {"emotion": "affectionate", "pose": "rubbing", "position": "at owner feet"}, "char_owner": {"emotion": "happy", "pose": "standing", "position": "center"}}',
         prompt=f"{SOSO}, rubs against {OWNER}'s legs in a circular motion, looks up with golden eyes, purring, {OWNER} smiles down, {STYLE_SUFFIX}"),

    # s005: owner picks up SOSO, SOSO on shoulder
    dict(id="s005", dur=5, refs="char_soso,char_owner,scene_living_room",
         recipe="action", action="Owner lifts SOSO onto shoulder",
         start="SOSO being held", end="SOSO perched on owner's shoulder",
         scene="scene_living_room", tod="morning", prev="s004", trans="cut",
         cs='{"char_soso": {"emotion": "content", "pose": "perched", "position": "shoulder"}, "char_owner": {"emotion": "happy", "pose": "standing", "position": "center"}}',
         prompt=f"{OWNER} lifts {SOSO} up gently onto her shoulder, SOSO settles comfortably, bushy tail drapes down, {STYLE_SUFFIX}"),

    # s006: kitchen scene, owner cooking, SOSO watching
    dict(id="s006", dur=5, refs="char_soso,char_owner,scene_kitchen",
         recipe="establishing", action="Owner cooking, SOSO watches from counter",
         start="Owner at stove", end="SOSO sitting on counter edge, watching",
         scene="scene_kitchen", tod="morning", prev="s005", trans="cut",
         cs='{"char_soso": {"emotion": "curious", "pose": "sitting", "position": "counter"}, "char_owner": {"emotion": "focused", "pose": "cooking", "position": "stove"}}',
         prompt=f"{OWNER} cooking at the stove in a modern kitchen, {SOSO} sits on the counter edge watching intently, tail swaying, warm overhead light, {STYLE_SUFFIX}"),

    # s007: SOSO reaches paw toward food
    dict(id="s007", dur=5, refs="char_soso,char_owner,scene_kitchen",
         recipe="action", action="SOSO extends paw toward ingredients, owner gently taps nose",
         start="SOSO watching food", end="SOSO paw extended, owner taps nose playfully",
         scene="scene_kitchen", tod="morning", prev="s006", trans="cut",
         cs='{"char_soso": {"emotion": "eager", "pose": "reaching", "position": "counter"}, "char_owner": {"emotion": "amused", "pose": "cooking", "position": "stove"}}',
         prompt=f"{SOSO} on kitchen counter extends one paw toward ingredients, {OWNER} gently taps SOSO's nose with a spoon, both playful, {STYLE_SUFFIX}"),

    # s008: afternoon, owner reading on sofa, SOSO curled on lap
    dict(id="s008", dur=5, refs="char_soso,char_owner,scene_living_room",
         recipe="establishing", action="Owner reading, SOSO curled on lap sleeping",
         start="Owner seated with book", end="SOSO curled asleep on owner's lap",
         scene="scene_living_room", tod="afternoon", prev="s007", trans="dissolve",
         cs='{"char_soso": {"emotion": "sleepy", "pose": "curled", "position": "lap"}, "char_owner": {"emotion": "calm", "pose": "reading", "position": "sofa"}}',
         ps='{"prop_book": "intact"}',
         prompt=f"{OWNER} sits on beige sofa reading a book, {SOSO} curled asleep on her lap, afternoon warm light through window, {STYLE_SUFFIX}"),

    # s009: SOSO rolls over showing belly
    dict(id="s009", dur=5, refs="char_soso,char_owner,scene_living_room",
         recipe="action", action="SOSO rolls over showing belly, owner pets it",
         start="SOSO curled on lap", end="SOSO on back, belly exposed, owner petting",
         scene="scene_living_room", tod="afternoon", prev="s008", trans="cut",
         cs='{"char_soso": {"emotion": "trusting", "pose": "on back", "position": "lap"}, "char_owner": {"emotion": "tender", "pose": "petting", "position": "sofa"}}',
         prompt=f"{SOSO} rolls over on {OWNER}'s lap showing fluffy belly, {OWNER} gently pets the belly, SOSO's paws twitch contentedly, {STYLE_SUFFIX}"),

    # s010: evening, bedroom, SOSO jumps on bed
    dict(id="s010", dur=5, refs="char_soso,char_owner,scene_bedroom",
         recipe="action", action="SOSO jumps onto bed as owner prepares for sleep",
         start="Owner at bedside", end="SOSO landed on bed, circling",
         scene="scene_bedroom", tod="evening", prev="s009", trans="dissolve",
         cs='{"char_soso": {"emotion": "excited", "pose": "jumping", "position": "bed"}, "char_owner": {"emotion": "relaxed", "pose": "preparing", "position": "bedside"}}',
         prompt=f"{OWNER} in cozy bedroom with warm bedside lamp, {SOSO} leaps onto the soft bedding and circles before settling, evening golden light, {STYLE_SUFFIX}"),

    # s011: SOSO curls by owner's pillow, purring
    dict(id="s011", dur=5, refs="char_soso,char_owner,scene_bedroom",
         recipe="establishing", action="SOSO curls up by owner's pillow, purring",
         start="SOSO circling on bed", end="SOSO curled by pillow, eyes half-closed",
         scene="scene_bedroom", tod="evening", prev="s010", trans="cut",
         cs='{"char_soso": {"emotion": "content", "pose": "curled", "position": "pillow"}, "char_owner": {"emotion": "calm", "pose": "lying", "position": "bed"}}',
         prompt=f"{SOSO} curls up beside {OWNER}'s pillow on soft bedding, eyes half-closed, purring softly, warm bedside lamp glow, {STYLE_SUFFIX}"),

    # s012: moonlight, SOSO and owner sleeping together
    dict(id="s012", dur=5, refs="char_soso,char_owner,scene_bedroom",
         recipe="establishing", action="Moonlight falls on SOSO and owner sleeping peacefully",
         start="SOSO curled by pillow", end="Both asleep, moonlight on fur",
         scene="scene_bedroom", tod="night", prev="s011", trans="fade",
         cs='{"char_soso": {"emotion": "peaceful", "pose": "sleeping", "position": "beside owner"}, "char_owner": {"emotion": "peaceful", "pose": "sleeping", "position": "bed"}}',
         prompt=f"moonlight through window falls on {SOSO} and {OWNER} sleeping peacefully together on soft bedding, SOSO's smoke-gray fur glows silver in moonlight, serene ending, {STYLE_SUFFIX}"),
]

for s in shots:
    cmd = [
        sys.executable, SCRIPT, "add-shot",
        "--dir", PROJ,
        "--id", s["id"],
        "--duration", str(s["dur"]),
        "--ip-refs", s["refs"],
        "--recipe", s["recipe"],
        "--engine", "tela",
        "--action", s["action"],
        "--start-state", s["start"],
        "--end-state", s["end"],
        "--scene", s["scene"],
        "--time-of-day", s["tod"],
        "--character-states", s["cs"],
        "--prompt", s["prompt"],
        "--negative", NEG,
        "--prev-shot", s["prev"],
        "--transition", s["trans"],
    ]
    if "ps" in s:
        cmd += ["--prop-states", s["ps"]]
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(r.stdout.strip() or r.stderr.strip())

print(f"\nTotal shots added: {len(shots)}")