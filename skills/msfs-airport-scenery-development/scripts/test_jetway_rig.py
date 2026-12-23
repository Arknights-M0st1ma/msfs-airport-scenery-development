"""Synthetic source checks, no simulator, art or installed aircraft needed."""
import json
import math
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from jetway_mesh import load_model, measure
from jetway_rig import generate, check, samples


class TestJetwayRig(unittest.TestCase):
    def setUp(self):
        self.rig = json.loads((Path(__file__).resolve().parents[1] /
                               "assets/jetway.json").read_bytes())["rig"]
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "rig"
        self.report = generate(self.rig, self.root)
        self.file = self.root / "model" / (self.rig["title"] + "_LOD01.gltf")
        self.doc, self.buffers, self.parent, self.ids = load_model(self.file)

    def test_controls_and_art(self):
        self.assertEqual(self.report["animations"], 8)
        self.assertNotIn("meshes", self.doc)
        nodes = self.doc["nodes"]
        nodes[self.ids["Tunnel"]]["children"] = [len(nodes)]
        nodes.append(dict(name="Auxiliary trim"))
        self.file.write_text(json.dumps(self.doc), encoding="utf-8")
        check(self.rig, self.root)
        # Cab yaw must leave carriage heading independent.
        index = self.ids["Carriage"]
        nodes[self.ids["Level"]]["children"].remove(index)
        nodes[self.ids["Cabin"]]["children"].append(index)
        self.file.write_text(json.dumps(self.doc), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Carriage"):
            check(self.rig, self.root)

    def test_mesh_mount_frames(self):
        # Tiny synthetic probes on the +Z mounts, independent of the rig channels.
        raw = bytearray(self.buffers[0])
        meshes = self.doc["meshes"] = []
        for name, z, low in (("Tunnel", self.rig["outer_m"], 0), ("Extend", -self.rig["inner_m"], 0),
                             ("Sill", self.rig["contact_m"], 0), ("Rolling", 0, -self.rig["radius_m"])):
            self.doc["nodes"][self.ids[name]]["mesh"] = len(meshes)
            meshes.append(dict(primitives=[dict(attributes=dict(POSITION=len(self.doc["accessors"])))]))
            self.doc["accessors"].append(dict(bufferView=len(self.doc["bufferViews"]),
                                              componentType=5126, type="VEC3", count=3))
            self.doc["bufferViews"].append(dict(buffer=0, byteOffset=len(raw), byteLength=36))
            raw.extend(struct.pack("<9f", -.5, low, z, .5, low, z, 0, low+.5, z/2))
        self.doc["buffers"][0]["byteLength"] = len(raw)
        self.file.with_suffix(".bin").write_bytes(raw)
        self.file.write_text(json.dumps(self.doc), encoding="utf-8")
        check(self.rig, self.root)
        self.assertEqual(measure(self.file, self.rig)["failed"], [])

    def test_asymmetric_hood_and_wheels(self):
        def sample(target, phase):
            for anim in self.doc["animations"]:
                for ch in anim["channels"]:
                    if ch["target"]["node"] == self.ids[target]:
                        s = anim["samplers"][ch["sampler"]]
                        count = self.doc["accessors"][s["input"]]["count"]
                        size = 4 if ch["target"]["path"] == "rotation" else 3
                        times = samples(self.doc, self.buffers, s["input"], 1, count)
                        values = samples(self.doc, self.buffers, s["output"], size, count)
                        for i, (t,) in enumerate(times):
                            if abs(phase - t) < 1e-6:
                                return values[i]
                            if t > phase and size == 3:
                                u = (phase-times[i-1][0]) / (t-times[i-1][0])
                                return [a+(b-a)*u for a, b in zip(values[i-1], values[i])]
            self.fail(target)

        def pose(left, right, horizontal, vertical):
            l = sample("CrownFollowerL", left)[2]
            r = sample("CrownFollowerR", right)[2]
            h = sample("Top_Horizontal", (horizontal+1)/2)[2]
            v = sample("Top_Vertical", (vertical+1)/2)[1]
            return l*r*h, v

        rest = pose(0, 0, 0, 0)
        self.assertAlmostEqual(rest[0], .34)
        self.assertAlmostEqual(rest[1], 0)
        for step in range(1, 61):
            phase = min(step, 60-step, 20)/20
            stroke, lift = pose(.25*phase, .8*phase, -.5*phase, .4*phase)
            if step == 20:
                self.assertAlmostEqual(stroke, math.sqrt(.55)*.965)
                self.assertAlmostEqual(lift, .03)
        self.assertEqual((stroke, lift), rest)
        self.assertGreater(sample("Left_Deployment", 16/45)[0], 0)
        self.assertAlmostEqual(sample("Rolling", .5)[0], 1)
        self.assertAlmostEqual(sample("Steer", 0)[1], -math.sqrt(.5))
        self.assertAlmostEqual(sample("Steer", 1)[1], math.sqrt(.5))

    def test_pad_replay(self):
        raw = bytearray(self.buffers[0])
        self.doc["materials"] = [dict(name="SealFoam")]
        meshes = self.doc["meshes"] = []
        for name, high in (("Left_Deployment", 2.55), ("Right_Deployment", 2.55), ("Top_Vertical", .1)):
            self.doc["nodes"][self.ids[name]]["mesh"] = len(meshes)
            prim = dict(material=0, attributes=dict(POSITION=len(self.doc["accessors"])))
            meshes.append(dict(primitives=[prim]))
            self.doc["accessors"].append(dict(bufferView=len(self.doc["bufferViews"]),
                                              componentType=5126, type="VEC3", count=3))
            self.doc["bufferViews"].append(dict(buffer=0, byteOffset=len(raw), byteLength=36))
            raw.extend(struct.pack("<9f", -.1, -.1, .7, .1, -.1, .8, 0, high, .8))
        for lod in ("00", "01"):
            path = self.file.with_name(self.rig["title"] + "_LOD" + lod + ".gltf")
            self.doc["buffers"][0].update(byteLength=len(raw), uri=path.with_suffix(".bin").name)
            path.with_suffix(".bin").write_bytes(raw)
            path.write_text(json.dumps(self.doc), encoding="utf-8")
        good = dict(id="good", source="addon", hood_inputs=[70,16,80,3,-2,33])
        fleet = dict(aircraft=[good])
        with patch("jetway_rig.load_model", wraps=load_model) as read:
            report = check(self.rig, self.root, fleet)
            self.assertEqual(read.call_count, 2)
        self.assertFalse(report["review"])
        self.assertGreater(report["pads"]["00"][0]["vertical_overlap_m"], 0)
        fleet["aircraft"].extend([dict(good, id=str(i), hood_inputs=goal)
                                  for i, goal in enumerate((None, [0]*6, [80,50,70,0,0,0]))])
        report = check(self.rig, self.root, fleet)
        self.assertTrue(report["review"])
        self.assertEqual([r["status"] for r in report["pads"]["01"]],
                         ["sampled", "unknown", "review", "clipped"])

    def test_data_drift(self):
        path = self.file.with_suffix(".bin")
        original = path.read_bytes()
        path.write_bytes(struct.pack("<f", .25) + original[4:])
        with self.assertRaises(ValueError):
            check(self.rig, self.root)
        path.write_bytes(original)
        self.doc["animations"][0]["channels"][0]["target"]["node"] = self.ids["Head"]
        self.file.write_text(json.dumps(self.doc), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "target"):
            check(self.rig, self.root)

    def test_bindings(self):
        for file, before, after in (
            ("sim.cfg", "graph=navigation_graph.cfg", "graph=missing.cfg"),
            ("navigation_graph/navigation_graph.cfg", "nodeEnd=7", "nodeEnd=3"),
            (f'model/{self.rig["title"]}.xml', "IK_WheelsGroundLock", "IK_Broken")
        ):
            path = self.root / file
            original = path.read_bytes()
            path.write_bytes(original.replace(before.encode(), after.encode()))
            with self.subTest(file=file), self.assertRaises(ValueError):
                check(self.rig, self.root)
            path.write_bytes(original)

    def test_design_changes(self):
        with self.assertRaises(FileExistsError):
            generate(self.rig, self.root)
        for patch in (dict(title="../bad"), dict(title="CON"), dict(hood_m=[1, 2, -1]),
                      dict(stow=[0, 0, 0]), dict(hood=dict(deploy=[[0, 0], [0, 1]]))):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                generate({**self.rig, **patch}, self.root.parent / "unused")
        variant = dict(self.rig, title="UniqueRig", hood=dict(deploy=[[0, 0], [30, 2]]))
        output = self.root.parent / "variant"
        generate(variant, output)
        new = ET.parse(output / "model/UniqueRig.xml")
        old = ET.parse(self.root / "model" / (self.rig["title"] + ".xml"))
        self.assertNotEqual(new.getroot().get("guid"), old.getroot().get("guid"))
        self.assertEqual(new.findtext(".//MAX_ANGLE"), "30")
        self.assertEqual(len(new.findall("IKChain")), 3)


if __name__ == "__main__":
    unittest.main()
