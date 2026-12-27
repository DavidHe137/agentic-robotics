"""Write an LDraw file as plain numbers. Run it with BrickWright's Python: export.py SCENE.ldr OUT.json [FIRST:LAST]"""
import json
import sys
from pathlib import Path

import numpy as np
from bricklayer.io.reader import from_ldraw

STUD = np.array([1, 1, 1.2])  # one unit of z in BrickWright is one brick, which is 1.2 studs


def hull(points):
    points = np.unique(points.round(2), axis=0)
    directions = np.random.default_rng(0).normal(size=(3, 3000))
    return points[np.unique((points @ directions).argmax(0))].tolist()


def describe(part, turn, move):
    local = lambda points: (np.asarray(points, float) * STUD - move) @ turn
    body = part.collision_body
    vertices = body.collider.mesh.vertices @ body.rotation.T + body.translation
    vertices = local(np.c_[vertices[:, 0], vertices[:, 2], -vertices[:, 1]] / [20, 20, 24])
    tooth = "Tooth" in str(part.content)
    low, high = np.maximum(vertices.min(0), [-9, -0.5 if tooth else -9, 0]), vertices.max(0)
    middle, studs, sockets = (low + high) / 2, [], []
    for connector in part.connectors:
        kind, point, axis = connector.type.name.lower(), local(tuple(connector.position)), np.array(tuple(connector.axis)) @ turn
        if kind in ("stud", "open_stud"):
            axis = axis * np.sign(axis @ (point - middle))
            low, high = np.where(axis < -0.9, point, low), np.where(axis > 0.9, point, high)
            studs.append([*point.round(3).tolist(), *axis.round(3).tolist()])
        if abs(point[2]) < 0.01 and (kind == "antistud" or kind == "tube" and low[0] > -0.6 and high[0] < 0.6):
            sockets.append(point.round(3).tolist())
    inside = ((vertices > low - 0.02) & (vertices < high + 0.02)).all(1)
    hulls = [hull(np.clip(vertices[inside], low, high))] + ([hull(vertices[vertices[:, 1] < -0.4])] if tooth else [])
    return {"hulls": hulls, "studs": sorted(studs), "sockets": sorted(sockets)}


if __name__ == "__main__":
    first, last = map(int, sys.argv[3].split(":")) if len(sys.argv) > 3 else (0, None)
    placed = list(from_ldraw(Path(sys.argv[1]).read_text()).flattened_placements)[first:last]
    moves = [np.array(tuple(part.pose.translation)) * STUD for part in placed]
    base, types, parts = moves[0] - [0, 0, moves[0][2] - min(move[2] for move in moves)], {}, []
    for part, move in zip(placed, moves):
        turn = np.array(part.pose.rotation.array)
        name, color = " ".join(str(part.content)[8:-1].rsplit(", ", 1)[0].split()), str(part.content)[8:-1].rsplit(", ", 1)[1]
        types.setdefault(name, describe(part, turn, move))
        parts.append({"type": name, "color": color, "position": (move - base).round(3).tolist(), "rotation": turn.round().astype(int).tolist()})
    Path(sys.argv[2]).write_text(json.dumps({"types": types, "parts": parts}))
