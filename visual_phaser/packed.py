"""Compact, lossless marker evidence with backwards-compatible JSON reports."""
import base64
import json
import zlib

import numpy as np


COLORS = ("grey", "crimson", "yellow", "limegreen")


class PackedRows:
    """Immutable numeric rows: four bytes per coordinate, one per state."""
    def __init__(self, coordinates, codes):
        self.coordinates = np.asarray(coordinates, dtype="<u4")
        self.codes = np.asarray(codes, dtype="u1")

    @classmethod
    def markers(cls, positions, states):
        codes = np.full(len(positions), 255, dtype="u1")
        for i, color in enumerate(COLORS):
            codes[np.asarray(states) == color] = i
        if np.any(codes == 255):
            raise ValueError("Unknown marker state")
        return cls(np.asarray(positions).reshape(-1, 1), codes)

    @classmethod
    def intervals(cls, rows):
        coordinates = np.empty((len(rows), 2), dtype="<u4")
        codes = np.empty(len(rows), dtype="u1")
        for i, (start, end, state) in enumerate(rows):
            coordinates[i] = start, end
            codes[i] = COLORS.index(state)
        return cls(coordinates, codes)

    def __len__(self):
        return len(self.codes)

    def __iter__(self):
        for coordinates, code in zip(self.coordinates, self.codes):
            yield [*(int(p) for p in coordinates), COLORS[int(code)]]

    def __getitem__(self, index):
        if isinstance(index, slice):
            return PackedRows(self.coordinates[index], self.codes[index])
        return [*(int(p) for p in self.coordinates[index]), COLORS[int(self.codes[index])]]

    def encoded(self):
        payload = self.coordinates.tobytes() + self.codes.tobytes()
        return {"_vp_packed_rows": 1, "width": self.coordinates.shape[1], "count": len(self),
                "data": base64.b64encode(zlib.compress(payload)).decode("ascii")}

    def compressed(self):
        return CompressedRows(self.encoded())


class CompressedRows:
    """Keep drawing evidence compressed; never cache expanded coordinates."""
    def __init__(self, encoded):
        self.payload = encoded

    def __len__(self):
        return self.payload["count"]

    def encoded(self):
        return self.payload

    def unpack(self):
        return unpack_rows(self.payload)

    def __iter__(self):
        return iter(self.unpack())

    def __getitem__(self, index):
        return self.unpack()[index]


def metadata_default(value):
    if isinstance(value, (PackedRows, CompressedRows)):
        return value.encoded()
    raise TypeError("Cannot encode " + type(value).__name__)


def metadata_hook(value):
    if value.get("_vp_packed_rows") == 1:
        return CompressedRows(value) if value["width"] == 2 else unpack_rows(value)
    return value


def unpack_rows(value):
    count, width = value["count"], value["width"]
    raw = zlib.decompress(base64.b64decode(value["data"]))
    if width not in (1, 2) or len(raw) != count * (width*4+1):
        raise ValueError("Invalid packed marker evidence")
    return PackedRows(np.frombuffer(raw, dtype="<u4", count=count*width).reshape(count, width),
                      np.frombuffer(raw, dtype="u1", offset=count*width*4))


def write_json(stream, value):
    """Stream ordinary JSON arrays, including packed rows, without expanding them."""
    if isinstance(value, dict):
        stream.write("{")
        for i, (key, item) in enumerate(value.items()):
            if i:
                stream.write(",")
            stream.write(json.dumps(key) + ":")
            write_json(stream, item)
        stream.write("}")
    elif isinstance(value, (PackedRows, CompressedRows)):
        stream.write("[")
        for i, row in enumerate(value):
            if i:
                stream.write(",")
            stream.write(json.dumps(row, separators=(",", ":")))
        stream.write("]")
    elif isinstance(value, (list, tuple)):
        stream.write("[")
        for i, item in enumerate(value):
            if i:
                stream.write(",")
            write_json(stream, item)
        stream.write("]")
    else:
        stream.write(json.dumps(value, allow_nan=False))
