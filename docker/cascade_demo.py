#!/usr/bin/env python3
"""Cascading situation assessment with underworlds (headless demo).

Three independent clients share an underworlds server, as in the paper:

1. a loader puts the bundled scene testing/res/spatial.blend into world "base";
2. a filter client reads "base" and writes a derived world "filtered" that
   keeps only a subset of the objects (a cascading world);
3. a situation-assessment client reads "filtered", computes spatial relations
   from the bounding boxes and publishes them as situations in the timeline of
   "filtered", which a fourth client then reads back.

Prints "[cascade] RESULT: PASS" when the expected relations are found.
"""
import os
import sys
import time

import underworlds
import underworlds.server
from underworlds.tools.loader import ModelLoader
from underworlds.tools.spatial_relations import isbelow, isin, isontop
from underworlds.helpers.geometry import get_bounding_box_for_node, get_world_transform
from underworlds.types import MESH, Situation

PROPAGATION = 0.5
KEEP = ["Main", "OnTop", "Below", "Inside"]


def wait_for(cond, timeout=10.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if cond():
            return True
        time.sleep(0.05)
    return False


def main(res_dir):
    server = underworlds.server.start()
    ok = True
    try:
        # 1. loader client
        ModelLoader().load(os.path.join(res_dir, "spatial.blend"), world="base")

        # 2. filter client: base -> filtered (only KEEP meshes, flattened)
        with underworlds.Context("cascade filter") as ctx:
            base = ctx.worlds["base"]
            filtered = ctx.worlds["filtered"]
            wait_for(lambda: len(base.scene.nodebyname("Main")) == 1)
            time.sleep(PROPAGATION)
            print("[cascade] world 'base': %d nodes" % len(base.scene.nodes))
            copies = []
            for name in KEEP:
                src = base.scene.nodebyname(name)[0]
                node = src.copy()
                node.parent = filtered.scene.rootnode.id
                node.transformation = get_world_transform(base.scene, src)
                copies.append(node)
            filtered.scene.nodes.update(copies)
            wait_for(lambda: len(filtered.scene.nodes) == len(KEEP) + 1)
            print("[cascade] world 'filtered': %d nodes (%s)"
                  % (len(filtered.scene.nodes),
                     ", ".join(sorted(n.name for n in filtered.scene.nodes if n.type == MESH))))

        # 3. situation assessment client on the derived world
        expected = {("OnTop", "isontop", "Main"), ("Below", "isbelow", "Main"),
                    ("Inside", "isin", "Main")}
        with underworlds.Context("cascade situation assessment") as ctx:
            world = ctx.worlds["filtered"]
            bbs = {n.name: get_bounding_box_for_node(world.scene, n)
                   for n in world.scene.nodes if n.type == MESH}
            found = set()
            for a in bbs:
                for b in bbs:
                    if a == b:
                        continue
                    for rel, fn in (("isontop", isontop), ("isbelow", isbelow), ("isin", isin)):
                        if fn(bbs[a], bbs[b]):
                            found.add((a, rel, b))
            for a, rel, b in sorted(found):
                world.timeline.append(Situation(desc="%s(%s, %s)" % (rel, a, b)))
                print("[cascade] situation: %s(%s, %s)" % (rel, a, b))
            missing = expected - found
            if missing:
                print("[cascade] missing relations: %s" % sorted(missing))
                ok = False

        # 4. another client reads the timeline of the derived world
        with underworlds.Context("cascade reader") as ctx:
            timeline = ctx.worlds["filtered"].timeline
            wait_for(lambda: len(timeline) == len(found))
            descs = sorted(timeline[i].desc for i in range(len(timeline)))
            print("[cascade] timeline of 'filtered' seen by a new client: %d situations" % len(descs))
            if len(descs) != len(found):
                ok = False
            base_tl = ctx.worlds["base"].timeline
            print("[cascade] timeline of 'base': %d situations (untouched)" % len(base_tl))
            if len(base_tl) != 0:
                ok = False
    finally:
        server.stop(0)

    print("[cascade] RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "testing/res"))
