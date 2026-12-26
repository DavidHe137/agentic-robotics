import bricklayer as bl
from brickwright import TestContext


def create_build():
    build = bl.LegoBuild()
    base = build.add(bl.plate(16, 8, bl.Color.GREEN), (0, 0, 0), name="base")

    # Center cluster of white stemmed flowers, arranged at multiple angles
    # (rotations, including 0/90/180/270).
    build.stack(bl.Element("3741ac03", bl.Color.WHITE), on=base, offset=(6, 3, 0),
                rotation=bl.Rotation.DEG_0, name="stem_4petals")
    build.stack(bl.Element("3741ac04", bl.Color.WHITE), on=base, offset=(10, 4, 0),
                rotation=bl.Rotation.DEG_90, name="stem_roses")
    build.stack(bl.Element("3741ac05", bl.Color.WHITE), on=base, offset=(7, 5, 0),
                rotation=bl.Rotation.DEG_180, name="stem_rounded6")
    build.stack(bl.Element("3741ac06", bl.Color.WHITE), on=base, offset=(3, 5, 0),
                rotation=bl.Rotation.DEG_270, name="stem_7petals")

    # Large 4x4 rounded-petal bloom
    build.stack(bl.Element("35473", bl.Color.WHITE), on=base, offset=(12, 5, 0),
                name="bloom_large")

    # Bare green stems (contrast, no flowers), planted around the cluster
    build.stack(bl.Element("3741a", bl.Color.GREEN), on=base, offset=(15, 0, 0),
                rotation=bl.Rotation.DEG_180, name="stem_bare")
    build.stack(bl.Element("3741a", bl.Color.GREEN), on=base, offset=(5, 0, 0),
                rotation=bl.Rotation.DEG_0, name="stem_bare2")
    build.stack(bl.Element("3741a", bl.Color.GREEN), on=base, offset=(13, 3, 0),
                rotation=bl.Rotation.DEG_180, name="stem_bare3")

    # Spiky bush
    build.stack(bl.Element("6064b", bl.Color.GREEN), on=base, offset=(0, 2, 0),
                rotation=bl.Rotation.DEG_0, name="bush_left")

    # Grass blades at scattered angles
    build.stack(bl.Element("15279", bl.Color.GREEN), on=base, offset=(4, 7, 0),
                rotation=bl.Rotation.DEG_90, name="grass_1")
    build.stack(bl.Element("15279", bl.Color.GREEN), on=base, offset=(15, 7, 0),
                rotation=bl.Rotation.DEG_180, name="grass_2")
    build.stack(bl.Element("15279", bl.Color.GREEN), on=base, offset=(7, 0, 0),
                rotation=bl.Rotation.DEG_270, name="grass_3")
    build.stack(bl.Element("15279", bl.Color.GREEN), on=base, offset=(0, 7, 0),
                rotation=bl.Rotation.DEG_0, name="grass_4")

    # Serrated leaves at scattered angles
    build.stack(bl.Element("2682a", bl.Color.GREEN), on=base, offset=(9, 0, 0),
                rotation=bl.Rotation.DEG_0, name="leaf_1")
    build.stack(bl.Element("2682a", bl.Color.GREEN), on=base, offset=(11, 1, 0),
                rotation=bl.Rotation.DEG_180, name="leaf_2")
    build.stack(bl.Element("2682a", bl.Color.GREEN), on=base, offset=(0, 5, 0),
                rotation=bl.Rotation.DEG_270, name="leaf_3")
    build.stack(bl.Element("2682a", bl.Color.GREEN), on=base, offset=(13, 0, 0),
                rotation=bl.Rotation.DEG_0, name="leaf_4")
    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    from collections import Counter
    ids = Counter(pl.content.ldraw_id for pl in build.flattened_placements)
    stem_count = sum(v for k, v in ids.items() if k.startswith("3741"))
    green_stems = ids.get("3741a", 0)
    leaf_count = ids.get("2682a", 0) + ids.get("2423", 0) + ids.get("15279", 0)
    tests.check("four stemmed flower variants planted", stem_count >= 4,
                f"stems: {stem_count}")
    tests.check("leaves and grass present (>= 6)", leaf_count >= 6,
                f"leaves/grass: {leaf_count}")
    tests.check("green bare stems present (>= 3)", green_stems >= 3,
                f"bare green stems: {green_stems}")
    import math
    def angle_of(pl):
        m = pl.pose.rotation.entries
        ang = math.degrees(math.atan2(m[1][0], m[0][0]))
        return round(ang % 360)
    stem_names = ["stem_4petals", "stem_roses", "stem_rounded6", "stem_7petals"]
    stem_angles = set(angle_of(build.named(nm)) for nm in stem_names)
    tests.check("four stemmed flowers at distinct angles", len(stem_angles) == 4,
                f"angles: {sorted(stem_angles)}")
    tests.check("multi-part cluster (>= 15 parts)", build.brick_count >= 15,
                f"bricks: {build.brick_count}")
    return tests.report()
